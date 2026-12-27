"""Replay a scrolling П7 panorama at the model's nominal display times."""

from pathlib import Path
import sys
import time

from . import realtime
from .console import display, encode
from .credits import listing


def main():
    source = listing("software/night.txt").splitlines()
    strips = [line.split('"')[1] for line in source if line.startswith('#"')]
    assert len(strips) == 12 and all(len(row) == 100 for row in strips)
    keys = b"".join(map(encode, source)).decode().split()
    start = int(keys.pop(), 16)
    assert start == 0x51 and realtime.ram == 4
    lines = realtime.run([(1, start)], 8800, contacts=keys, profile=True)
    events = [tuple(map(int, row.split()[1:])) for row in lines if row.startswith("D ")]
    frames = [i for i, event in enumerate(events) if event[2] == 1]
    assert len(frames) == 40
    for t, i in enumerate(frames):
        expected = []
        for y, row in enumerate(strips):
            x = t // 2 if y < 9 else t
            expected.append(row[x : x + 60] + "\r\n")
        data = bytes(event[2] for event in events[i : i + 747])
        assert data[:3] == b"\x01\n\n" and display(data[3:]) == "".join(expected), t
    elapsed = (events[frames[-1]][0] - events[frames[0]][0]) / 1e7
    if "--verify" in sys.argv:
        realtime.circuit(lines, contacts=keys, prefix=realtime.root / "night")
        print("Circuit replay matched.")
    if "--scanout" in sys.argv:
        Path("build/scanout/night.txt").write_text(
            "".join(f"{e[0]} {e[2]}\n" for i in frames for e in events[i : i + 747])
        )
    if sys.stdout.isatty():
        # Keep the terminal cursor home command separate from the device stream.
        origin = time.monotonic()
        print("\033[2J", end="")
        for i in frames:
            time.sleep(max(0, origin + events[i][0] / 1e7 - time.monotonic()))
            text = display(bytes(event[2] for event in events[i + 3 : i + 747]))
            print("\033[H\n\n" + text, end="", flush=True)
    print(
        f"{len(frames)} frames matched, {(len(frames) - 1) / elapsed:.2f} fps nominal"
    )


if __name__ == "__main__":
    main()
