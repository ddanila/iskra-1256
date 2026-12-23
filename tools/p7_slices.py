"""Count real-valued slice arguments in one П7 ПЕЧАТЬ. The eighth stops with error 34.

Each argument at $105B adds two to A3. Nothing clears the digit inside a
statement, so the eighth sum is $10. The circuit model repeats both sides.
"""

import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

from . import circuit_library as circuit
from .console import display, encode

ONE, BOTH, WHOLE = "STR(СА01,1,А08)", "STR(СА01,А08,А08)", "STR(СА01,1,И10)"
# Slices, contacts after the first run, expected end of the display
ERROR = "OШИБKA 34\n:"
EMPTY = "           CBOБOДHAЯ ПAMЯTЬ="
CASES = {
    "seven": ([ONE] * 7, [], "ABABABABABABAB8 CTOП\n:"),
    "eight": ([ONE] * 8, [], ERROR),
    "seven-mixed": ([BOTH] * 3 + [WHOLE] * 3 + [ONE], [], "BCBCBCABABABAB8 CTOП\n:"),
    "eight-mixed": ([BOTH] * 3 + [WHOLE] * 3 + [ONE] * 2, [], ERROR),
    "integers": ([WHOLE] * 12, [], "AB" * 12 + "8 CTOП\n:"),
    # The program is still stored and runs again, yet ЛИСТ finds no lines.
    "eight-list": ([ONE] * 8, ["ЛИСТ"], ERROR + EMPTY),
    "eight-recover": ([ONE] * 8, ["СЧЕТ 8", "ЛИСТ"], "8 CTOП\n:1 CEЛEKT(0,0,0)\n"),
    "eight-rerun": ([ONE] * 8, ["СЧЕТ"], ERROR + "CЧET \n" + ERROR),
}


def contacts(slices, after):
    lines = [
        "#СЕЛЕКТ(0,0,0)",
        "#СЕЛЕКТ(3,5,255)",
        "#СЕЛЕКТ(1,24,33)",
        '#"ABCDEFGHIJKL"=>СА01',
        "#2=>А08",
        "#2=>И10",
        "#ПЕЧАТЬ(" + ",".join(slices) + ",,)",
        "#СТОП",
        "СЧЕТ",
        *after,
    ]
    return b"".join(map(encode, lines)).decode().split()


def native(keys):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env.update(ISKRA_LONG_RUN="1", ISKRA_RAM_KIB="4")
    p = subprocess.run(
        ["build/functional/terminal", "build/functional/p7.bin", "build/functional/valid.bin"],
        input=" ".join(keys).encode(),
        env=env,
        capture_output=True,
        check=True,
        timeout=60,
    )
    steps = re.search(rb"after (\d+) instructions", p.stderr)
    return display(p.stdout).replace("\r", "").replace("\t", ""), int(steps[1])


def check(name):
    slices, after, expected = CASES[name]
    keys = contacts(slices, after)
    text, steps = native(keys)
    text = text.partition("CЧET")[2]
    # The size of free memory depends on the length of the statement.
    if expected not in text or (not after and not text.endswith(expected)):
        raise ValueError(f"{name} printed {text!r}")
    if name == "eight-list" and "CEЛEKT" in text:
        raise ValueError("ЛИСТ showed the program after the carry")
    result = circuit.replay({"id": "p7-slices-" + name, "contacts": keys}, False, steps)
    if not result["matched"]:
        raise ValueError(f"{name} differs on the circuit model")
    counted = ""
    if name in ("seven", "eight"):
        data = circuit.image("p7") + " ".join(keys).encode()
        # The statement and the stop after it fit in the last 20,000 steps.
        rows = circuit.window(data, steps - 20000, steps - 1, trainer=False)
        counts = [
            row[3].decode()
            for i, row in enumerate(rows)
            if row[0] == b"w" and row[2] == b"001b" and at(rows, i) == b"105b"
        ]
        wanted = [f"{2 * n:02x}" for n in range(1, len(slices) + 1)]
        if counts != wanted:
            raise ValueError(f"{name} counted {counts}")
        tail = [
            (row[2].decode(), row[3].decode())
            for i, row in enumerate(rows)
            if row[0] == b"w" and at(rows, i) == b"10c4"
        ]
        if tail != ([("05b8", "00")] if name == "eight" else []):
            raise ValueError(f"{name} stored a quotient at {tail}")
        counted = " · A3 " + " ".join(counts)
    return f"{name} · {steps} steps on both models{counted}"


def at(rows, i):
    """Address of the instruction that made access i."""
    return next(row[2] for row in rows[i:] if row[0] == b"R")


def main():
    circuit.FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(check, CASES):
            print(line)


if __name__ == "__main__":
    main()
