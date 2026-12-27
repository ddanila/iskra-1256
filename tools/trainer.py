"""Replay a small subset of 007-30 execution 3 on the upper ROM pair."""
import argparse
import os
from pathlib import Path
import re
import subprocess

if __package__:
    from .console import LETTERS, display
    from .credits import listing
    from .rom import PARTS, ROOT, SOFTWARE, assemble
else:
    from console import LETTERS, display
    from credits import listing
    from rom import PARTS, ROOT, SOFTWARE, assemble

BUILD = ROOT / "build/trainer"
EXAMPLES = ROOT / "examples/trainer"
# Hex keyboard codes, including SHIFT in bit 7. S111 released.
KEYS = {c: i for i, c in enumerate("0123456789.-+/* ;")}
# Keep the two physical contacts distinct even where the trainer maps
# them to the same glyph. For example, Х uses $36 and X uses $C7.
KEYS.update({c: code for c, code in LETTERS.items() if not c.isascii()})
KEYS["Ъ"] = 0x20
KEYS.update({c: i for i, c in enumerate("JCUKENG[]ZHFYWAPROLDV  SMITXB@Q", 0xac)
             if c != " "})
KEYS.update({"(": 0x2a, ")": 0x2b, ",": 0x1e, "=": 0x9b, "<": 0x9e, ">": 0x9d,
             "'": 0x97, "$": 0x94, "\n": 0x51, ":=": 0x69,
             "PROGRAM": 0x63, "BEGIN": 0xe3, "END": 0x64, "REAL": 0xe0,
             "DIMENSION": 0x5f, "READ(": 0x59, "WRITE(": 0x58, "FORMAT(": 0x62,
             "DO": 0x56, "CONTINUE": 0x67, "STOP": 0x5e, "IF": 0x65,
             "GO TO": 0x5a, "<DISPLAY>": 0x53, "<RUN>": 0x4d})
KEYS.update({"ВВОД(": 0xd9, "ВЫВОД(": 0xd8, "INTEGER": 0xe1, "BOOLEAN": 0xe2,
             "FOR": 0x68, "STEP": 0x6a, "UNTIL": 0x55, "THEN": 0x66,
             "ELSE": 0xe7, "CALL": 0x57, "SUBROUTINE": 0x5b, "FUNCTION": 0x5c,
             "RETURN": 0x5d, "EXTERNAL": 0x60, "COMMON": 0x61, "COMMENT": 0x21})
# Execution 3, 007-30 appendix I. Explicit commands avoid consuming
# identifiers or the letters of a message as control contacts.
KEYS.update({"TRUE": 0x91, "NOT": 0x92, "OR": 0x95, "AND": 0x96,
             "FALSE": 0x9a, "EQUIV": 0xc1, "IMPL": 0xc2, "WHILE": 0xd7,
             "PROCEDURE": 0xdb, "VALUE": 0xdc, "SWITCH": 0xdd, "LABEL": 0xde,
             "ARRAY": 0xdf, ":": 0x1c, "#": 0x93, "?": 0x9f})
for first, names in [(34, "D-RUN TRAN EDIT ERASE LIST TAPE SUPPRES RECORD"),
                     (75, "EXEC TRACE RUN DEBUG LINE DELETE ENTER CHAR DISPLAY RECALL")]:
    KEYS.update({f"<{name}>": first+i for i,name in enumerate(names.split())})
TOKEN = re.compile("|".join(map(re.escape, sorted(KEYS, key=len, reverse=True))))


def contacts(text):
    pos = 0
    quoted = False
    while pos < len(text):
        if text[pos] == "'":
            quoted = not quoted
        if quoted and text[pos] in KEYS:
            yield KEYS[text[pos]]
            pos += 1
            continue
        match = TOKEN.match(text, pos)
        if not match:
            raise ValueError(f"unknown contact at {pos} near {text[pos:pos+12]!r}")
        yield KEYS[match.group()]
        pos = match.end()


def program(text):
    """Keep explicit unit terminators on multi-unit FORTRAN decks."""
    source = text.rstrip()
    return source if source.endswith("$") else source + "$$"


def upper_rom():
    pieces = []
    for base, size, first, second in PARTS[1:]:
        a, b = [(SOFTWARE / "dumps" / (name + ".bin")).read_bytes()
                for name in (first, second)]
        if a != b:
            raise ValueError(f"conflicting trainer reads at {base:#x}")
        pieces.append((base - 0x4000, size, a))
    return assemble(pieces, 16384)


def prepare():
    bank = upper_rom()
    BUILD.mkdir(parents=True, exist_ok=True)
    (BUILD / "rom.bin").write_bytes(bank)
    (BUILD / "valid.bin").write_bytes(bytes([1]) * len(bank))


def replay(text, kib=4):
    keys = " ".join(f"{key:02x}" for key in contacts(text))
    env = dict(os.environ, ISKRA_TRAINER="1", ISKRA_RAM_KIB=str(kib))
    return subprocess.run([ROOT / "build/functional/terminal", BUILD / "rom.bin",
                           BUILD / "valid.bin"], input=keys.encode(), stdout=subprocess.PIPE,
                          env=env, check=True, timeout=30).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=EXAMPLES / "product.txt")
    parser.add_argument("--keys", help="override DISPLAY and optional .in sample after $$")
    parser.add_argument("--ram", default=4, type=int)
    args = parser.parse_args()
    prepare()
    keys = args.keys
    if keys is None:
        keys = "<DISPLAY>"
        sample = args.source.with_suffix(".in")
        if sample.is_file():
            keys += " ".join(sample.read_text().split()) + " "
    output = replay(program(listing(args.source)) + keys, args.ram)
    print(display(output.replace(b"\x03", b"\n")).replace("\r", ""))
    if b"ERROR" in output or b"BUST" in output or b"!0017 STOP" not in output:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
