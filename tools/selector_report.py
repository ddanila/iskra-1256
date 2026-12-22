"""Enumerate the complete preimage of each trainer lookup under the checked entry masks."""

from collections import defaultdict
import hashlib
import json
from pathlib import Path

from . import trainer_context as context
from .trainer_reach import bits
from .trainer_rom import load, rom, SIZE


def index(image, entries):
    result = defaultdict(list)
    for pc, bank, mask, flags in entries:
        opcode = image[pc]
        if opcode not in (0x26, 0x30, 0x38):
            continue
        for acc in bits(int(mask, 16)):
            offset = acc if opcode == 0x26 else (pc + 2 + acc) & 255
            address = (pc & 0x3F00) | offset
            result[address].append([pc, bank, flags, acc])
    return result


def main():
    context.verify()
    image = rom()
    a = load("audit.json")
    if a["rom"] != hashlib.sha256(image).hexdigest():
        raise ValueError("different trainer image")
    candidates = index(image, context.entries())
    roles = bytes.fromhex(load("context.json")["roles"])
    if {i for i in range(SIZE) if roles[i] & 4} != set(candidates):
        raise ValueError("lookup preimages disagree with checked role masks")
    witnesses = defaultdict(set)
    for _, tag, pc, addr, _ in a["counts"]:
        if tag == "L":
            if not any(row[0] == pc for row in candidates[addr]):
                raise ValueError(("missing observed lookup", pc, addr))
            witnesses[addr].add(pc)
    unresolved = {}
    for addr, paths in sorted(candidates.items()):
        if not (a["roles"][addr] or a["bounded"][addr]):
            unresolved[f"{addr:04X}"] = paths
    folder = Path("build/research")
    folder.mkdir(exist_ok=True, parents=True)
    data = dict(
        rom=a["rom"],
        assumptions="trainer context certificate",
        fields=["reader", "bank", "flagsMask", "accumulator"],
        possible=len(candidates),
        observed=len(witnesses),
        unseen=unresolved,
    )
    (folder / "selectors.json").write_text(json.dumps(data, indent=2) + "\n")
    print(
        "checked",
        len(candidates),
        "lookup addresses,",
        len(unresolved),
        "unseen by audit",
    )


if __name__ == "__main__":
    main()
