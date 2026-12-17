"""Address-level provenance for the two damaged П7 acquisitions."""

import argparse
import csv
from collections import Counter

from .functional import image
from .p7 import A6, DUMPS, END, ROOT, SIZE, START, sparse


def rows(first, cut, candidate, valid):
    retained = sparse(cut, first, 0)
    for pc in range(SIZE):
        if pc in retained:
            if valid[pc] != 1 or candidate[pc] != retained[pc]:
                raise ValueError(f"retained byte mismatch at {pc:04X}")
        elif valid[pc] not in (0, 2):
            raise ValueError(f"invalid gap classification at {pc:04X}")
        if START <= pc < END:
            source = {1: "D6 assumed low", 2: "reconstruction", 0: "unknown"}[valid[pc]]
        else:
            source = "cut only" if pc & A6 else "repeated low"
        other = pc ^ A6
        yield {
            "offset": f"{pc:04X}",
            "source": source,
            "emulator": f"{candidate[pc]:02X}" if valid[pc] else "",
            "first_file": f"{first[pc]:02X}",
            "cut_file": f"{cut[pc]:02X}",
            "raw_equal_bits": f"{255 ^ first[pc] ^ cut[pc]:02X}",
            "partner": f"{other:04X}",
            "cut_pair_xor": f"{cut[pc] ^ cut[other]:02X}",
            "placement_swapped": f"{cut[pc]:02X}"
            if START <= pc < END and pc & A6
            else "",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--traces",
        action="store_true",
        help="include reads from a local CPU accuracy run",
    )
    args = parser.parse_args()
    first = (DUMPS / "p7-utp.bin").read_bytes()
    cut = (DUMPS / "p7-utp-cut.bin").read_bytes()
    data = list(rows(first, cut, *image()))
    if args.traces:
        for label, filename in (
            ("catalog", "isa-profile/p7.flow"),
            ("integration", "accuracy/integration.flow"),
        ):
            masks = bytearray(SIZE)
            for line in (ROOT / "build" / filename).read_text().splitlines():
                kind, pc, roles = line.split()
                if kind == "R":
                    masks[int(pc)] |= int(roles)
            for row, mask in zip(data, masks):
                row[label] = "".join(
                    role for bit, role in enumerate("IOT") if mask & (1 << bit)
                )
    path = ROOT / "build/p7/evidence.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=data[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
    print(path, Counter(row["source"] for row in data))
    print(
        "Different bits D0..D7",
        [sum((x ^ y) >> bit & 1 for x, y in zip(first, cut)) for bit in range(8)],
    )


if __name__ == "__main__":
    main()
