"""П7 manual §§2.4, 3.3, 5.12 and 6.1.11, with the 249-Ф spellings."""

import re
from pathlib import Path
from tempfile import TemporaryDirectory

from .literature_run import Runs, contacts

SAVE = ["#4=>А00", "#ПЕЧАТЬ(А00,)", 'ВЫВОДП("Д4",)']
READ = ['ВВОДП("Д4",)', "СЧЕТ"]
ARRAY = ['"AB"=>СА00', '"CD"=>СА01', 'ВЫВОДА("ИК",СА00,2)']
PRINT = "ПЕЧАТЬ(СА00,СА01,)"


def check(s, error=0, tail=":"):
    if re.findall(r"OШИБKA (\d+)", s) != (
        [str(error)] if error else []
    ) or not s.endswith(tail):
        raise ValueError((s, error, tail))


def verify(compare=True):
    runs = Runs(compare)

    def trial(name, lines, tape=b"", *, pos=512, error=0, tail=":", write=False):
        s, p, result = runs.run(name, contacts(lines), tape=tape)
        check(s, error, tail)
        footer = runs.records[-1]["tape"]
        expected = [
            len(result),
            pos,
            256 if pos else 0,
            int(bool(pos or error == 46)),
            0,
            0,
        ]
        if p or footer != expected or (not write and tape != result):
            raise ValueError((name, footer, expected))
        return result

    a = trial("record", SAVE, write=True)
    b = trial("second", ["#5=>А00", SAVE[1], 'ВЫВОДП("Д5",)'], write=True)
    c = trial("duplicate", ["#6=>А00", *SAVE[1:]], write=True)
    z = trial("array", ARRAY, write=True)
    if (
        a[:4] != bytes.fromhex("01e4341f")
        or z[:4] != bytes.fromhex("01e94b1f")
        or any(len(t) != 512 or t[256:258] != b"\x1c\x17" for t in (a, b, c, z))
    ):
        raise ValueError("header or closing zone")
    if (
        trial(
            "append",
            ["#5=>А00", SAVE[1], "F04(1)", 'ВЫВОДП("Д5",)'],
            a,
            pos=1024,
            write=True,
        )
        != a + b
    ):
        raise ValueError("append")
    four = " 4.0000000\n\r"
    for name, t, pos, error, body in [
        ("first", a + b, 512, 0, four),
        ("forward", b + a, 1024, 0, four),
        ("mixed", z + a, 1024, 0, four),
        ("first-duplicate", a + c, 512, 0, four),
        ("empty", b"", 0, 46, ""),
        ("truncated", a[:256], 256, 46, four),
        ("start", b"X" + a[1:], 512, 46, ""),
        ("close", a.replace(b"\x1c", b"X"), 512, 46, four),
        ("end", a.replace(b"\x17", b"X"), 512, 52, four),
    ]:
        trial(name, READ, t, pos=pos, error=error, tail=":CЧET \r\n" + body + ":")
    trial("next", ["ВВОДП(,)", "СЧЕТ"], b + a, tail=" 5.0000000\n\r:")
    trial("rewind", ["ВВОДП(,)", "F04(2)", "ВВОДП(,)", "СЧЕТ"], a, tail=four * 2 + ":")
    trial("eof", ["ВВОДП(,)", "ВВОДП(,)", "СЧЕТ"], a, error=46, tail=four + ":")
    trial(
        "next-duplicate",
        [READ[0], *READ],
        a + c,
        pos=1024,
        tail=four + " 6.0000000\n\r:",
    )
    array_read = 'ВВОДА("ИК",СА00,2)'
    trial("no-wrap", [array_read, *READ], a + z, pos=1024, error=46, tail=":CЧET \r\n:")
    trial(
        "short-array",
        [array_read, PRINT],
        z[:256],
        pos=256,
        error=46,
        tail="AB      CD      \n\r:",
    )
    for i, (command, error, pos) in enumerate(
        [
            ('ВВОДП("Д4")', 1, 0),
            ('ВЫВОДП("Д4")', 1, 0),
            ('ВВОДП("Д4",0)', 1, 0),
            ('ВВОДП("",)', 32, 0),
            ('ВВОДП("Д6",)', 46, 1024),
            ('ВВОДП("Д4",,)', 1, 0),
            ("ВВОДП(0,)", 1, 0),
            ('ВВОДП("Д4",П01)', 0, 512),
            ('ВЫВОД("ИК",СА00,2)', 1, 0),
            ('ВЫВОДП("",)', 32, 0),
            ('ВЫВОДП("Д4",0)', 1, 0),
            ('ВЫВОДА("ИК",СА00,0)', 23, 0),
            ('ВЫВОДА("",СА00,2)', 32, 0),
        ]
    ):
        trial(f"grammar-{i}", [command], a + b, error=error, pos=pos)
    for i, (args, error, pos, fields) in enumerate(
        [
            ('"ИК",СА00,2', 0, 1024, "AB      CD      "),
            (",СА00,2", 0, 512, "4=>A00  ПEЧATЬ(A"),
            ('"",СА00,2', 32, 0, " " * 16),
            ('"ИК",СА00,0', 23, 768, " " * 16),
            ('"ИК",СА00,', 1, 0, " " * 16),
            ('"ИК",СА00,3', 46, 1024, "AB      CD      "),
        ]
    ):
        trial(
            f"fields-{i}",
            [f"ВВОДА({args})", PRINT],
            a + z,
            pos=pos,
            error=error,
            tail=fields + "\n\r:",
        )
    runs.run("separator", contacts(READ), tape=a.replace(b"\x1f", b"X"), budget=250000)
    if compare:
        with TemporaryDirectory() as folder:
            src = None
            for name, lines in [("record", SAVE), ("load", READ)]:
                dest = Path(folder) / name
                s, _, _ = runs.run(
                    "physical-" + name, contacts(lines), physical=(src, dest)
                )
                check(s, tail=four + ":" if src else ":")
                flux = Path(str(dest) + "reference").read_bytes()
                if (
                    len(flux.splitlines()) < 2
                    or flux != Path(str(dest) + "edge").read_bytes()
                ):
                    raise ValueError("timed flux mismatch")
                src = dest
    runs.save("cassette-grammar" if compare else "cassette-smoke")


if __name__ == "__main__":
    verify()
