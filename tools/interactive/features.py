"""Every П7 feature that the listings use, beside its FAST Interactive form.

Each pair runs on its own ROM and must give the same answer. The eclipse port checks
the tape. Counts come from software/.
"""

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

from ..console import display, encode
from ..fast.runtime import execute
from .corpus import firmware
from .machines import OUT, typed

STATEMENT, PRINT = 0x21E5, 0x20ED


@dataclass(frozen=True)
class Feature:
    name: str
    pattern: str  # how a listing uses it, outside quotes
    p7: str = ""  # timed statements, separated by |
    shows: str = ""  # П7 values to print afterwards
    fast: str = ""  # timed statements, separated by |
    prints: str = ""  # the FAST values
    answer: str = ""
    before: tuple = ("", "")  # untimed preparation in both
    devices: str = ""  # settings of cosim/attached.h, separated by |


FEATURES = [
    Feature(
        "Assign a number",
        r"^\d+=>[АИ]\d",
        "5=>А01",
        "А01",
        "a = 5",
        "a",
        "5",
        ("", "word a"),
    ),
    Feature(
        "Add",
        r"\+",
        "А01+А02=>А01",
        "А01",
        "a += b",
        "a",
        "8",
        ("5=>А01|3=>А02", "word a = 5|word b = 3"),
    ),
    Feature(
        "Multiply",
        r"\*",
        "А01*А02=>А03",
        "А03",
        "c = a * b",
        "c",
        "777",
        ("37=>А01|21=>А02", "word a = 37|word b = 21|word c"),
    ),
    Feature(
        "Divide to a whole number",
        r"INT",
        "А01/А02INT=>А03",
        "А03",
        "c = a / b",
        "c",
        "37",
        ("777=>А01|21=>А02", "word a = 777|word b = 21|word c"),
    ),
    Feature(
        "Fractions",
        r"\d\.\d(?!\))",
        "А01*0.5=>А01",
        "А01",
        "a *= 0.5",
        "a",
        "2.5",
        ("5=>А01", "fraction a = 5"),
    ),
    Feature(
        "Change the sign",
        r"ЗН",
        "А01ЗН=>А01",
        "А01",
        "a = -a",
        "a",
        "-5",
        ("5=>А01", "integer a = 5"),
    ),
    Feature(
        "Absolute value",
        r"ABS",
        "А01ABS=>А01",
        "А01",
        "a = abs(a)",
        "a",
        "5",
        ("5ЗН=>А01", "integer a = -5"),
    ),
    Feature(
        "Power",
        r"\^",
        "2^А02=>А01",
        "А01",
        "a = 2 ^ b",
        "a",
        "32",
        ("5=>А02", "word a|word b = 5"),
    ),
    Feature(
        "Fractional power",
        r"\^(\(|А|\d*\.)",  # a variable may hold a fraction
        "2^А02=>А01",
        "А01",
        "a = 2 ^ b",
        "a : 9.7",
        "5.6568542",
        ("2.5=>А02", "fraction a|fraction b = 2.5"),
    ),
    Feature(
        "Square root",
        r"SQR",
        "2SQR=>А01",
        "А01",
        "a = sqrt(2)",
        "a",
        "1.4142136",
        ("", "fraction a"),
    ),
    Feature(
        "Sine, logarithm and the like",
        r"SIN|COS|TAN|LN|EXP|РГ|ГР",
        "1SIN=>А01",
        "А01",
        "a = sin(1)",
        "a : 9.7",
        "0.8414709",
        ("", "fraction a"),
    ),
    Feature(
        "Numbered cell, АИnn",
        r"[АС]И\d\d|ИИ\d\d",
        "5=>АИ01",
        "А03",
        "cells[i] = 5",
        "cells[3]",
        "5",
        ("3=>И01", "byte cells[256]|word i = 3"),
    ),
    Feature(
        "Jump on a condition",
        r"[=<>].*ПЕРЕХ М",
        "А01>3ПЕРЕХ М01|1=>А02|М01",
        "А02",
        "if a <= 3|b = 1|end",
        "b",
        "7",
        ("5=>А01|7=>А02", "word a = 5|word b = 7"),
    ),
    Feature(
        "Loop of ten",
        r"^ЦИКЛ\(",
        "ЦИКЛ(И01,1,10)|А01+И01=>А01|ЦИКЛ*",
        "А01",
        "for i = 1 to 10|a += i|end",
        "a",
        "55",
        ("0=>А01|1=>И01", "word a = 0"),
    ),
    Feature(
        "Loop with a jump",
        r"^ПЕРЕХ М",
        "М01|А01=0ПЕРЕХ М02|А01-1=>А01|ПЕРЕХ М01|М02",
        "А01",
        "while a != 0|a -= 1|end",
        "a",
        "0",
        ("10=>А01", "word a = 10"),
    ),
    Feature(
        "Subroutine",
        r"^ПЕРЕХ П",
        "ПЕРЕХ П01",
        "А01",
        "more()",
        "a",
        "6",
        ("5=>А01", "word a = 5|proc more()|a += 1|end"),
    ),
    Feature(
        "Print a text",
        r"^ПЕЧАТЬ.*\"",
        'ПЕЧАТЬ("ABC",)',
        answer="ABC",
        fast='print "ABC"',
    ),
    Feature(
        "Print a number",
        r"^ПЕЧАТЬ\(.*[АИ]\d",
        "ПЕЧАТЬ(А01,)",
        "",
        "print a",
        "",
        "5",
        ("5=>А01", "word a = 5"),
    ),
    Feature(
        "Print in a fixed width",
        r"\(\d+\.\d+\)",
        "ПЕЧАТЬ(А01(3.0),)",
        answer="5",
        before=("5=>А01", "word a = 5"),
        fast="print a : 3",
    ),
    Feature(
        "Print with decimals",
        r"\(\d+\.[1-9]\d*\)",
        "ПЕЧАТЬ(А01(3.2),)",
        answer="2.66",
        before=("8/3=>А01", "fraction a = 8.0 / 3"),
        fast="print a : 6.2",
    ),
    Feature(
        "Print without a new line",
        r"^ПЕЧАТЬ.*,,\)",
        "ПЕЧАТЬ(А01(3.0),,)",
        answer="5",
        before=("5=>А01", "word a = 5"),
        fast="write a : 3",
    ),
    Feature(
        "Move right by a number of columns",
        r"F0?9\(",
        'ПЕЧАТЬ(F09(5),"X",)',
        "",
        "for i = 1 to 5|put 9|end|put 88",
        "",
        "X",
    ),
    Feature(
        "Print a control code",
        r"HEX\(",
        "ПЕЧАТЬ(HEX(09),,)",
        "",
        "put 9",
        "",
        "",
    ),
    Feature(
        "Keep a text in a variable",
        r"\"=>С|HEX\([0-9A-FС]+\)=>С",
        '"ABCDEF"=>СА01',
        "СА01",
        answer="ABCDEF",
        before=("", "byte t[6]"),
        prints="put t[0 : 6]",
        fast='t[0] = "ABCDEF"',
    ),
    Feature(
        "Take part of a text",
        r"^STR\(",
        "STR(СА01,2,3)=>СА02",
        "СА02",
        answer="BCD",
        before=('"ABCDEF"=>СА01', 'table t = "ABCDEF"'),
        fast="put t[1 : 3]",
    ),
    Feature(
        "Replace part of a text",
        r"=>STR\(",
        '"XY"=>STR(СА01,2,2)',
        "СА01",
        answer="AXYDEF",
        before=(
            '"ABCDEF"=>СА01',
            'byte t[6]|t[0] = "ABCDEF"',
        ),
        fast='t[1] = "XY"',
        prints="put t[0 : 6]",
    ),
    Feature(
        "Compare texts",
        r"^(С|STR).*[=<>](С|STR|H|\").*ПЕРЕХ",
        'СА01="AB"ПЕРЕХ М01|1=>А01|М01',
        "А01",
        'if t[0 : 2] != "AB"|a = 1|end',
        "a",
        "0",
        ('"AB"=>СА01|0=>А01', 'byte t[2]|t[0] = "AB"|word a = 0'),
    ),
    Feature("Enter a number", r"Н=>А|Н=>И|^Н=>", fast="input a"),
    Feature("Enter a text", r"НС=>", fast="input a[0 : 8]"),
    Feature("Wait for a key", r"^F08", fast="key a"),
    Feature("Look for a key without waiting", r"^#4=>И14|^4=>И14", fast="poll a"),
    Feature("Screen, digits and delay settings", r"СЕЛЕКТ", fast="wait 100"),
    Feature(
        "Turn a number into a text",
        r"^F03\(",
        "F03(А01,1,СА01,1,04)",
        "СА01",
        "t[0 : 4] = a",
        answer="125",
        before=("125=>А01", "byte t[4]|word a = 125"),
        prints="put t[0 : 4]",
    ),
    Feature(
        "Turn a text into a number",
        r"^F02\(",
        "F02(СА01,1,А02,1,04)",
        "А02",
        "a = number(t[0 : 4])",
        "a",
        "125",
        ("125=>А01|F03(А01,1,СА01,1,04)", "byte t[4]|t[0 : 4] = 125|word a"),
    ),
    Feature(
        "Keep data on tape",
        r"^(ВВОД|ВЫВОД)[АП]\b",
        fast='save "A", a[0 : 64]|load "A", a[0 : 64]',
    ),
    Feature(
        "Print on paper",
        r"СЕЛЕКТ\(3,12",
        'ПЕЧАТЬ("ABC",)',
        fast='print "ABC"',
        answer="ABC",
        before=("СЕЛЕКТ(3,12,100)", "output 12"),
        devices="ISKRA_PRINTER=1",
    ),
    Feature(
        "Send a byte to a converter or another device",
        r"^F07|ВЫВОД ?М",
        "F07",
        "И15",
        "a = device(36, 10, 100)",
        "a / 256",
        "2",
        ("36=>И12|10=>И14|100=>И13", "word a"),
        "ISKRA_ANALOG=0",
    ),
    Feature(
        "Read a byte from it",
        r"ВВОД ?М",
        "F08",
        "И13",
        "a = device(32, 14, 0)",
        "a mod 256",
        "100",
        (
            "32=>И12|11=>И14|0=>И13|F07|14=>И14",
            "word a = device(32, 11, 0)|wait 1",
        ),
        "ISKRA_ANALOG=100",
    ),
]


def listings():
    """The programs, without the keys that follow СЧЕТ or the earlier versions."""
    for path in sorted(Path("software").glob("*.txt")):
        if not re.search(r"-\d\.\d$", path.stem):
            rows = path.read_text().splitlines()
            yield path.stem, [r[1:].strip() for r in rows if r.startswith("#")]


def usage(feature, programs):
    lines = [
        sum(bool(re.search(feature.pattern, re.sub(r'"[^"]*"', '""', r))) for r in rows)
        for _, rows in programs
    ]
    return sum(map(bool, lines)), sum(lines)


def split(text):
    return text.split("|") if text else []


def tidy(text):
    """Both displays pad numbers. П7 also shows seven decimals."""
    text = re.sub(r"[\s\t]+", " ", text).strip()
    try:
        return f"{float(text):.7g}"
    except ValueError:
        return text


def p7(feature):
    body = split(feature.p7)
    printing = body[0].startswith("ПЕЧАТЬ")
    tail = ["СТОП", "П01", "А01+1=>А01", "П02"] * ("П01" in feature.p7)
    lines = [
        *split(feature.before[0]),
        'ПЕЧАТЬ("!",)',
        *body,
        'ПЕЧАТЬ("!",)',
        *([f"ПЕЧАТЬ({feature.shows},)"] if feature.shows else []),
        *(tail or ["СТОП"]),
    ]
    stats, _, crt = execute(
        *firmware(),
        bytes(4096),
        STATEMENT,
        # A PRINT cannot end its own timing, so stop at the next statement.
        STATEMENT if printing else PRINT,
        keys=b"".join(encode(r) for r in [*("#" + r for r in lines), "СЧЕТ"]),
        devices=attached(feature),
    )
    text = display(crt).split("CЧET")[-1].rsplit("CTO", 1)[0]
    text = re.sub(r"\d+ $", "", text)
    shown = text.split("!")[1 if printing else 2]
    return stats["ticks"], tidy(shown)


def attached(feature):
    return dict(x.split("=") for x in split(feature.devices))


def show(prints):
    return prints if prints.startswith("put ") else "print " + prints


def interactive(feature):
    def ticks(body):
        source = [
            *split(feature.before[1]),
            "put 33",
            *body,
            "put 33",
            *([show(feature.prints)] if feature.prints else []),
        ]
        _, events, _ = typed("\n".join(source), devices=attached(feature))
        out = sorted(events["D"] + events["W"], key=lambda e: e[1])
        if len(marks := [i for i, (c, _) in enumerate(out) if c == 33]) < 2:
            raise ValueError(display(bytes(c for c, _ in out)))
        first, last = marks[-2:]
        inside = slice(first + 1, last) if not feature.prints else slice(last + 1, None)
        shown = display(bytes(c for c, _ in out[inside]))
        return out[last][1] - out[first][1], tidy(shown)

    cost, shown = ticks(split(feature.fast))
    # The second marker is not part of the statement.
    return cost - ticks([])[0], shown


def collect():
    programs = list(listings())
    for f in FEATURES:
        row = dict(feature=f, usage=usage(f, programs))
        if f.p7:
            row["p7"], shown = p7(f)
            if shown != tidy(f.answer):
                raise ValueError(f"{f.name}: П7 shows {shown!r}, not {f.answer!r}")
        if f.p7 and f.fast:
            row["fast"], shown = interactive(f)
            if shown != tidy(f.answer):
                raise ValueError(f"{f.name}: FAST shows {shown!r}, not {f.answer!r}")
        yield row


def report(rows):
    programs = len(list(listings()))

    def code(text):
        return "<br>".join(f"`{x}`" for x in split(text.replace("`", "")))

    def ms(ticks):
        return f"{ticks / 1e4:.2f}"

    out = [
        "# П7 features in FAST Interactive",
        "",
        f"Uses count the {programs} listings in software/. Times are nominal milliseconds.",
        "",
        "| Feature | Programs | Statements | П7 | ms | FAST | ms | П7 / FAST |",
        "|---|---:|---:|---|---:|---|---:|---:|",
    ]
    for r in sorted(rows, key=lambda r: -r["usage"][0]):
        f = r["feature"]
        fast = code(f.fast)
        a, b = r.get("p7"), r.get("fast")
        out.append(
            f"| {f.name} | {r['usage'][0]} | {r['usage'][1]} | {code(f.p7)} "
            f"| {ms(a) if a else ''} | {fast} | {ms(b) if b else ''} "
            f"| {f'{a / b:.1f}×' if a and b else ''} |"
        )
    return "\n".join(out) + "\n"


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    text = report(list(collect()))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "features.md").write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
