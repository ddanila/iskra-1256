"""Binary ICV4 packets for the experimental Iskra. Independent row reader below."""

from collections import Counter
from .cinema import BINARY, FLIP, serialize
from .video_codec import check, pack, unpack, WHITE

SHAPES = ((32, 8), (48, 10), (64, 16))
BASE = (0, 0, 128, 160, 168)
PREDICTORS = frozenset(("above", "below", "shift", "xor"))


def edges(row, positions):
    # The first edge occupies 6 bits split between the tag and continuation bytes.
    n = len(positions)
    light = int(row[0] == WHITE)
    if n == 0:
        return bytes([light << 6])
    if n > 4:
        return bytes([170 + 2 * (n - 5) + light, *positions])
    first = positions[0]
    tag = BASE[n] + ((light * 64 + first) >> (2 * (n - 1)))
    return bytes(
        [
            tag,
            *[
                (((first >> (2 * (n - j - 1))) & 3) << 6) | x
                for j, x in enumerate(positions[1:], 1)
            ],
        ]
    )


def options(row, old, above, below):
    pos = [i for i in range(1, len(row)) if row[i] != row[i - 1]]
    if len(pos) <= 8:
        yield "edges", edges(row, pos)
    yield "packed", b"\xb2" + pack(row)
    if above == row:
        yield "above", b"\xb3"
    if old is None:
        return
    if row == below:
        yield "below", b"\xbe"
    if row == old[1:] + old[:1]:
        yield "shift", b"\xbc"
    if row == old[-1:] + old[:-1]:
        yield "shift", b"\xbd"
    flips = [x for x, v in enumerate(row) if v != old[x]]
    if len(flips) == 1:
        yield "toggle", bytes([192 + flips[0]])
    elif flips:
        if len(flips) <= 8:
            yield "edits", bytes([178 + len(flips), *flips])
        if flips[-1] - flips[0] + 1 == len(flips):
            yield "xor", bytes([187, flips[0], len(flips)])


def record(old, f, w, counts, predictors=PREDICTORS):
    if old == f:
        counts["hold"] += 1
        return b"\0"
    if old and all(a ^ b == FLIP for a, b in zip(old, f)):
        counts["inverse"] += 1
        return b"\1"
    mask = 0
    data = bytearray()
    for i in range(0, len(f), w):
        line = f[i : i + w]
        a = old[i : i + w] if old else None
        if a == line:
            continue
        mask |= 32768 >> (i // w)
        choices = options(
            line, a, f[i - w : i], old[i + w : i + 2 * w] if old else None
        )
        mode, body = min(
            (
                pair
                for pair in choices
                if pair[0] not in PREDICTORS or pair[0] in predictors
            ),
            key=lambda p: len(p[1]),
        )
        counts[mode] += 1
        data += body
    return b"\2" + mask.to_bytes(2, "big") + data


def readrow(take, w, old, above, below):
    op = take(1)[0]
    if op < 178:
        if op < 170:
            n = 1 + (op >= 128) + (op >= 160) + (op >= 168)
            first = op - BASE[n]
            tail = []
            for b in take(n - 1):
                first = first * 4 + (b >> 6)
                tail.append(b & 63)
            light, x = divmod(first, 64)
            pos = [x, *tail] if x or n > 1 else []
        else:
            n, light = divmod(op - 170, 2)
            pos = list(take(5 + n))
        out = bytearray()
        for x in [*pos, w]:
            check(len(out) < x <= w, "invalid transition")
            out.extend([WHITE if light else 32] * (x - len(out)))
            light ^= 1
        return bytes(out)
    if op == 178:
        return unpack(take(w // 8), w)
    if op == 179:
        check(above and len(above) == w, "no preceding row")
        return bytes(above)
    check(old is not None, "missing base")
    if op == 190:
        check(len(below) == w, "no following row")
        return below
    if op == 188:
        return old[1:] + old[:1]
    if op == 189:
        return old[-1:] + old[:-1]
    if op == 187:
        x, n = take(2)
        check(n >= 2 and x + n <= w)
        changes = range(x, x + n)
    elif op >= 192:
        changes = [op - 192]
    else:
        check(180 <= op <= 186)
        changes = take(op - 178)
    out = bytearray(old)
    last = -1
    for x in changes:
        check(last < x < w, "unordered changes")
        out[x] ^= FLIP
        last = x
    return bytes(out)


def decode(data):
    check(len(data) >= 9 and data[:4] == b"ICV4")
    w, h, fps, res = data[4:8]
    check((w, h) in SHAPES and 1 <= fps <= 60 and res == 0)
    p = 8

    def take(n):
        nonlocal p
        check(p + n <= len(data), "short packet")
        p += n
        return data[p - n : p]

    old = None
    while take(1)[0] != 255:
        _, mode = take(2)
        check(mode <= 2 and (mode == 2 or old is not None))
        if mode == 2:
            mask = int.from_bytes(take(2), "big")
            check(mask and not mask & ((1 << (16 - h)) - 1))
            out = bytearray()
            for y in range(h):
                a = old[y * w : y * w + w] if old else None
                if mask & (32768 >> y):
                    out += readrow(
                        take,
                        w,
                        a,
                        out[-w:],
                        old[y * w + w : y * w + 2 * w] if old else None,
                    )
                else:
                    check(a is not None)
                    out += a
            old = bytes(out)
        elif mode == 1:
            old = bytes(x ^ FLIP for x in old)
        yield old
    check(old and len(data) % 256 == 0 and len(data) - p < 256 and not any(data[p:]))


def encode(frames, w, h, fps, cuts=()):
    check(frames and (w, h) in SHAPES and 1 <= fps <= 60)
    old = None
    stats = Counter()
    bodies = []
    for i, f in enumerate(frames):
        check(len(f) == w * h and set(f) <= BINARY)
        if i in cuts or i % (10 * fps) == 0:
            old = None
        bodies.append(record(old, f, w, stats))
        old = f
    tape, offsets, size = serialize(bodies, w, h, fps)
    tape[:4] = b"ICV4"
    check(list(decode(tape)) == frames)
    return tape, offsets, size, stats


def build(frames, w, h, fps, out=None, kib=64, cuts=(), assembler=None):
    from .icv4_rom import player
    from .native_video import replay
    from .video_v2 import encode as archive

    tape, offsets, size, stats = encode(frames, w, h, fps, cuts)
    return replay(
        archive(frames, w, h, fps) if out else b"",
        frames,
        offsets,
        tape,
        size,
        stats,
        w,
        h,
        fps,
        kib,
        out,
        assembler or player,
    )


def adaptive(frames, w, h, fps, cuts, out=None):
    """Keep short clips on tape and switch only when RAM is exhausted."""
    from .icv4_rom import banked

    def select(width, height, base, tape):
        from .icv4_rom import player

        if len(tape) > 61440:
            return banked(width, height, base, tape)
        return player(width, height, base, tape)

    return build(frames, w, h, fps, out=out, cuts=cuts, assembler=select)
