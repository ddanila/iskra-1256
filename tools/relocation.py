"""E19. Recover both ends of the relocated token span on a fresh trainer."""

import argparse
import json
from pathlib import Path

from . import trainer_program as lab
from .evidence import stamp

OUT = Path("build/research/relocation")


def bounds(block, count, displayed):
    if len(block) != lab.SIZE or lab.checksum(block) != block[-1]:
        raise ValueError("invalid RECORD")
    # RECORD omits $18..$1F. Restore those addresses for indexing only.
    ram = block[:24] + bytes(8) + block[24:-1]
    tokens = bytes.fromhex("e121ec20") + b"A" * count + bytes.fromhex("3bd42424")
    start = ram.find(tokens)
    if start < 0 or ram.count(tokens) != 1:
        raise ValueError("input tokens missing or ambiguous")
    end = start + len(tokens)
    if end != min(0x04A8 + len(tokens), 0x0E00):
        raise ValueError("relocation boundary changed")

    def pointer(n):
        pos = 0x66 + 2 * n
        return int.from_bytes(ram[pos : pos + 2], "big")

    cursor = start + (0x37A if displayed else 0)
    if (pointer(2), pointer(14), pointer(15)) != (cursor, end, cursor):
        raise ValueError(("saved pointers", pointer(2), pointer(14), pointer(15)))
    return {"start": start, "end": end, "cursor": cursor}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    records = []
    trials = []
    for count in (2383, 2384, 2385, 2400):
        source = "BEGIN\nCOMMENT " + "A" * count + ";END$$"
        name = f"clamp-{count}"
        record, block = lab.run(name, "<EDIT>" + source + "<TRAN><RECORD>")
        for tag, keys in (
            ("original", None),
            ("cold", "<TAPE><RECORD>"),
            ("display", "<TAPE><DISPLAY><RECORD>"),
        ):
            item, data = (
                (record, block)
                if keys is None
                else lab.run(name + "-" + tag, keys, block)
            )
            span = bounds(data, count, tag == "display")
            records.append(dict(item, stage=tag, letters=count, **span))
            (OUT / (item["id"] + ".block")).write_bytes(data)
            trials.append((item, block if keys else b"", data))
    lab.verify(trials, args.jobs, "relocation-circuit.json")
    (OUT / "report.json").write_text(json.dumps(records, indent=2) + "\n")
    stamp(OUT / "report.json", "trainer-relocation-verify", vars(args))


if __name__ == "__main__":
    main()
