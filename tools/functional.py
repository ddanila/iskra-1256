"""Experimental, guarded П7 reconstruction and native console."""
from pathlib import Path
import sys
if __package__:
    from .assembler import assemble
    from .p7 import ROOT, DUMPS, SIZE, sparse
else:
    from assembler import assemble
    from p7 import ROOT, DUMPS, SIZE, sparse

OUT = ROOT / "build/functional"

SOURCE = ROOT / "firmware/p7.asm"


def fragments():
    source = SOURCE.read_text()
    _, _, lines, expected, _ = assemble(source)
    lengths = {}
    starts = {}
    for i, line in enumerate(source.splitlines(), 1):
        if line.startswith(".org "):
            start = int(line.split()[1][1:], 16)
            lengths[start] = 0
        if lengths:
            starts[i] = start
    for pc, line in lines.items():
        if pc not in expected:
            lengths[starts[line]] += 1
    return lengths


def image():
    seen = sparse((DUMPS / "p7-utp-cut.bin").read_bytes(),
                  (DUMPS / "p7-utp.bin").read_bytes(), 0)
    candidate = bytearray(SIZE)
    valid = bytearray(SIZE)
    for i, b in seen.items():
        candidate[i] = b
        valid[i] = 1
    data, kind, lines, expected, _ = assemble(SOURCE.read_text())
    for i, value in expected.items():
        if not valid[i] or candidate[i] != value or i not in lines or data[i] != value:
            raise ValueError(f"invalid retained operand at {i:04X}")
    for i in lines:
        if i in expected:
            continue
        if valid[i] or kind[i] != 2:
            raise ValueError(f"invalid reconstruction at {i:04X}")
        candidate[i] = data[i]
        valid[i] = 2
    return candidate, valid


def export():
    OUT.mkdir(exist_ok=True, parents=True)
    data, valid = image()
    (OUT / "p7.bin").write_bytes(data)
    (OUT / "valid.bin").write_bytes(valid)
    print(valid.count(1), "retained,", valid.count(2), "experimental,",
          valid.count(0), "unresolved", file=sys.stderr)


if __name__ == "__main__":
    export()
