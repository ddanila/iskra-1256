"""Extract files from a raw image of А. П. Ростов's RK disks.

The format is described in captures/rostov/README.md.
"""

import argparse
import re
from pathlib import Path

SECTOR, SECTORS = 128, 77 * 26
DIRECTORY = 32 * SECTOR


def files(image):
    """Yield (entry number, name, first, last, n, data) for each used entry."""
    if len(image) != SECTORS * SECTOR:
        raise ValueError(f"expected {SECTORS * SECTOR} bytes, got {len(image)}")
    for number in range(DIRECTORY // 16):
        entry = image[number * 16 : number * 16 + 16]
        first, last, n = (int.from_bytes(entry[i : i + 2], "big") for i in (0, 2, 4))
        if not first:
            continue
        if not 1 <= first <= last <= SECTORS:
            raise ValueError(f"entry {number + 1}: sectors {first}-{last}")
        # N is the last index, so the program sends N + 1 bytes.
        size = min(n + 1, (last - first + 1) * SECTOR)
        start = (first - 1) * SECTOR
        name = entry[6:].decode("koi8-r").rstrip(".\0 ")
        yield number + 1, name, first, last, n, image[start : start + size]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path, help="new directory")
    args = parser.parse_args()
    found = list(files(args.image.read_bytes()))
    if not found:
        raise SystemExit("no RK directory entries")
    args.output.mkdir(parents=True)
    for number, name, first, last, n, data in found:
        safe = re.sub(r"[^\w-]+", "_", name)
        path = args.output / f"{number:03}-{safe}.bin"
        path.write_bytes(data)
        print(f"{number:3} {first:4}-{last:4} N={n:5} {name!r} {path.name}")


if __name__ == "__main__":
    main()
