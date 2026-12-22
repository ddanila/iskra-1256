"""Analyze ROM reader offsets. No assumption that these are CPU addresses."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / "third_party/hardware"
SOFTWARE = HW / "p-rom-dumper-firmware/software"
sys.path.insert(0, str(SOFTWARE))
# Leave no bytecode in the pinned submodule.
bytecode, sys.dont_write_bytecode = sys.dont_write_bytecode, True
import verifier
sys.dont_write_bytecode = bytecode

# (reader base, length, selected read, comparison read (both П7 reads have A6 faults))
PARTS = (
    (0, 16384, "p7-utp-cut", "p7-utp"),
    (0x4000, 8192, "p10-05-1-16-r4-0x4000", "p10-05-1-16-r3-0x4000"),
    (0x6000, 8192, "p9-06-17-32-r4-0x6000", "p9-06-17-32-r3-0x6000"),
)


def assemble(parts, size):
    image = bytearray()
    for start, length, data in parts:
        if start != len(image) or len(data) != length:
            raise ValueError(f"gap, overlap or wrong length at {start:#06x}")
        image.extend(data)
    if len(image) != size:
        raise ValueError("incomplete candidate")
    return bytes(image)


def compare(a, b):
    if len(a) != len(b):
        raise ValueError("different read lengths")
    differences = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    forced = []
    if differences:
        for bit in range(len(a).bit_length() - 1):
            mask = 1 << bit
            for level in (0, 1):
                if all(((i & ~mask) | level * mask) < len(a) and
                       a[(i & ~mask) | level * mask] == value for i, value in enumerate(b)):
                    forced.append(f"A{bit}={level}")
    return dict(differences=len(differences), first=differences[:8], reproduced_by=forced)


def analyze(data, base):
    checks = [verifier.address_mirrors(data, base, 1 << i) for i in range(15)]
    return dict(size=len(data), sha256=hashlib.sha256(data).hexdigest(),
                stuck=verifier.stuck_data_bits(data),
                mirrored=[i for i, value in enumerate(checks) if value is True],
                untested=[i for i, value in enumerate(checks) if value is None])


def local_mirrors(data, base=0):
    """Report aliasing within an individual 1 KiB ROM selection."""
    if base % 1024 or len(data) % 1024:
        raise ValueError("expected complete aligned ROM selections")
    result = []
    for pos in range(0, len(data), 1024):
        chunk = data[pos:pos+1024]
        for bit in range(10):
            if verifier.address_mirrors(chunk, base+pos, 1 << bit):
                result.append(dict(start=base+pos, end=base+pos+1024, bit=bit,
                                   distinct=len(set(chunk))))
    return result


def permutation(arg, width):
    order = list(map(int, arg.split(","))) if arg else list(range(width))
    if sorted(order) != list(range(width)):
        raise ValueError(f"expected a permutation of bits 0..{width-1}")
    def apply(value):
        return sum(((value >> source) & 1) << i for i, source in enumerate(order))
    return apply


def charset():
    table = {}
    for line in (HW / "docs/text-encoding.md").read_text().splitlines():
        if not re.match(r"^\| `[0-9A-F]x`", line):
            continue
        _, row, *cells = line.split("|")
        for i, cell in enumerate(cells[:16]):
            glyphs = re.findall(r"`(.)`", cell)
            if glyphs:
                table[int(row[2], 16) * 16 + i] = glyphs[-1]
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--address-bits", help="source bits for each reader bit, low first")
    parser.add_argument("--data-bits", help="source bits for each displayed bit, low first")
    parser.add_argument("--find", help="hex bytes to locate, including overlapping matches")
    args = parser.parse_args()
    address = permutation(args.address_bits, 15)
    data = permutation(args.data_bits, 8)
    report = {"reads": {}, "parts": [], "transform": vars(args)}
    pieces = []
    for base, size, preferred, other in PARTS:
        reads = []
        for name in (preferred, other):
            raw = (SOFTWARE / "dumps" / (name + ".bin")).read_bytes()
            report["reads"][name] = analyze(raw, base)
            reads.append(raw)
        comparison = compare(*reads)
        print(f"{base:04x} {preferred} vs {other}", comparison)
        if base and comparison["differences"]:
            raise ValueError("conflicting upper ROM reads, review revision choice")
        if report["reads"][preferred]["mirrored"] or report["reads"][preferred]["stuck"]:
            raise ValueError(f"suspect selected read {preferred}")
        pieces.append((base, size, reads[0]))
        report["parts"].append(dict(base=base, selected=preferred, other=other, **comparison))
    raw = assemble(pieces, 32768)
    lookup = bytes(map(data, range(256)))
    image = bytes(lookup[raw[address(i)]] for i in range(len(raw)))
    report["local_mirrors"] = local_mirrors(image)
    for m in report["local_mirrors"]:
        print(f"WARNING {m['start']:04x}-{m['end']-1:04x} mirrors A{m['bit']} in all 512 pairs")
    report["sha256"] = hashlib.sha256(image).hexdigest()
    report["frequency"] = dict(sorted(Counter(image).items()))
    report["repeated_8"] = [(s.hex(), n) for s, n in Counter(
        image[i:i+8] for i in range(len(image)-7)).most_common(20)]
    out = ROOT / "build" / ("experiment" if args.address_bits or args.data_bits else "candidate")
    out.mkdir(exist_ok=True, parents=True)
    (out / "rom.bin").write_bytes(image)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    chars = charset()
    with (out / "listing.txt").open("w") as listing:
        for i in range(0, len(image), 16):
            chunk = image[i:i+16]
            print(f"{i:04x}", chunk.hex(" "), "".join(chars.get(x, "·") for x in chunk), file=listing)
    print(out, report["sha256"])
    if args.find:
        query = bytes.fromhex(args.find)
        if not query:
            parser.error("empty byte pattern")
        print("matches:", *(f"{i:04x}" for i in range(len(image)) if image.startswith(query, i)))


if __name__ == "__main__":
    main()
