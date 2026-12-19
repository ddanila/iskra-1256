"""Cold array probes. Expectations are independent of the inspector."""

import argparse

from . import trainer_program as lab
from .trainer_cases import algol, fortran


def cases():
    for lang in "af":
        a = lang == "a"

        def source(size, idx, a=a):
            return (
                algol(f"X[{idx}]:=7;A:=X[{idx}]", f"ARRAY X[1:{size}];REAL A;")
                if a
                else fortran(f"DIMENSION X({size})\nX({idx})=7.\nA=X({idx})")
            )

        for name, size, idx in [
            ("first", 3, 1),
            ("last", 3, 3),
            ("page", 65, 65),
            ("wide", 65, 64),
        ]:
            yield "layout", lang, name, source(size, idx), 7
        yield (
            "layout",
            lang,
            "order",
            algol("X[1,2]:=7;X[2,1]:=5;A:=X[1,2]+X[2,1]", "ARRAY X[1:2,1:3];REAL A;")
            if a
            else fortran("DIMENSION X(2,3)\nX(1,2)=7.\nX(2,1)=5.\nA=X(1,2)+X(2,1)"),
            12,
        )
        yield (
            "execution",
            lang,
            "matrix",
            algol(
                "X[1,1]:=1;X[1,2]:=2;X[2,2]:=4;A:=0;FOR I:=1 STEP 1 UNTIL 2 DO A:=A+X[1,I]*X[I,2]",
                "INTEGER I;REAL A;ARRAY X[1:2,1:2];",
            )
            if a
            else fortran(
                "DIMENSION X(2,2)\nX(1,1)=1.\nX(1,2)=2.\nX(2,2)=4.\nA=0.\nDO 2I=1,2\n2A=A+X(1,I)*X(I,2)"
            ),
            10,
        )
        yield (
            "execution",
            lang,
            "sum",
            algol(
                "X[1]:=2;X[2]:=5;X[3]:=8;A:=0;FOR I:=1 STEP 1 UNTIL 3 DO A:=A+X[I]",
                "INTEGER I;REAL A;ARRAY X[1:3];",
            )
            if a
            else fortran(
                "DIMENSION X(3)\nX(1)=2.\nX(2)=5.\nX(3)=8.\nA=0.\nDO 2I=1,3\n2A=A+X(I)"
            ),
            15,
        )
        for n, i in [("below", 0), ("above", 4)]:
            yield "errors", lang, n, source(3, i), "0105"
    for n, d, b, t in [
        ("negative", "ARRAY X[-2:2];", "X[-1]:=7;A:=X[-1]", 7),
        ("zero", "ARRAY X[0:2];", "X[0]:=7;A:=X[0]", 7),
        ("integer", "INTEGER ARRAY X[1:3];", "X[2]:=7;A:=X[2]", 7),
        ("boolean", "BOOLEAN ARRAY X[1:3];", "X[1]:=TRUE;A:=IF X[1] THEN 1 ELSE 0", 1),
        ("alias", "BOOLEAN ARRAY X[1:3];", "X[2]:=TRUE;A:=IF X[2] THEN 1 ELSE 0", 1),
        ("two", "ARRAY X[1:2];ARRAY Y[1:3];", "X[1]:=2;Y[2]:=4;A:=X[1]+Y[2]", 6),
    ]:
        yield "layout", "a", n, algol(b, d + "REAL A;"), t
    yield (
        "execution",
        "a",
        "nested",
        algol(
            "X[1]:=2;X[2]:=5;A:=0;FOR I:=1,2 DO FOR J:=1,2 DO IF J>1 THEN A:=A+X[I]",
            "INTEGER I,J;REAL A;ARRAY X[1:2];",
        ),
        7,
    )
    yield (
        "execution",
        "a",
        "rewrite",
        algol("X[1]:=2;X[1]:=X[1]+X[1];A:=X[1]", "ARRAY X[1:2];REAL A;"),
        4,
    )
    for name, i in [("row", "3,1"), ("column", "1,4")]:
        yield (
            "errors",
            "a",
            name,
            algol(f"X[{i}]:=7;A:=1", "ARRAY X[1:2,1:3];REAL A;"),
            "0105",
        )
    yield (
        "errors",
        "a",
        "fraction",
        algol("X[1.1]:=1;A:=1", "ARRAY X[1:2];REAL A;"),
        "0104",
    )
    yield "errors", "a", "unset", algol("A:=X[1]", "ARRAY X[1:2];REAL A;"), "0102"


def capture(group):
    trials = []
    runs = {}
    for category, lang, name, source, total in cases():
        if group not in ("arrays", "verify", category):
            continue
        item, block = lab.record(lang, "array-" + name, source, True)
        key = item["id"]
        (lab.OUT / (key + ".block")).write_bytes(block)
        keys = "<TAPE>" + ("<D-RUN>" if name == "wide" else "") + "<DISPLAY>"
        play, after = lab.run("play-" + key, keys, block, True)
        lines = play["output"].strip().splitlines()
        lab.require(block == after, key, "medium changed")
        if isinstance(total, str):
            lab.require(lines[-1] == "!" + total + " ERROR", key, lines)
        else:
            lab.require(
                lines[-1] == "!0017 STOP" and float(lines[-2].split("=")[-1]) == total,
                key,
                lines,
            )
        trials.extend([(item, b"", block), (play, block, after)])
        runs[key] = {"record": item, "playback": play, "source": source}
        print(key, lines[-1], flush=True)
    if group in ("errors", "arrays", "verify"):
        source = algol("X[1,2]:=1", "ARRAY X[1:2];")
        item, after = lab.run("a-array-arity", lab.program(source) + "<RECORD>")
        lab.require("!2376 ERROR" in item["output"], "arity", item["output"])
        trials.append((item, b"", after))
        lab.save("a-array-arity.json", item)
    lab.save("array-" + group + "-inputs.json", runs)
    return trials, runs


def analyze(runs, group):
    from .trainer_program_inspect import inspect_block

    executions = {}
    for key, info in runs.items():
        block = (lab.OUT / (key + ".block")).read_bytes()
        play = info["playback"]
        lines = play["output"].strip().splitlines()
        output = lines[-2] if lines[-1] == "!0017 STOP" else lines[-1]
        run = lab.execution_record(block, output, lab.display_events(play["id"]))
        executions[key] = run
        report = inspect_block(block, {key: run})
        arrays = report["arrays"]
        name = key.split("-", 2)[2]
        lab.require(len(arrays) == (2 if name == "two" else 1), key, "declaration")
        for a in arrays:
            lab.require(
                "base" in a and a["precision"] == (12 if name == "wide" else 6), key, a
            )
        if name == "order":
            offsets = [1, 3] if key[0] == "a" else [2, 1]
            pointers = [
                int(e["pointer7"], 16) for e in run["writes"] if e["pc"] == "3f75"
            ]
            lab.require(
                pointers == [arrays[0]["base"] + 4 * i for i in offsets * 2],
                key,
                pointers,
            )
        report.update(info)
        lab.save(key + ".json", report)
    lab.save(
        ("arrays" if group in ("verify", "arrays") else "array-" + group)
        + "-execution.json",
        executions,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "group", choices=["layout", "execution", "errors", "arrays", "verify"]
    )
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    trials, runs = capture(args.group)
    analyze(runs, args.group)
    if args.group == "verify":
        lab.verify(trials, args.jobs, "arrays-circuit.json")


if __name__ == "__main__":
    main()
