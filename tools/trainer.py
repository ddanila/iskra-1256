"""Replay a small subset of 007-30 execution 3 on the upper ROM pair."""
import argparse
import os
from pathlib import Path
import re
import subprocess

from tools.rom import PARTS, ROOT, SOFTWARE, assemble

BUILD = ROOT / "build/trainer"
EXAMPLES = ROOT / "examples/trainer"
# Hex keyboard codes, including SHIFT in bit 7. S111 released.
KEYS = {c: i for i, c in enumerate("0123456789.-+/* ;")}
KEYS.update({c: i for i, c in enumerate("JCUKENG[]ZHFYWAPROLDV  SMITXB@Q", 0xac)
             if c != " "})
KEYS.update({"(": 0x2a, ")": 0x2b, ",": 0x1e, "=": 0x9b, "<": 0x9e,
             "'": 0x97, "$": 0x94, "\n": 0x51, ":=": 0x69,
             "PROGRAM": 0x63, "BEGIN": 0xe3, "END": 0x64, "REAL": 0xe0,
             "DIMENSION": 0x5f, "READ(": 0x59, "WRITE(": 0x58, "FORMAT(": 0x62,
             "DO": 0x56, "CONTINUE": 0x67, "STOP": 0x5e, "IF": 0x65,
             "GO TO": 0x5a, "<DISPLAY>": 0x53, "<RUN>": 0x4d})
TOKEN = re.compile("|".join(map(re.escape, sorted(KEYS, key=len, reverse=True))))


def contacts(text):
    pos = 0
    while pos < len(text):
        match = TOKEN.match(text, pos)
        if not match:
            raise ValueError(f"unknown contact at {pos} near {text[pos:pos+12]!r}")
        yield KEYS[match.group()]
        pos = match.end()


def prepare():
    pieces = []
    for base, size, first, second in PARTS[1:]:
        a, b = [(SOFTWARE / "dumps" / (name + ".bin")).read_bytes()
                for name in (first, second)]
        if a != b:
            raise ValueError(f"conflicting trainer reads at {base:#x}")
        pieces.append((base - 0x4000, size, a))
    bank = assemble(pieces, 16384)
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
    parser.add_argument("--keys", default="<DISPLAY>", help="contacts after $$")
    parser.add_argument("--ram", default=4, type=int)
    args = parser.parse_args()
    prepare()
    output = replay(args.source.read_text().rstrip() + "$$" + args.keys, args.ram)
    print(output.decode("ascii", "replace").replace("\x03", "\n").replace("\r", ""))
    if b"ERROR" in output or b"BUST" in output or b"!0017 STOP" not in output:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
