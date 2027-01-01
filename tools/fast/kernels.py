"""Machine code that all products and quotients of LONG and FIXED numbers share."""

import re
from functools import lru_cache
from pathlib import Path

from .layout import Group
from .relocation import split

FILE = Path(__file__).resolve().parents[2] / "examples/fast/lib/long.asm"
STEPS = {"*": "times", "/": "ratio", "mod": "rest"}
# Without one of these, a program has no number of more than 16 bits.
WIDE = re.compile(r"\b(?:long|fixed)\b|\d\.\d|\d{5}")


@lru_cache
def routines():
    """The contract of each routine in long.asm by its name here, and its instructions."""
    rows = [
        dict(file=FILE.name, line=i, text=text)
        for i, line in enumerate(FILE.read_text().splitlines(), 1)
        if (text := line.partition(";")[0].strip())
    ]
    _, modules = split(rows)
    return {"_" + name: (m, tuple(ops(m))) for name, m in modules.items()}


def routine(kind, op):
    return f"_{kind}_{STEPS[op]}"


def ops(module):
    for row in module.body:
        text = row["text"]
        if text == ".trap:":
            continue
        if text == "JMP .trap":
            # A program has one place where it stops.
            yield "JMP trap"
        elif text.startswith("CALL "):
            yield "CALL fn__" + text[5:]
        else:
            # Each routine has labels of its own.
            yield re.sub(r"\.(?=\w+:?$)", module.name + "_", text)


def body(name, line):
    return [Group(line, ["fn_" + name + ":", *routines()[name][1]], name)]


def needed(groups):
    """The routines that these instructions call, directly or not."""
    found, ahead = [], list(groups)
    while ahead:
        for op in ahead.pop().ops:
            name = op.removeprefix("CALL fn_")
            if name != op and name in routines() and name not in found:
                found.append(name)
                ahead += body(name, 0)
    return found
