"""Bounded search at the guarded A6 dispatch. Never write an image."""

import json
import subprocess
import sys
from collections import Counter

from .literature_run import OUT, Runs, contacts, image

FIELDS = ['#"ABCDEFGH"=>СА00', '#"12345678"=>СА01']
EXPECTED = "ABCDEFGH12345678END\n\r:"
RETAINED = ["1758", "1759", "175a"]


def fixture(args=None, device=12):
    select = [] if args is None else [f"#СЕЛЕКТ(13,{device},0)"]
    return contacts(
        FIELDS + select + [f"#ВЫВОДМ({args or ',,'},СА00,2)", '#ПЕЧАТЬ("END",)', "СЧЕТ"]
    )


def enumerate_pairs(rom):
    data = rom + " ".join(fixture()).encode()
    log = subprocess.check_output(
        ["build/circuit/output-search", EXPECTED], input=data, timeout=120
    )
    (OUT / "output-pairs.tsv").write_bytes(log)
    pairs = dict(line.split() for line in log.decode().splitlines())
    if list(pairs) != [f"{i:04x}" for i in range(65536)]:
        raise ValueError("incomplete search")
    return {
        "counts": Counter(pairs.values()),
        "call13": Counter(v for k, v in pairs.items() if int(k, 16) < 8192),
        "matches": [k for k, v in pairs.items() if v == "match"],
        "limit": 30000,
    }


def verify(mode):
    rom = image("p7")
    runs = Runs(mode == "diff")
    runs.run("guard", fixture(), gap=True)
    stats = enumerate_pairs(rom) if mode != "probe" else {"matches": RETAINED}
    survivors = []
    for pair in stats["matches"]:
        s, p, _ = runs.run(
            "delimiter-" + pair, fixture("64,43,33"), overlay=bytes.fromhex(pair)
        )
        if p == "CDEFGH123" and s.endswith("\r\nEND\n\r:") and "OШИБKA" not in s:
            survivors.append(pair)
    if survivors != RETAINED:
        raise ValueError(stats)
    stats["retained"] = survivors
    for name, args, expected in [
        ("screen", None, EXPECTED),
        ("count", "05,,", "ABCDE"),
        ("start", ",43,", "CDEFGH12345678"),
        ("end", ",,33", "ABCDEFGH123"),
        ("short", "06,43,33", 37),
        ("missing", "64,2B,24", 37),
        ("absent", ",,", 43),
    ]:
        states = set()
        for pair in survivors:
            s, p, _ = runs.run(
                name + "-" + pair,
                fixture(args, 32 if name == "absent" else 12),
                overlay=bytes.fromhex(pair),
            )
            row = runs.records[-1]
            states.add((s, p, row["ramSHA256"]))
            if isinstance(expected, int):
                ok = (
                    f"OШИБKA {expected}\r\n" in s
                    and not p
                    and "END" not in s.split(":CЧET ")[-1]
                )
            else:
                ok = "OШИБKA" not in s and (
                    s.endswith(EXPECTED) and not p
                    if args is None
                    else p == expected and s.endswith("\r\nEND\n\r:")
                )
            if not ok or "20E8" not in row["sites"]:
                raise ValueError((name, pair, s, p))
        if len(states) != 1:
            raise ValueError((name, "different final states"))
    # Exercise direction changes and all eight data bits across two 256-byte pages.
    adc = contacts(
        [
            "#СЕЛЕКТ(1,0,10)",
            "#СЕЛЕКТ(12,32,0)",
            "#32=>И12",
            "#11=>И14",
            "#32=>И13",
            "#F07",
            "#ВВОДМ(,,,СА00,2)",
            "#СЕЛЕКТ(13,12,0)",
            "#ВЫВОДМ(,,,СА00,2)",
            '#ПЕЧАТЬ("END",)',
            "СЧЕТ",
        ]
    )
    samples = b"".join(i.to_bytes(2, "big") for i in range(0, 512, 2))
    for pair in survivors:
        s, _, _ = runs.run("binary-" + pair, adc, adc=True, overlay=bytes.fromhex(pair))
        row = runs.records[-1]
        if (
            row["printerBytes"] != samples.hex()
            or "OШИБKA" in s
            or not s.endswith("\r\nEND\n\r:")
            or not {"3757", "20E8", "3788", "37EA"} <= set(row["sites"])
        ):
            raise ValueError(("binary", pair))
    if image("p7") != rom:
        raise ValueError("firmware changed")
    print(stats)
    runs.save("output-" + mode)
    (OUT / ("output-" + mode + "-summary.json")).write_text(
        json.dumps(stats, indent=2) + "\n"
    )


if __name__ == "__main__":
    verify(sys.argv[1])
