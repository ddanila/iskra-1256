"""ISV2 adds independently decodable row runs and 10-bit cell offsets to ISV1."""

from itertools import groupby
from zlib import crc32
from .video_codec import (
    HEADER,
    RECORD,
    WHITE,
    check,
    decode_frame,
    options,
    records as v1_records,
)

PALETTE = b" .+v"


def row_runs(row):
    # 0 skips an entire row. Codes 1..64 and 65..128 are extreme runs.
    out = bytearray()
    for c, group in groupby(row):
        n = sum(1 for _ in group)
        if c in (32, WHITE):
            out.append(n + (64 if c == WHITE else 0))
        else:
            out.extend([128 + c] * n)
    return bytes(out)


def rows(old, frame, w):
    out = bytearray(b"B")
    for start in range(0, len(frame), w):
        line = frame[start : start + w]
        if old is not None and old[start : start + w] == line:
            out.append(0)
        else:
            out.extend(row_runs(line))
    return bytes(out)


def edits(old, frame):
    out = bytearray(b"E")
    for i, (a, b) in enumerate(zip(old, frame, strict=True)):
        if a != b:
            if b not in PALETTE:
                return None
            out.extend((i | PALETTE.index(b) << 10).to_bytes(2, "little"))
    return bytes(out)


def decode(old, body, w, h):
    check(body and (old is None or len(old) == w * h))
    if body[:1] == b"E":
        check(old is not None and len(body) % 2)
        out = bytearray(old)
        last = -1
        for p in range(1, len(body), 2):
            c, i = divmod(int.from_bytes(body[p : p + 2], "little"), 1024)
            check(c < len(PALETTE) and last < i < w * h, "bad cell delta")
            out[i] = PALETTE[c]
            last = i
        return bytes(out)
    if body[:1] != b"B":
        return decode_frame(old, body, w, h)
    pos = 1
    out = bytearray()
    for y in range(h):
        end = (y + 1) * w
        while len(out) < end:
            check(pos < len(body), "short row")
            op = body[pos]
            pos += 1
            if op == 0:
                check(old is not None and len(out) == end - w, "invalid skip")
                out += old[end - w : end]
            elif op <= 128:
                n = (op - 1) % 64 + 1
                check(len(out) + n <= end, "run crosses row")
                out.extend([32 if op <= 64 else WHITE] * n)
            else:
                check(op >= 160, "invalid literal")
                out.append(op - 128)
    check(pos == len(body), "trailing rows")
    return bytes(out)


def encode(frames, w, h, fps):
    check(1 <= w <= 64 and 1 <= h <= 16 and 1 <= fps <= 60 and frames)
    data = bytearray(HEADER.pack(b"ISV2", w, h, fps, len(frames)))
    for start in range(0, len(frames), 2 * fps):
        old = None
        for f, group in groupby(frames[start : start + 2 * fps]):
            check(len(f) == w * h and all(32 <= x < 128 for x in f))
            count = sum(1 for _ in group)
            choices = [rows(old, f, w), *options(old, f, w)]
            if old is not None:
                delta = edits(old, f)
                if delta:
                    choices.append(delta)
            # Archive size first. Break ties in favor of fewer cell writes.
            body = min(choices, key=lambda b: (len(b), b[:1] != b"E", b[:1] != b"B"))
            data.extend(
                RECORD.pack(count, len(body), crc32(count.to_bytes(2, "little") + body))
            )
            data.extend(body)
            old = f
    return bytes(data)


def records(data):
    if data[:4] == b"ISV1":
        yield from v1_records(data)
        return
    check(len(data) >= HEADER.size)
    magic, w, h, fps, total = HEADER.unpack_from(data)
    check(
        magic == b"ISV2" and 1 <= w <= 64 and 1 <= h <= 16 and 1 <= fps <= 60 and total
    )
    pos = HEADER.size
    t = 0
    old = None
    while pos < len(data):
        check(pos + RECORD.size <= len(data))
        count, size, crc = RECORD.unpack_from(data, pos)
        pos += RECORD.size
        body = data[pos : pos + size]
        pos += size
        check(
            size
            and len(body) == size
            and crc32(count.to_bytes(2, "little") + body) == crc,
            "record checksum",
        )
        check(0 < count <= 2 * fps - t % (2 * fps) and t + count <= total)
        old = decode(old if t % (2 * fps) else None, body, w, h)
        yield count, body, old
        t += count
    check(t == total, "incomplete video")
