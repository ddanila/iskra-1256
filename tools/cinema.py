"""ICV3 guest records. Validate the serialized bytes independently before loading."""

from collections import Counter
from .video_v2 import row_runs
from .video_codec import check, pack, unpack, WHITE

BINARY = {32, WHITE}
FLIP = 32 ^ WHITE
ALL = {"packed", "sparse", "span", "runs", "invert", "hold"}


def lines(a, b, enabled, counts):
    choices = []
    if "runs" in enabled or not set(b) <= BINARY:
        choices.append((row_runs(b), 0, "runs"))
    if "packed" in enabled and set(b) <= BINARY:
        choices.append((b"\x81" + pack(b), 1, "packed"))
    if a is not None:
        delta = [i for i, (l, r) in enumerate(zip(a, b)) if l != r]
        if "span" in enabled:
            x, y = delta[0], delta[-1] + 1
            choices.append((bytes([159, x, y - x]) + b[x:y], 2, "span"))
        if "sparse" in enabled and len(delta) <= 29 and set(a + b) <= BINARY:
            gaps = bytes(x - y - 1 for x, y in zip(delta, [-1] + delta))
            choices.append((bytes([129 + len(delta)]) + gaps, -1, "sparse"))
    if not choices:
        choices.append((row_runs(b), 0, "runs"))
    # For equal storage prefer the faster path measured by the row probe.
    # A single edit at column 63 costs 37,141 ticks vs 57,209 for runs.
    data, _, kind = min(choices, key=lambda p: (len(p[0]), p[1]))
    counts[kind] += 1
    return data


def tiles(frame, w, h):
    return [
        b"".join(frame[i + j * w : i + j * w + 4] for j in range(4))
        for y in range(0, h - 3, 4)
        for x in range(0, w, 4)
        for i in [y * w + x]
    ]


def changes(old, f, w, h):
    if old is None or old == f or (h % 4 and f[-w * (h % 4) :] != old[-w * (h % 4) :]):
        return []
    return [
        (i, t)
        for i, (p, t) in enumerate(zip(tiles(old, w, h), tiles(f, w, h)))
        if p != t
    ]


def record(old, f, w, h, enabled, counts):
    if old == f and "hold" in enabled:
        counts["hold"] += 1
        return b"\0"
    if (
        old
        and "invert" in enabled
        and set(old) <= BINARY
        and all(x ^ y == FLIP for x, y in zip(old, f))
    ):
        counts["invert"] += 1
        return b"\1"
    mask = 0
    data = bytearray()
    for y in range(h):
        i = y * w
        a = old[i : i + w] if old else None
        b = f[i : i + w]
        if a != b:
            mask |= 32768 >> y
            data += lines(a, b, enabled, counts)
    return b"\2" + mask.to_bytes(2, "big") + data


def prepare(frames, w, h, fps, cuts, interval=10, enabled=ALL, dictionaries=False):
    check(frames and (w, h) in ((32, 8), (48, 10), (64, 16)) and 1 <= fps <= 60)
    old = None
    start = 0
    rows = []
    for i, f in enumerate(frames):
        check(len(f) == w * h and all(32 <= v < 128 for v in f))
        if i in cuts:
            start = i
        if (i - start) % (fps * interval) == 0:
            old = None
        counts = Counter()
        body = record(old, f, w, h, enabled, counts)
        rows.append((body, counts, changes(old, f, w, h) if dictionaries else []))
        old = f
    return rows


def select(rows, cuts=(), limit=0, scene=False):
    bodies = []
    counts = Counter()
    boundaries = sorted({0, len(rows), *(cuts if scene else [])})
    for a, b in zip(boundaries, boundaries[1:]):
        index = {}
        if limit:
            freq = Counter(t for _, _, delta in rows[a:b] for _, t in delta)
            index = {v: i for i, (v, _) in enumerate(freq.most_common(limit))}
        prefix = bytes([4, len(index)]) + b"".join(index) if index else b""
        counts["dictionaryBytes"] += len(prefix)
        for data, stats, delta in rows[a:b]:
            if (
                index
                and delta
                and 2 + 2 * len(delta) < len(data)
                and all(t in index for _, t in delta)
            ):
                data = bytes([3, len(delta)]) + bytes(
                    v for i, t in delta for v in (i, index[t])
                )
                counts["tiles"] += len(delta)
            else:
                counts.update(stats)
            bodies.append(prefix + data)
            prefix = b""
    return bodies, counts


def serialize(bodies, w, h, fps):
    data = bytearray(b"ICV3" + bytes([w, h, fps, 0]))
    offsets = []
    for body in bodies:
        offsets.append(len(data))
        data += b"\x00\x01" + body
    data.append(255)
    size = len(data)
    data += bytes(-size % 256)
    return data, offsets, size


def decode(data):
    check(len(data) >= 9 and data[:4] == b"ICV3")
    w, h, fps, res = data[4:8]
    check((w, h) in ((32, 8), (48, 10), (64, 16)) and 1 <= fps <= 60 and not res)
    pos = 8

    def take(n=1):
        nonlocal pos
        check(pos + n <= len(data), "short guest record")
        pos += n
        return data[pos - n : pos]

    def byte():
        return take()[0]

    table = []
    old = None
    while byte() != 255:
        byte()
        mode = byte()
        if mode == 4:
            n = byte()
            check(1 <= n <= 128)
            table = [take(16) for _ in range(n)]
            check(all(32 <= x < 128 for t in table for x in t))
            mode = byte()
        check(old is not None or mode == 2)
        out = bytearray(old or bytes(w * h))
        if mode == 1:
            check(set(old) <= BINARY)
            out = bytearray(x ^ FLIP for x in old)
        elif mode == 3:
            n = byte()
            last = -1
            check(n)
            for _ in range(n):
                i, j = take(2)
                check(last < i < (h // 4) * (w // 4) and j < len(table))
                last = i
                y, x = divmod(i, w // 4)
                for k in range(4):
                    p = (4 * y + k) * w + 4 * x
                    out[p : p + 4] = table[j][4 * k : 4 * k + 4]
        elif mode == 2:
            mask = int.from_bytes(take(2), "big")
            check(not mask & ((1 << (16 - h)) - 1))
            for y in range(h):
                p = y * w
                if not mask & (32768 >> y):
                    check(old is not None)
                    continue
                op = byte()
                if op == 129:
                    out[p : p + w] = unpack(take(w // 8), w)
                elif 130 <= op <= 158:
                    check(old is not None)
                    x = -1
                    for gap in take(op - 129):
                        x += gap + 1
                        check(x < w and out[p + x] in BINARY)
                        out[p + x] ^= FLIP
                elif op == 159:
                    x, n = take(2)
                    check(old is not None and n and x + n <= w)
                    out[p + x : p + x + n] = take(n)
                else:
                    line = bytearray()
                    while True:
                        check(1 <= op <= 128 or op >= 160)
                        if op >= 160:
                            line.append(op - 128)
                        else:
                            line.extend(
                                [32 if op <= 64 else WHITE] * ((op - 1) % 64 + 1)
                            )
                        check(len(line) <= w)
                        if len(line) == w:
                            break
                        op = byte()
                    out[p : p + w] = line
        else:
            check(mode == 0)
        check(all(32 <= x < 128 for x in out))
        old = bytes(out)
        yield old
    check(
        old and len(data) % 256 == 0 and len(data) - pos < 256 and not any(data[pos:])
    )


def build(
    frames,
    w,
    h,
    fps,
    cuts=(),
    out=None,
    kib=64,
    interval=10,
    limit=0,
    scene=False,
    assembler=None,
    enabled=ALL,
):
    from .native_video import replay
    from .cinema_rom import player
    from .video_v2 import encode

    rows = prepare(frames, w, h, fps, cuts, interval, enabled, limit > 0)
    bodies, counts = select(rows, cuts, limit, scene)
    data, offsets, size = serialize(bodies, w, h, fps)
    check(list(decode(data)) == frames, "guest round trip")
    stream = encode(frames, w, h, fps) if out else b""
    return replay(
        stream,
        frames,
        offsets,
        data,
        size,
        counts,
        w,
        h,
        fps,
        kib,
        out,
        assembler or player,
    )


def adaptive(frames, w, h, fps, cuts, out=None):
    """Try lower-cost dictionaries first, falling back when decoding is too slow."""
    rows = prepare(frames, w, h, fps, cuts, dictionaries=True)
    candidates = []
    for limit in (0, 16, 32, 64, 128):
        for scene in (False, True) if limit else (False,):
            bodies, _ = select(rows, cuts, limit, scene)
            size = sum(map(len, bodies)) + 2 * len(frames) + 9
            candidates.append((size, limit, scene))
    baseline = candidates[0][0]
    for size, limit, scene in sorted(candidates):
        if size > baseline:
            break
        try:
            info = build(frames, w, h, fps, cuts, out, limit=limit, scene=scene)
            return dict(info, dictionaryLimit=limit, perScene=scene)
        except ValueError as exc:
            if not limit or str(exc) != "CPU misses deadline":
                raise
    raise ValueError("CPU misses deadline")
