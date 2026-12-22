"""Cold, paired branch probes for E14 through E17."""

import hashlib
import json
import os
import subprocess
from pathlib import Path

from .cassette_grammar import ARRAY, PRINT
from .circuit import image
from .console import display
from .evidence import stamp
from .literature_run import contacts
from .trainer_cases import Case, algol

OUT = Path("build/research/branches")
LIMIT = 2000000


def run(name, keys, pcs, tape=None, trainer=False, physical=False):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env["ISKRA_WATCH_PC"] = pcs
    if physical:
        env["ISKRA_TAPE_MODEL"] = "physical"
    options = [] if tape is None else ["1", "0", str(len(tape))]
    data = (
        image("trainer" if trainer else "p7") + (tape or b"") + " ".join(keys).encode()
    )

    def execute(engine):
        return subprocess.check_output(
            [
                "build/circuit/library-" + engine,
                str(int(trainer)),
                "0",
                "0",
                "4",
                str(LIMIT),
                "0",
                *options,
            ],
            env=env,
            input=data,
            timeout=180,
        )

    ref = execute("reference")
    if execute("edge") != ref:
        raise ValueError((name, "circuit mismatch"))
    rows = ref.decode().splitlines()
    stops = [x for x in rows if x.startswith("S ")]
    waits = [x for x in rows if x.startswith("W ")]
    if stops or len(waits) != len(keys) + 1:
        raise ValueError((name, stops, len(waits), len(keys)))
    screen = display(bytes(int(x.split()[2], 16) for x in rows if x.startswith("D ")))
    trace = [x for x in rows if x.startswith("R ")]
    medium = next(
        (bytes.fromhex(x.split(" ", 7)[7]) for x in rows if x.startswith("T ")), None
    )
    return {
        "id": name,
        "contacts": keys,
        "screen": screen,
        "trace": trace,
        "final": waits[-1],
        "digest": hashlib.sha256(ref).hexdigest(),
        "circuit": True,
        "watch": pcs,
        "physical": physical,
        "trainer": trainer,
        "medium": None if tape is None else tape.hex(),
    }, medium


def check(row, ok):
    if not ok:
        raise ValueError((row["id"], row["trace"][:10], row["screen"][-60:]))


def probes():
    for var in ("А00", "А31", "А32", "И00", "И15", "И16"):
        for width in ("0.0", "1.1", "9.0", "10.1", "15.0", "16.0"):
            row, _ = run(
                f"format-{var}-{width}",
                contacts([f"ПЕЧАТЬ({var}({width}),)"]),
                "0438,043a,076a,076b,34cb",
            )
            trace = row["trace"]
            if var in ("А32", "И16"):
                check(row, not trace and "OШИБKA 1" in row["screen"])
            else:
                if var[0] == "А":
                    path = ["0438", "043a", "34cb"]
                    check(
                        row,
                        len(trace) == 3
                        and trace[1].split()[5] == "0442"
                        and all(x.split()[-2][-1] == "2" for x in trace)
                        and trace[-1].split()[5] == "34b3",
                    )
                else:
                    path = ["076a", "076b", "34cb"]
                    check(
                        row,
                        len(trace) == 3
                        and trace[0].split()[6] == "A=00"
                        and all(x.split()[-2][-1] == "1" for x in trace[1:])
                        and trace[-1].split()[5] == "34cd",
                    )
                check(row, [x.split()[2] for x in trace] == path)
            yield row

    row, block = run("record", contacts(ARRAY), "364d", b"")
    check(row, block[4:6] == b"AB" and block[13:15] == b"CD")
    yield row
    for offset, values, retries in [
        (None, [65, 67], 0),
        (4, [23, 23], 2),
        (5, [65, 67], 0),
        (13, [65, 23, 23], 2),
        (14, [65, 67], 0),
    ]:
        medium = bytearray(block)
        if offset is not None:
            medium[offset] = 23
        row, _ = run(
            f"field-{offset}",
            contacts(['ВВОДА("ИК",СА00,2)', PRINT]),
            "364d,3650,3652,3671",
            medium,
        )
        reads = [
            int(x.split()[6].removeprefix("A="), 16)
            for x in row["trace"]
            if x.split()[2] == "364d"
        ]
        check(
            row,
            reads == values
            and sum(x.split()[2] == "3652" for x in row["trace"]) == retries
            and ("OШИБKA 46" in row["screen"]) == bool(retries)
            and ("<17>" in row["screen"]) == (offset in (5, 14)),
        )
        yield row

    for name, tape, physical in [
        ("absent", None, False),
        ("mounted", b"", False),
        ("wind", None, True),
    ]:
        lines = (["F04(1)"] if physical else []) + ["F04(2)"]
        row, _ = run(
            name,
            contacts(lines),
            "1f5f,1f7c,1f7d,1f7e,1f83,1f88",
            tape,
            physical=physical,
        )
        trace = row["trace"]
        if name == "absent":
            check(row, not trace and "OШИБKA 43" in row["screen"])
        else:
            check(
                row,
                [x.split()[2] for x in trace]
                == ["1f5f", "1f7c", "1f7d", "1f7e", "1f83", "1f88"] * len(lines)
                and "A=02" in trace[-5]
                and "OUT=0f" in trace[-5]
                and [x.split()[-2][2] for x in trace[-5:]] == list("22212")
                and trace[-1].split()[5] == "1f8a",
            )
        yield row

    for spec in ("1 STEP 1 UNTIL 3,7", "7,1 STEP 1 UNTIL 3"):
        src = algol(f"A:=0;FOR I:={spec} DO A:=A+I", "INTEGER I;REAL A;")
        row, _ = run(
            "workspace-" + spec,
            Case("a", "a", src).stream(),
            "2463,2465,2466,246a,246e",
            trainer=True,
        )
        trace = [x.split() for x in row["trace"]]
        modes = set()
        i = 0
        while i < len(trace):
            mode = trace[i][6]
            modes.add(mode)
            zero = mode == "A=00"
            path = ["2463", "2465", "2466"] + (["246a", "246e"] if zero else [])
            check(
                row,
                [x[2] for x in trace[i : i + len(path)]] == path
                and trace[i + 2][5] == ("2468" if zero else "2473"),
            )
            i += len(path)
        check(row, modes == {"A=00", "A=01"})
        yield row


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    records = list(probes())
    (OUT / "report.json").write_text(
        json.dumps(
            {"ramKiB": 4, "budget": LIMIT, "records": records},
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )
    stamp(OUT / "report.json", "branch-controls-verify", {"budget": LIMIT})
    print("Matched", len(records), "cold branch controls")
