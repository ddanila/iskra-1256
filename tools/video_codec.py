"""Small bounded БОСГИ streams. No multimedia dependencies in the decoder."""

from itertools import groupby
from struct import Struct
from zlib import crc32

from .video_scene import WHITE

HEADER = Struct("<4sBBBI")
RECORD = Struct("<HHI")
SKIP, LIGHT, DARK, FLIP = range(4)


def check(ok, message="invalid video"):
    if not ok:
        raise ValueError(message)


def pack(frame):
    value = 0
    data = bytearray()
    for i, b in enumerate(frame):
        check(b in (32, WHITE))
        value = (value << 1) | (b == WHITE)
        if i % 8 == 7:
            data.append(value)
            value = 0
    if len(frame) % 8:
        data.append(value << (8 - len(frame) % 8))
    return bytes(data)


def unpack(raw, size):
    check(len(raw) == (size + 7) // 8)
    check(not raw[-1] & ((1 << (-size % 8)) - 1))
    return bytes(WHITE if raw[i // 8] & (128 >> (i % 8)) else 32 for i in range(size))


def runs(old, new):
    # Pick the longest legal command at each position. Runs have 1..64 cells.
    result = bytearray(b"R")
    i = 0
    while i < len(new):
        j = i + 1
        while j < min(i + 64, len(new)) and (old[j] == new[j]) == (old[i] == new[i]):
            j += 1
        k = i + 1
        while k < min(i + 64, len(new)) and new[k] == new[i]:
            k += 1
        if k > j:
            op = LIGHT if new[i] == WHITE else DARK
            j = k
        else:
            op = SKIP if new[i] == old[i] else FLIP
        result.append(op * 64 + j - i - 1)
        i = j
    return bytes(result)


def spans(old, new, width):
    result = bytearray(b"S")
    for start in range(0, len(new), width):
        changed = [i for i in range(start, start + width) if new[i] != old[i]]
        if changed:
            a, b = changed[0], changed[-1] + 1
            result.extend(a.to_bytes(2, "little") + bytes([b - a]) + new[a:b])
    return bytes(result)


def options(old, new, width, native=False):
    binary = set(new) <= {32, WHITE}
    if not native:
        yield b"L" + new
        if old is not None:
            yield spans(old, new, width)
    if binary:
        raw = pack(new)
        yield b"K" + raw
        if old is not None and set(old) <= {32, WHITE}:
            changes = bytearray(b"D")
            for i, (before, after) in enumerate(zip(pack(old), raw, strict=True)):
                if before != after:
                    changes.extend((i, after))
            yield bytes(changes)
            if not native:
                yield runs(old, new)


def decode_frame(old, body, w, h):
    n = w * h
    code, payload = body[:1], body[1:]
    if code == b"K":
        return unpack(payload, n)
    if code == b"L":
        check(len(payload) == n and all(32 <= v < 128 for v in payload))
        return payload
    check(old is not None and len(old) == n, "delta without base")
    if code == b"D":
        raw = bytearray(pack(old))
        check(len(payload) % 2 == 0)
        last = -1
        for i, v in zip(payload[::2], payload[1::2], strict=True):
            check(last < i < len(raw))
            raw[i] = v
            last = i
        return unpack(raw, n)
    result = bytearray(old)
    pos = 0
    if code == b"R":
        check(set(old) <= {32, WHITE})
        for v in payload:
            op, length = divmod(v, 64)
            end = pos + length + 1
            check(end <= n)
            for i in range(pos, end):
                result[i] = (old[i], WHITE, 32, old[i] ^ WHITE ^ 32)[op]
            pos = end
        check(pos == n)
    elif code == b"S":
        while payload:
            check(len(payload) >= 3)
            start = int.from_bytes(payload[:2], "little")
            count = payload[2]
            check(
                pos <= start < n
                and 0 < count <= w - start % w
                and len(payload) >= 3 + count
            )
            pos = start + count
            result[start:pos] = payload[3 : 3 + count]
            payload = payload[3 + count :]
        check(all(32 <= v < 128 for v in result))
    else:
        raise ValueError("unknown video command")
    return bytes(result)


def encode(frames, w, h, fps, native=False):
    check(1 <= w <= 64 and 1 <= h <= 16 and 1 <= fps <= 60 and frames)
    data = bytearray(HEADER.pack(b"ISV1", w, h, fps, len(frames)))
    for start in range(0, len(frames), 2 * fps):
        old = None
        for frame, group in groupby(frames[start : start + 2 * fps]):
            count = sum(1 for _ in group)
            check(len(frame) == w * h and all(32 <= v < 128 for v in frame))

            # Use the modeled П7 load (139 B/s), print slope (191 us),
            # native put (12 us) and estimated decode costs in microseconds.
            def cost(body, frame=frame, old=old):
                mode = body[:1]
                writes = len(frame) + 2 * h
                if mode == b"S":
                    writes = len(paint(old, frame, w))
                work = {b"K": 8, b"D": 16, b"L": 1, b"S": 4, b"R": 12}[mode]
                return len(body) * (1e6 / 139 + work) + writes * (12 if native else 191)

            body = min(options(old, frame, w, native), key=cost)
            data += (
                RECORD.pack(count, len(body), crc32(count.to_bytes(2, "little") + body))
                + body
            )
            old = frame
    return bytes(data)


def records(data):
    check(len(data) >= HEADER.size)
    magic, w, h, fps, total = HEADER.unpack_from(data)
    check(
        magic == b"ISV1" and 1 <= w <= 64 and 1 <= h <= 16 and 1 <= fps <= 60 and total
    )
    p = HEADER.size
    old = None
    t = 0
    while p < len(data):
        check(len(data) - p >= RECORD.size)
        count, size, crc = RECORD.unpack_from(data, p)
        p += RECORD.size
        body = data[p : p + size]
        p += size
        check(
            size
            and len(body) == size
            and crc32(count.to_bytes(2, "little") + body) == crc,
            "record checksum",
        )
        check(0 < count <= 2 * fps - t % (2 * fps) and t + count <= total)
        old = decode_frame(old if t % (2 * fps) else None, body, w, h)
        yield count, body, old
        t += count
    check(t == total, "incomplete video")


def paint(old, frame, w):
    """Home and update changed rows. A tab costs one byte per cell."""
    out = bytearray([1])
    y = 0
    for row, i in enumerate(range(0, len(frame), w)):
        if old is not None and old[i : i + w] == frame[i : i + w]:
            continue
        end = w
        if old is not None:
            while frame[i + end - 1] == old[i + end - 1]:
                end -= 1
        if len(out) > 1:
            out.append(13)
        out.extend([10] * (row - y))
        out.extend(frame[i : i + end])
        y = row
    return bytes(out)
