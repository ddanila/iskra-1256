"""Audit the historical ISA against two independent existing inventories."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISA = ROOT / "isa"
OUT = ROOT / "build/isa"
CAT = json.loads((ISA / "instructions.json").read_text())
RULES = json.loads((ISA / "evidence.json").read_text())
GLOSSARY = json.loads((ISA / "glossary.json").read_text())
ROWS = CAT["rows"]
LONG = {"imm", "direct", "call", "page", "branch"}


def inventory():
    table = {}
    for row in ROWS:
        pattern = row["pattern"]
        bits = pattern.count("x")
        base = int(pattern.replace("x", "0"), 2)
        assert len(pattern) == 8 and pattern.endswith("x" * bits)
        assert row["id"] == f"OP-{base:02X}" and row["rule"] in RULES
        for op in range(base, base + 2**bits):
            assert op not in table, row
            table[op] = row
    return table


def check():
    from tools.assembler import assemble, isa
    from tools.logic_manual import encodings

    table = inventory()
    aliases = {int(k, 16): int(v, 16) for k, v in CAT["aliases"].items()}
    unknown = {int(k, 16) for k in CAT["unresolved"]}
    assert len(ROWS) == 44 and len(table) == 244 and len(aliases) == len(unknown) == 6
    assert set(table) | set(aliases) | unknown == set(range(256))
    assert {op: row["soviet"] for op, row in table.items()} == encodings()
    for status, source, doc, claim in RULES.values():
        assert status in GLOSSARY and source and claim and (ROOT / f"docs/{doc}.md").is_file()
    assert all(len(entry) == 3 and all(entry) for entry in GLOSSARY.values())
    for op, actual in enumerate(isa()):
        if op in unknown:
            assert actual["name"] == ".byte", actual
            continue
        row = table[aliases.get(op, op)]
        name = row["mnemonic"] + (f".{op:02X}" if op in aliases else "")
        assert actual["experimental"] == (op in aliases)
        assert actual["name"] == name and actual["form"] == row["form"], (op, actual)
        assert actual["size"] == 1 + (row["form"] in LONG)
        if op in table:
            assert actual["manual"] == row["soviet"] and actual["time"] == row["us"], (op, actual)
    for row in ROWS:
        expected = bytes.fromhex(row["hex"])
        data, kind, *_ = assemble(row["example"] + "\n")
        assert table[expected[0]] == row and data[: len(expected)] == expected
        assert sum(bool(k) for k in kind) == len(expected)
    print(f"Checked {len(ROWS)} examples and all 256 opcode classifications")


if __name__ == "__main__":
    check()
