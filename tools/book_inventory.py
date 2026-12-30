"""Audit the Russian programming appendix against the П7 keyboard and firmware."""

import csv
import hashlib
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools.console import KEYS
from tools.credits import ROOT

BOOK = ROOT / "book"
OUT = ROOT / "build/book"
ROM = ROOT / "firmware/p7"
DIGEST = "01d8453ceeca493014529e1911676e75c2efa86c562c3f3dfa6b6439fa827548"
TABLE16 = {
    1,
    2,
    3,
    6,
    7,
    8,
    9,
    13,
    14,
    15,
    16,
    17,
    18,
    19,
    20,
    21,
    22,
    23,
    25,
    26,
    27,
    28,
    29,
    31,
    32,
    33,
    34,
    36,
    37,
    38,
    39,
    41,
    42,
    43,
    44,
    46,
    47,
    50,
    51,
    52,
}


def ocr():
    source = Path(os.environ.get("BOOK_SCAN", ROOT / "build/retro/681.pdf"))
    if hashlib.sha256(source.read_bytes()).hexdigest() != DIGEST:
        raise ValueError(f"{source}: expected factory scan 681, sha256 {DIGEST}")
    folder = OUT / "ocr"
    folder.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    if "TESSDATA_PREFIX" not in env and (source.parent / "rus.traineddata").exists():
        env["TESSDATA_PREFIX"] = str(source.parent.resolve())

    def page(n):
        dest = folder / f"{n:02}.txt"
        if not dest.exists():
            raster = subprocess.check_output(
                [
                    "pdftoppm",
                    "-gray",
                    "-singlefile",
                    "-f",
                    str(n),
                    "-scale-to",
                    "3000",
                    source,
                ]
            )
            data = subprocess.check_output(
                ["tesseract", "stdin", "stdout", "-l", "rus"], input=raster, env=env
            )
            dest.write_bytes(data)
        return f"\n--- {n} ---\n" + dest.read_text()

    with ThreadPoolExecutor(5) as pool:
        (OUT / "681.txt").write_text("".join(pool.map(page, range(1, 90))))


def inventory():
    rows = {}
    with (BOOK / "inventory.tsv").open() as source:
        for row in csv.DictReader(source, delimiter="\t", quoting=csv.QUOTE_NONE):
            key = row["id"]
            if (
                not re.fullmatch("[a-z][a-z0-9-]*", key)
                or key in rows
                or row["chapter"] not in list("123456A")
                or not 1 <= int(row["scan"]) <= 89
                or not row["section"]
                or not row["form"]
            ):
                raise ValueError(f"invalid or duplicate book rule {row}")
            rows[key] = row
    if {k for k in rows if k.startswith("err")} != {f"err{n:02}" for n in TABLE16}:
        raise ValueError("Check error codes against table 16, scans 73–74")
    forms = {r["form"] for r in rows.values()}
    if len(forms) != len(rows):
        raise ValueError("Duplicate reference form")
    editor = (ROM / "03_editor.asm").read_text().split("key_controls:")[0]
    expansions = re.findall(r'\.iskra "([^"]+)"', editor)
    for word in expansions:
        token = word.rstrip()
        if token not in KEYS or not any(
            f.split()[0] == token.rstrip("(") for f in forms
        ):
            raise ValueError(f"Missing П7 keyboard expansion {word!r}")
    grammar = (ROM / "24_grammar.asm").read_text()
    for word in ("ПЕРЕХ М", "ПЕЧАТЬ", "СТОП"):
        if f'.iskra7 "{word}"' not in grammar or word.split()[0] not in forms:
            raise ValueError(f"Check grammar spelling {word}")
    return rows


if __name__ == "__main__":
    ocr()
