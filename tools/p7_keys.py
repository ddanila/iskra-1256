"""One-contact cold starts on П7. Compare both 007-30 registers."""

import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from .console import display
from .reading_stops import ordered_stops

# Reuse existing audit witnesses with their recorded memory sizes.
RECORDED = {16: 8, 91: 8, 106: 8, 144: 4, 172: 4, 219: 4}
PAIRS = (1, 17, 45, 92, 106, 107)


def single(key):
    shifted = bool(key & 128)
    switch = 1 + (key & 127)
    if not 1 <= switch <= 107 or not 0 <= key < 256:
        raise ValueError(f"No character contact for {key}")
    suffix = f"switch-{switch}" + ("-shift" if shifted else "")
    if key in RECORDED:
        suffix = str(key)
    run = {
        "image": "p7",
        "id": f"p7-{suffix}",
        "ramKiB": RECORDED.get(key, 4),
        "contacts": [f"{key:02x}"],
    }
    if key in RECORDED:
        run["adc"] = False
    return run


EXAMPLES = {
    run["id"]: run
    for sw in PAIRS
    for shift in (0, 128)
    for run in (single(sw - 1 + shift),)
}


def translate(key):
    """Return a ROM slot or an operator number. These paths are disjoint."""
    pos = key & 127
    if pos == 106:
        return 0x25B, None
    if pos >= 91:
        return None, pos - 90 + (15 if key >= 128 else 0)
    if 16 <= pos < 75 and key >= 128:
        return 0x24C + pos, None
    return 0x200 + pos, None


def example(name):
    key = int(EXAMPLES[name]["contacts"][0], 16)
    pos = key & 127
    heading = "Shift S" if key >= 128 else "Press S"
    text = {
        0: "0",
        16: "+" if key >= 128 else ";",
        44: "J" if key >= 128 else "Й",
        106: "",
    }
    return {
        "group": "One keyboard contact in П7",
        "title": heading + str(pos + 1) + f" (${key:02X})",
        "contact": key,
        "display": ":" + text[pos]
        if pos in text
        else ":\r\n" + "\t" * 10 + "OШИБKA 13\r\n:",
    }


def guide(name, rows, mark):
    key = example(name)["contact"]
    index, operator = translate(key)
    stop = ordered_stops(name, rows, mark)
    stop(
        0x44D,
        "Read the contact",
        f"A5 holds ${key:02X}. Compare the other register of the same key.",
        read=(29, key),
    )
    stop(
        0x450,
        "Keep the position",
        "The low seven bits count from zero. The original byte is still in A5.",
        write=(24, key & 127),
    )
    if operator:
        stop(
            0x45E,
            "Bypass the translation table",
            "The position is at least $5B. S107 would have branched earlier.",
            dest=0x4B7,
        )
        stop(
            0x4BF,
            "Call the upper bank",
            "The high bit of the original key determines which bias to supply.",
            acc=0x35 if key >= 128 else 0xA6,
            dest=0x36EA,
        )
        stop(
            0x36EB,
            f"Select operator {operator}",
            "Save the wrapped sum at $10. No operator line is available on an empty machine.",
            write=(16, operator),
        )
        stop(
            0x4C1,
            "Prepare a new line",
            "The subtraction after the store returned $FF. Set only the low digit of A3.",
            acc=255,
        )
        return
    if index == 0x25B:
        stop(
            0x459,
            "Recognize S107",
            "XOR with $6A gives zero. Both registers select the same last control entry.",
            dest=0x47D,
        )
    if index >= 0x25C:
        stop(
            0x46D,
            "Rebase the shifted row",
            "Add $DB and $F1 to the original contact. Removing $34 is equivalent to adding $4C to the stripped position.",
        )
    stop(
        0x472,
        "Keep a compact index",
        f"Save ${index & 255:02X} in B4. The trainer would use the original contact.",
        write=(36, index & 255),
    )
    row = stop(
        0x2DF,
        "Read the table",
        f"The index selects ${index:04X} on page two.",
        acc=index & 255,
    )
    stop(
        0x2E0,
        "Replace the raw contact",
        f"The result ${row[8]:02X} replaces A5. The caller tests its high bit for expansion.",
        write=(29, row[8]),
    )


def check(key):
    from .firmware_search import profile, verify

    run = single(key)
    with TemporaryDirectory() as folder:
        trace = Path(folder) / "single.trace"
        fresh, events = profile(run, trace)
        if not events:
            raise ValueError(f"No keyboard wait at {key:02X}")
        paired, repeated, digest = verify(fresh)
        if fresh != paired or events != repeated:
            raise ValueError(f"Different keyboard runs at {key:02X}")
        reads = []
        writes = []
        for line in trace.read_bytes().splitlines():
            if line.startswith(b"K "):
                continue
            r = line.split()
            pc = int(r[0])
            if pc == 0x02DF:
                reads.append(int(r[7]))
            if pc == 0x36EB:
                if list(map(int, r[-5:-2])) != [1, 16, 255]:
                    raise ValueError("Missing operator store")
                writes.append(int(r[-1]))
        slot, operator = translate(key)
        if reads != ([] if slot is None else [slot]) or writes != (
            [] if operator is None else [operator]
        ):
            raise ValueError((key, reads, writes))
        return (
            1 + (key & 127),
            key >> 7,
            f"{key:02X}",
            f"{slot:04X}" if slot else "",
            operator,
            fresh["retired"],
            digest,
        )


def validate(name, output):
    if display(output) != example(name)["display"]:
        raise ValueError(f"П7 contact output changed for {name}")


def main():
    report = Path("build/firmware-audit/p7/keyboard.csv")
    report.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(5) as pool, report.open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(
            [
                "switch",
                "shift",
                "contact",
                "slot",
                "operator",
                "steps",
                "circuit_sha256",
            ]
        )
        writer.writerows(pool.map(check, (k + s for k in range(107) for s in (0, 128))))
    print(f"Matched every ordinary switch in both registers. See {report}")


if __name__ == "__main__":
    main()
