"""Estimate BBC-style packet sizes on Eclipse, without any external media."""

from collections import Counter
from itertools import groupby

from .animation import CODES, H, W, load, render
from .video_codec import encode, records


def packet(before, after):
    """Compare two-byte cell edits with changed-row runs at Iskra resolution."""
    if len(before) != W * H or len(after) != W * H or not set(after) <= set(CODES):
        raise ValueError("expected a 32 by 8 Eclipse frame")
    changes = sum(a != b for a, b in zip(before, after, strict=True))
    if not changes:
        return "repeat", 1
    rows = 0
    for start in range(0, W * H, W):
        row = after[start : start + W]
        if row == before[start : start + W]:
            rows += 1
            continue
        # The two extreme glyphs have run codes. Midtones are literals.
        for value, group in groupby(row):
            rows += 1 if value in (CODES[0], CODES[-1]) else len(list(group))
    if changes <= 252 and 2 * changes < rows:
        return "edits", 1 + 2 * changes
    return "rows", 1 + rows


def main():
    frames = [frame for _, frame in render(load("eclipse"))]
    previous = b" " * (W * H)
    counts = Counter()
    total = 0
    for frame in frames:
        mode, size = packet(previous, frame)
        counts[mode] += 1
        total += size
        previous = frame
    stream = encode(frames, W, H, 11)
    # Compare under identical ISV1 timing, checksums and restart policy.
    estimate = len(stream)
    index = improved = 0
    for count, body, frame in records(stream):
        if index % 22 == 0:
            # At independent frames force every row to be encoded.
            previous = b"\0" * (W * H)
        _, size = packet(previous, frame)
        if size < len(body):
            estimate -= len(body) - size
            improved += 1
        previous = frame
        index += count
    print(f"{len(frames)} frames at {W} x {H}")
    print(f"BBC-style packets {total} bytes {dict(counts)}")
    print(
        f"ISV1 {len(stream)} bytes, estimated with BBC options {estimate} bytes ({improved} smaller records)"
    )


if __name__ == "__main__":
    main()
