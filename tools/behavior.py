"""Small keyboard experiments, including controls and known verification limits."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import circuit, circuit_library, ram64, trainer_limits
from .trainer_cases import Case, algol, fortran
from .trainer_coverage import session
from .credits import listing
from .evidence import stamp

OUT = Path("build/research")
RUN = "<DISPLAY>"
DOUBLE = "<D-RUN><DISPLAY>"
BOOLEAN = {
    2: ("1.00001", "1.00000000001"),
    3: ("1.00100", "1.00000000100"),
    4: ("0.10000", "1.00000010000"),
    5: ("1.00000", "1.00001000000"),
    6: ("1.00000", "1.00100000000"),
    7: ("1.00000", "0.10000000000"),
    8: ("1.00000", "1.00000000000"),
}
CAPACITY = fortran("DIMENSION X(999)\nX(999)=7.\nA=X(999)")


def boolean(size, index, mode, ram=4):
    name = f"boolean-{size}-{index}-{mode}-{ram}"
    source = algol(f"A:=1;X[{index}]:=TRUE", f"BOOLEAN ARRAY X[1:{size}];REAL A;")
    values = BOOLEAN[size] if index == 2 else BOOLEAN[8]
    return (
        Case(name, "a", source, keys=(RUN, DOUBLE)[mode], ram=ram),
        "A=" + values[mode],
        "E22",
    )


def cases(smoke):
    for index in (1, 2):
        for mode in (0, 1):
            yield boolean(3, index, mode)
    if smoke:
        return
    for size in sorted(BOOLEAN.keys() - {3}):
        for index in (1, 2):
            for mode in (0, 1):
                yield boolean(size, index, mode)
    for i, expression in enumerate(("0", "1", "2", "2.")):
        yield (
            Case(f"power-{i}", "f", fortran(f"A={expression}**(-1)")),
            ("0.500000E+00" if i == 3 else "0.0"),
            "99",
        )
    yield Case("power-algol", "a", algol("A:=0**(-1)")), "!0115 ERROR", "99"
    for i, seq in enumerate(("1 STEP 1 UNTIL 3,7", "7,1 STEP 1 UNTIL 3")):
        yield (
            Case(
                f"mixed-{i}",
                "a",
                algol(f"A:=0;FOR I:={seq} DO A:=A+I", "INTEGER I;REAL A;"),
            ),
            "A=13.0000",
            "E20",
        )
    yield Case("capacity", "f", CAPACITY), "!0013 TOO BIG", "114"
    yield Case("decimal", "f", trainer_limits.LIMITS[-1][1]), "!0104 ERROR", "195"


def trainer_row(spec):
    case, expected, question = spec
    retired, _, screen, paper = session(case)
    output = screen.split("!0003 RUN", 1)[-1].strip()
    if expected not in [line.strip() for line in output.splitlines()] or paper:
        raise ValueError((case.name, expected, output, paper))
    return dict(
        id=case.name,
        image="trainer",
        language=case.lang,
        source=case.source,
        contacts=case.stream(),
        mode="RUN" if case.keys == RUN else "D-RUN",
        ramKiB=case.ram,
        output=output,
        expected=expected,
        retired=retired,
        question=question,
    )


def p7_row(name, lines, ram=4):
    row = ram64.session(ram, lines)
    output = "\n".join(s.strip() for s in row.pop("screen") if s.strip())
    row.update(id=name, image="p7", source="\n".join(lines), output=output, mode="СЧЕТ")
    return row


def countdown(reg, recovery=False):
    lines = [
        "СБРОС",
        f"№ 3=>{reg}",
        f"№ ЦИКЛ({reg},1ЗН,0)",
        f"№ ПЕЧАТЬ({reg},)",
        "№ ЦИКЛ*",
        "СЧЕТ",
    ]
    if recovery:
        lines.append("1+2=>А01")
    name = "recover" if recovery else "integer" if reg == "И00" else "real"
    row = p7_row("countdown-" + name, lines)
    out = row["output"]
    numbers = [float(x) for x in out.splitlines() if x.replace(".", "").isdigit()]
    if (
        numbers != [3, 2, 1, 0]
        or ("OШИБKA 7" in out) != (reg == "И00")
        or (recovery and "= 3.0000000" not in out)
    ):
        raise ValueError(row)
    row.update(
        question="45", expected="3, 2, 1, 0" + (" then error 7" if reg == "И00" else "")
    )
    return row


def store(row):
    # This shorter listing relocates the variables relative to a-array-alias.
    step, address = {
        "boolean-3-1-0-4": (182187, "00f0"),
        "boolean-3-2-0-4": (182286, "00f4"),
        "boolean-3-1-1-4": (183692, "00f6"),
        "boolean-3-2-1-4": (183793, "00fd"),
    }[row["id"]]
    case = Case(
        row["id"], "a", row["source"], keys=RUN if row["mode"] == "RUN" else DOUBLE
    )
    trace = circuit_library.trainer_window(case, step, step)
    if [
        b"w",
        str(step).encode(),
        address.encode(),
        b"01",
        b"ff",
    ] not in trace or not any(t[0] == b"R" and t[2] == b"223f" for t in trace):
        raise ValueError(trace)
    return dict(step=step, address=address, pc="223F", value=1)


def historical():
    for figure, answer in [
        (28, "10.000000 22.000000 8.1830695"),
        (32, "0.0000000 22.000000 7.6912861"),
    ]:
        source = Path(f"examples/figure{figure}.txt")
        row = p7_row(f"figure-{figure}", listing(source).splitlines())
        if answer not in row["output"]:
            raise ValueError(row)
        yield dict(row, reference=str(source), expected=answer, question="28")


def verify(row):
    if row["ramKiB"] > 8:
        row["verification"] = "native only, edge RAM limit"
    elif row["id"] == "decimal":
        trainer_limits.check(*trainer_limits.LIMITS[-1])
        row["verification"] = "matched prefix, decimal guard at $03EA"
    else:
        replay = circuit_library.replay(row, row["image"] == "trainer", row["retired"])
        if not replay["matched"]:
            raise ValueError(replay)
        row.update(verification="circuit matched", circuit=replay)
        if row["id"].startswith("boolean-3-") and row["ramKiB"] == 4:
            row["store"] = store(row)
    return row


def configurations(smoke):
    for ram in [4, 8] if smoke else [4, 8, 16, 32, 64]:
        row = p7_row(f"precedence-{ram}", [ram64.PROBE], ram)
        expected = ram64.ERROR if ram == 64 else "= 7.0000000"
        if expected not in row["output"]:
            raise ValueError(row)
        row.update(expected=expected, mode="direct", question="189")
        yield row
        for mode in (0, 1):
            yield trainer_row(boolean(3, 2, mode, ram))
            yield trainer_row(
                (
                    Case(
                        f"capacity-{ram}-{mode}",
                        "f",
                        CAPACITY,
                        ram=ram,
                        keys=(RUN, DOUBLE)[mode],
                    ),
                    "!0013 TOO BIG",
                    "114",
                )
            )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("target")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    group, stage = args.target.split("-")
    smoke = stage == "smoke"
    verified = stage in ("verify", "report")
    OUT.mkdir(exist_ok=True, parents=True)
    circuit_library.FOLDER.mkdir(exist_ok=True, parents=True)
    starts = []
    devices = []
    if group == "defects":
        rows = [trainer_row(s) for s in cases(smoke)]
        rows.extend([countdown("А00"), countdown("И00"), countdown("И00", True)])
    else:
        rows = list(configurations(smoke))
        rows.extend(historical())
        if verified:
            starts = json.loads((circuit.OUT / "matrix.json").read_text())
    if verified:
        with ThreadPoolExecutor(args.jobs) as pool:
            rows = list(pool.map(verify, rows))
            if group == "configuration":
                from . import device_experiments

                devices = list(
                    pool.map(device_experiments.compare, device_experiments.controls())
                )
    target = OUT / (group if verified else args.target)
    data = dict(cases=rows, startup=starts, devices=devices)
    path = target.with_suffix(".json")
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    stamp(path, args.target, vars(args))
    lines = [
        "# " + group.title(),
        "",
        "Observed output is a model prediction. Mode and RAM are part of each experiment.",
        "",
    ]
    for row in rows:
        lines.extend(
            [
                "## " + row["id"],
                "",
                f"{row['ramKiB']} KiB · {row['mode']} · {row.get('verification', 'native')} · question {row['question']}",
                "",
                "```text",
                row["source"],
                "```",
                "",
                "```text",
                row["output"],
                "```",
                "",
            ]
        )
    if devices:
        lines.extend(
            [
                "## Device replies",
                "",
                "Case | Retired | Display bytes | Printer bytes",
                "---|---:|---:|---:",
            ]
        )
        for d in devices:
            c = d["circuit"]
            lines.append(
                f"{d['id']} | {d['retired']} | {c['displayBytes']} | {c['printerBytes']}"
            )
        lines.append("")
    if starts:
        lines.extend(
            [
                "## Startup",
                "",
                "Image | Seed | Stage | Stop | PC",
                "---|---|---|---|---",
            ]
        )
        lines.extend(
            " | ".join(
                str(r.get(k, "")) for k in ("image", "seed", "stage", "stop", "pc")
            )
            for r in starts
        )
    target.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print(path, len(rows), "keyboard experiments", len(starts), "startup comparisons")


if __name__ == "__main__":
    main()
