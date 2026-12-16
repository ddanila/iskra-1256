"""Reproduce the two corrected 1993 workbook runs from local OCR excerpts."""

import argparse
import hashlib
import re
from pathlib import Path

if __package__:
    from .compatibility import OUT
else:
    from compatibility import OUT

# Digest the resulting keystroke text, including the example data. Never
# silently apply line-number corrections to a different edition.
DIGEST = {
    "error": "31629c7105fb8fa8a62e745224434f18f15b988614c469a0210fe6a2c5cd3599",
    "fit": "0a048a76d767c66696ef16b792b193c926e750c403538578d1238d8e15417cd5",
}


def statements(text):
    rows = {}
    for raw in text.splitlines():
        line = raw.strip().replace("—", "-").replace("’", "'").replace("‘", "'")
        if not line or line.isdigit():
            continue
        if len(rows) == 10 and line.startswith("И 999"):
            line = "11 " + line[1:]
        match = re.fullmatch(r"(\d+)\*?\s+(.*)", line)
        if match:
            number = int(match[1])
            if number != len(rows) + 1:
                raise ValueError(f"Expected statement {len(rows) + 1}, found {number}")
            rows[number] = match[2]
        elif rows:
            rows[len(rows)] += line
        else:
            raise ValueError("Start the excerpt at statement 1")
    for number, line in rows.items():
        line = re.sub(r"ПЕЧАТЬ[!?^<]", "ПЕЧАТЬ(", line)
        line = re.sub(r"([АИ]\d+|СЕЛЕКТ|ЦИКЛ)<", r"\1(", line)
        for old, new in (
            ("= >", "=>"),
            ("ЦИКЛ!", "ЦИКЛ("),
            ("ЦИКЛ+", "ЦИКЛ*"),
            ("НЕХ", "HEX"),
            ("0 F", "0F"),
            (">,", "),"),
            ("•", ""),
            ("STR (", "STR("),
            ("СЕЛЕКТ (", "СЕЛЕКТ("),
        ):
            line = line.replace(old, new)
        rows[number] = re.sub(" +", " ", re.sub(r">$", ")", line))
    return rows


def session(name, text):
    rows = statements(text)
    count = 65 if name == "fit" else 87
    if len(rows) != count:
        raise ValueError(f"Expected {count} statements, found {len(rows)}")
    if name == "fit":
        rows.update(
            {
                4: "Н=>И01",
                6: "0=>А02",
                12: "ПЕРЕХ П40",
                13: "(А02*А03-А01*А04)/(И01*А02-А01^2)=>А26",
                14: "(И01*А04-А01*А03)/(И01*А02-А01^2)=>А27",
                22: rows[22].split("#")[0] + '",И05,)',
                24: "АИ03+А01=>А01",
                25: "АИ03^2+А02=>А02",
                28: "И02+1=>И04",
                43: "АИ02*АИ04+А04=>А04",
                47: "ЦИКЛ(И02,1,53)",
                52: rows[52].replace("~", "^"),
                60: "АИ02^2=>А05",
                61: "АИ02*АИ04=>А06",
                63: rows[63].replace("''", '"'),
            }
        )
        inputs = "6 0.1 0.2 0.4 0.8 1 1.2 0.05 0.106 0.198 0.402 0.512 0.620"
    else:
        rows.update(
            {
                15: "И01+И02-1=>И03",
                18: rows[18].replace("ВЕ-Л", "ВЕЛ") + '")",)',
                21: "АИ02^2+А12=>А12",
                39: rows[39].replace('"А03', '",А03'),
                41: rows[41].replace("?", "("),
                59: "А12-А01^2=>А12",
                64: "А12-А03^2=>А12",
                71: "((А12-И01*А14^2)/(И01-1))SQR=>А16",
                79: "И01-1=>И10",
                84: "А16*А18/И01SQR=>А20",
                85: "100*А20/А14=>А22",
                86: rows[86].replace("А22", "А20").replace("2.2", "2.3"),
            }
        )
        inputs = "5 12.52 12.60 12.57 12.59 13.10"
    lines = ["#" + v for v in rows.values()] + ["ЛИСТ", "СЧЕТ"] + inputs.split()
    data = ("\n".join(lines) + "\n").encode()
    if hashlib.sha256(data).hexdigest() != DIGEST[name]:
        raise ValueError(
            "OCR differs from the reviewed example. Check the source text."
        )
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=DIGEST)
    parser.add_argument("excerpt", type=Path)
    args = parser.parse_args()
    try:
        data = session(args.case, args.excerpt.read_text(encoding="utf-8"))
    except ValueError as exc:
        parser.error(str(exc))
    OUT.mkdir(exist_ok=True, parents=True)
    target = OUT / f"workbook-{args.case}.txt"
    target.write_bytes(data)
    print(target)


if __name__ == "__main__":
    main()
