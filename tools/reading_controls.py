"""Follow-up contrasts for the published conversion, ENTIER and cassette recordings.

Run after make firmware-reader. These comparisons do not extend the audit.
Fail if one would introduce a new instruction, transfer or table slot.
"""

import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from . import circuit_library as circuit
from .console import display, encode
from .firmware_search import OUT, profile
from .trainer_cases import Case, expression


def cases():
    for value, result, products in (
        ("-1.1", "-2.00000", 0),
        ("-0.01", "-1.00000", 0),
        ("-1.001", "1.30000", 255),
        ("-101.0/100.0", "12.7724", 255),
    ):
        source = expression("a", f"ENTIER({value})")
        yield "trainer", value, Case("a", "a", source).stream(), result, products
    for assignment, expected, entry in (
        ("I:=1.5", "1.50000", 0x950),
        ("I:=-1.5", "-1.50000", 0x950),
        ("A:=1.5;I:=A", "1.50000", 0x950),
        ("I:=15.0E-1", "1.50000", 0x950),
        ("I:=0.5", "0.0", 0x8D0),
        ("I:=-0.5", "0.0", 0x8D0),
        ("I:=1.0E-2", "0.0", 0x8C7),
        ("I:=1.0E5", "100000.", 0x950),
        ("I:=1.0E16", "100000E+11", 0x950),
    ):
        source = f"BEGIN\nINTEGER I;REAL A;{assignment};A:=I;ВЫВОД(A)\nEND"
        keys = Case("a", "a", source).stream()
        yield "trainer", assignment, keys, expected, 0, entry
    for name in ('"ABC"', ""):
        for second in ("", "DEF", "XYZ"):
            lines = [
                '"TEST"=>СА01',
                '"TWO"=>СА02',
                '"OLD"=>СА06',
                f"ВЫВОДА({name},СА01,1)",
            ]
            if second:
                lines.append(f'ВЫВОДА("{second}",СА02,1)')
            lines += ["F04(2)", f"ВВОДА({name},СА05,2)", "ПЕЧАТЬ(СА05,СА06,)"]
            yield (
                "p7",
                (name, second),
                b"".join(map(encode, lines)).decode().split(),
                second,
                2,
            )


def check(image, label, keys, expected, count, entry=None, *, trace):
    trainer = image == "trainer"
    job = {
        "image": image,
        "id": "reading-control",
        "contacts": keys,
        "ramKiB": 4,
        "emptyTape": not trainer,
    }
    run, events = profile(job, trace)
    if not events or events["P", 0x836 if trainer else 0x3652] != count:
        raise ValueError(f"{label} loop count changed")
    if entry is not None:
        for pc in (0x950, 0x8D0, 0x8C7):
            visits = int(pc == entry or (pc == 0x8C7 and entry == 0x8D0))
            if events["P", pc] != visits:
                raise ValueError(f"{label} changed path at {pc:04X}")
    audit = json.loads((OUT / (image + ".json")).read_text())
    for tag, pc, *rest in events:
        if (
            tag == "P"
            and str(pc) not in audit["hits"]
            or tag == "E"
            and rest[0] not in audit["edges"].get(str(pc), [])
            or tag == "T"
            and pc not in audit["readers"].get(str(rest[0]), [])
        ):
            raise ValueError(f"{label} review {tag} at {pc:04X} {rest}")
    chars = bytearray()
    with trace.open() as stream:
        for line in stream:
            cells = line.split()
            if (
                cells[0] != "K"
                and cells[2] == "5"
                and cells[7] == "5"
                and int(cells[3]) & 255 == 9
            ):
                chars.append(int(cells[9]))
    screen = display(chars)
    if trainer:
        ok = screen.endswith(f" A={expected}\r\n!0017 STOP\r\n")
    else:
        ok = screen.endswith(f"TEST    {expected or 'OLD'}     \n\r:") and (
            "OШИБKA 46" in screen
        ) == (not expected)
    if not ok:
        raise ValueError((label, screen[-100:]))
    # Compare complete terminal, RAM and tape transcripts for variable numbers of zones.
    data = circuit.image(image) + " ".join(keys).encode()
    args = [int(trainer), 0, 0, 4, run["retired"] + 1, 0]
    if not trainer:
        args += [1, 0, 0]
    ref, edge = [
        subprocess.check_output(
            [circuit.OUT / ("library-" + engine), *map(str, args)],
            input=data,
            timeout=120,
        )
        for engine in ("reference", "edge")
    ]
    waits = [row for row in ref.splitlines() if row.startswith(b"W ")]
    if (
        ref != edge
        or len(waits) != len(keys) + 1
        or int(waits[-1].split()[1]) != run["retired"]
    ):
        raise ValueError(f"{label} circuit replay changed")
    print(image, label, expected or "46, OLD", run["retired"], "matched", flush=True)


if __name__ == "__main__":
    with TemporaryDirectory(dir=OUT) as work:
        for case in cases():
            check(*case, trace=Path(work) / "control.trace")
