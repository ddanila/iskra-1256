"""Find short trainer input separating two experimental correction rules."""

import json
import os
import re
import subprocess
from pathlib import Path

from .rtl_search import minimize
from .trainer_cases import Case
from .trainer_limits import LIMITS


def candidate(data, control, minus, wide):
    ram = bytearray.fromhex(data)
    sign = -1 if minus else 1
    base = 8 if control & 8 else 16
    carry = control >> 7
    offset = control & 7
    for i in range(8 - offset):
        a, b = ram[i], ram[base + offset + i]
        lower = (a & 15) + sign * ((b & 15) + carry)
        low = lower < 0 if minus else lower > 9
        upper = (a >> 4) + sign * ((b >> 4) + low)
        high = upper < 0 if minus else upper > 9
        if wide:
            value = a + sign * (b + carry + 6 * low + 96 * high)
        else:
            value = ((lower + sign * 6 * low) & 15) | ((upper + sign * 6 * high) << 4)
        ram[i] = value & 255
        carry = high
    flags = (low != minus, (low if minus and base == 16 else high) != minus)
    return ram[:8].hex(), "".join(str(int(v)) for v in flags)


def probe(keys):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env.update(ISKRA_TRAINER="1", ISKRA_DIGIT_PROBE="1")
    try:
        p = subprocess.run(
            [
                "build/functional/terminal",
                "build/trainer/rom.bin",
                "build/trainer/valid.bin",
            ],
            env=env,
            input="\n".join(keys) + "\n",
            text=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=2,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return None
    match = re.search(
        r"^digit (\d+) (....) (..) (..) (\w{48}) (\w{16}) ([01]{2})$",
        p.stderr,
        re.MULTILINE,
    )
    if p.returncode or not match:
        return None
    steps, pc, op, acc, ram, out, flags = match.groups()
    row = {
        "guard": (int(steps), int(pc, 16), int(op, 16)),
        "control": acc,
        "ram": ram,
        "functional": (out, flags),
    }
    for mode in ("slice", "byte"):
        row[mode] = candidate(ram, int(acc, 16), op == "36", mode == "byte")
    return row


def search():
    folder = Path("build/decimal-invalid")
    folder.mkdir(parents=True, exist_ok=True)
    source = next(row[1] for row in LIMITS if row[0] == "repeat-below")

    def keep(row):
        return (
            row
            and row["guard"][1:] == (0x3EA, 0x36)
            and len({row[k] for k in ("slice", "byte", "functional")}) == 3
        )

    trials = []
    for exponent in range(12, 19):
        keys = Case("repeat", "f", source.replace("E15", f"E{exponent}")).stream()
        row = probe(keys)
        trials.append({"exponent": exponent, "contacts": keys, "observation": row})
    orig = min((r["contacts"] for r in trials if keep(r["observation"])), key=len)
    keys = minimize(orig, lambda k: keep(probe(k)))
    row = probe(keys)
    if not keep(row):
        raise ValueError("unstable witness")
    report = {"search": trials, "contacts": keys, "observation": row}
    (folder / "search.json").write_text(json.dumps(report, indent=2) + "\n")
    print("contacts", len(orig), len(keys), row, flush=True)
    return keys, row


if __name__ == "__main__":
    search()
