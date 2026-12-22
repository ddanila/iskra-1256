"""Control-flow probes using cold П12 playback of keyboard programs."""

from . import trainer_program as lab
from .trainer_cases import algol, fortran


def cases():
    integer = "INTEGER I;REAL A;"
    for name, spec, total in [
        ("list", "1,2,4", 7),
        ("range-first", "1 STEP 1 UNTIL 3,7", 13),
        ("item-first", "7,1 STEP 1 UNTIL 3", 13),
        ("ascending", "1 STEP 1 UNTIL 3", 6),
        ("descending", "3 STEP -1 UNTIL 1", 6),
        ("stride", "1 STEP 2 UNTIL 6", 9),
        ("once", "3 STEP 1 UNTIL 3", 3),
    ]:
        yield "loops", "a", name, algol(f"A:=0;FOR I:={spec} DO A:=A+I", integer), total
    yield (
        "loops",
        "a",
        "bound",
        algol("A:=3;FOR I:=1 STEP 1 UNTIL A DO A:=A-1", integer),
        1,
    )
    yield (
        "loops",
        "a",
        "step",
        algol("A:=1;FOR I:=1 STEP A UNTIL 5 DO A:=A+1", integer),
        3,
    )
    yield "loops", "f", "bound", fortran("N=3\nA=0.\nDO 2I=1,N\nN=1\n2A=A+I"), 1
    yield "loops", "f", "step", fortran("N=1\nA=0.\nDO 2I=1,5,N\nN=N+1\n2A=A+I"), 4
    for limit in (1, 5):
        yield (
            "loops",
            "a",
            f"while{limit}",
            algol(f"A:=0;I:=0;FOR I:=I+1 WHILE I<{limit} DO A:=A+I", integer),
            sum(range(1, limit)),
        )
    for name, bounds, total in [
        ("default", "1,3", 6),
        ("single", "3,3", 3),
        ("stride", "1,6,2", 9),
        ("past", "3,1", 3),
    ]:
        yield "loops", "f", name, fortran(f"A=0.\nDO 2I={bounds}\n2A=A+I"), total
    for i in [1, 2]:
        for name, body, total in [
            ("else", f"IF {i}>1 THEN A:=9 ELSE A:=3", 9 if i == 2 else 3),
            ("skip", f"A:=3;IF {i}>1 THEN A:=9", 9 if i == 2 else 3),
            ("same", f"IF {i}>1 THEN A:=9 ELSE A:=9", 9),
            (
                "nested",
                f"IF {i}>1 THEN BEGIN IF 2>1 THEN A:=5 ELSE A:=6 END ELSE A:=7",
                5 if i == 2 else 7,
            ),
        ]:
            yield "branches", "a", name + str(i), algol(body), total
        yield (
            "branches",
            "f",
            f"logical{i}",
            fortran(f"A={i}.\nIF(A>1.)A=9."),
            9 if i == 2 else 1,
        )
    for x in (-1, 0, 1):
        yield (
            "branches",
            "f",
            f"sign{x}",
            fortran(
                f"A={x}.\nIF(A)2,3,4\n2A=1.\nGO TO5\n3A=2.\nGO TO5\n4A=3.\n5CONTINUE"
            ),
            x + 2,
        )
    yield (
        "combined",
        "a",
        "guard",
        algol("A:=0;FOR I:=1,2,4 DO IF I>1 THEN A:=A+I", integer),
        6,
    )
    yield (
        "combined",
        "a",
        "inside",
        algol("A:=0;IF 2>1 THEN FOR I:=1,2,4 DO A:=A+I", integer),
        7,
    )
    yield (
        "combined",
        "a",
        "double",
        algol("A:=0;FOR I:=1,2 DO FOR J:=1,2 DO A:=A+I+J", "INTEGER I,J;REAL A;"),
        12,
    )


def capture(lang, name, source):
    item, block = lab.record(lang, "flow-" + name, source, True)
    key = item["id"]
    (lab.OUT / (key + ".block")).write_bytes(block)
    play, after = lab.run("play-" + key, "<TAPE><DISPLAY>", block, True)
    return (item, b"", block), (play, block, after)


# Independent expected values at body entry. A trailing test may store another
# candidate without executing the body.
BODY = {
    "list": [1, 2, 4],
    "range-first": [1, 2, 3, 7],
    "item-first": [7, 1, 2, 3],
    "ascending": [1, 2, 3],
    "descending": [3, 2, 1],
    "stride": [1, 3, 5],
    "once": [3],
    "single": [3],
    "default": [1, 2, 3],
    "past": [3],
    "while1": [],
    "while5": [1, 2, 3, 4],
    "step": [1, 3],
    "guard": [1, 2, 4],
    "inside": [1, 2, 4],
}
BRANCH = {
    "else1": ["false"],
    "else2": ["true"],
    "skip1": ["false"],
    "skip2": ["true"],
    "same1": ["false"],
    "same2": ["true"],
    "nested1": ["false"],
    "nested2": ["true", "true"],
    "logical1": ["false"],
    "logical2": ["true"],
    "sign-1": ["negative"],
    "sign0": ["zero"],
    "sign1": ["positive"],
    "guard": ["false", "true", "true"],
    "inside": ["true"],
}


def check(name, lang, report, total):
    from decimal import Decimal

    steps = {u["step"]: u for u in report["updates"]}
    outcomes = [d["outcome"] for d in report["decisions"]]
    lab.require(outcomes == BRANCH.get(name, []), name, outcomes)
    actual = []
    for visit in report["loops"]:
        lab.require("exit" in visit, name, "unclosed loop")
        lab.require(visit["savedCursors"], name, "no matching cursor push/pop")
        actual.append(
            [int(steps[row["counter"]]["value"]) for row in visit["iterations"]]
        )
    expected = [BODY[name]] if name in BODY else []
    if name == "bound":
        expected = [[1, 2]] if lang == "a" else [[1]]
    if name in ("item-first", "range-first"):
        saved = report["loops"][0]["savedCursors"]
        last = 0xDB if name == "range-first" else 0xD3
        lab.require(
            [s["cursor"] for s in saved] == [0xC9, 0xCD, last], name, "mixed cursors"
        )
        lab.require(
            saved[1]["reads"][-1]["step"] < saved[0]["reads"][0]["step"]
            and saved[0]["reads"][-1]["step"] < saved[2]["writes"][0]["step"]
            and saved[1]["writes"][0]["ram"] == saved[2]["writes"][0]["ram"] == 0xFF6,
            name,
            "cursor reuse",
        )
    if name == "list":
        lab.require(
            [s["cursor"] for s in report["loops"][0]["savedCursors"]]
            == [0xC9, 0xCD, 0xD2, 0xD7],
            name,
            "list cursors",
        )
    if name == "double":
        expected = [[1, 2], [1, 2], [1, 2]]
        outer, *inner = report["loops"]
        lab.require(
            all(v["parent"] == outer["start"]["step"] for v in inner), name, "parent"
        )
    lab.require(actual == expected, name, actual)
    values = [Decimal(u["value"]) for u in steps.values() if u["name"] == "A"]
    lab.require(values and values[-1] == total, name, values)
    if name in (
        "list",
        "default",
        "ascending",
        "descending",
        "stride",
        "once",
        "past",
        "single",
        "while1",
        "while5",
        "inside",
        "guard",
    ):
        from itertools import accumulate

        lab.require(
            values
            == [0, *accumulate(i for i in actual[0] if name != "guard" or i > 1)],
            name,
            values,
        )
    if name in (
        "skip1",
        "logical1",
        "same1",
        "same2",
        "else1",
        "else2",
        "nested1",
        "nested2",
    ):
        lab.require(len(values) == 1, name, "unexpected assignment")
    if name in ("default", "ascending", "past"):
        lab.require(
            steps[report["loops"][0]["counterStores"][-1]]["value"] == "4",
            name,
            "terminal value",
        )


def generate(group, jobs):
    from .trainer_program_inspect import inspect_block

    runs = {}
    trials = []
    for category, lang, name, source, total in cases():
        if group in ("loops", "branches") and category != group:
            continue
        write, read = capture(lang, name, source)
        trials.extend([write, read])
        item, block, after = read
        key = write[0]["id"]
        lines = item["output"].splitlines()
        lab.require(
            lines[-1] == "!0017 STOP"
            and float(lines[-2].split("=")[-1]) == total
            and after == block,
            key,
            lines,
        )
        run = lab.execution_record(block, lines[-2], lab.display_events(item["id"]))
        runs[key] = run
        report = inspect_block(block, runs)
        check(name, lang, report, total)
        # Keep the originating program, media and contact streams together.
        report.update(source=source, record=write[0], playback=item)
        writes = [
            e
            for e in lab.observations(key, range(0xA8, 0x4A8))
            if e["op"] == "W" and e["contact"] != "29"
        ]
        report["translationWrites"] = writes
        for control in report["controls"]:
            for i in control.get("selectors", []):
                val = block[lab.tape.ADDRESSES.index(i)]
                # The shared append helper also emits literal digits. Distinguish
                # translated separators from input tokens by the saved return PC.
                ret = "2676" if val in (0xD0, 0xD1, 0xD2) else "2c1d"
                marker = next(
                    (
                        e
                        for e in writes
                        if e["ram"] == i
                        and e["byte"] == val
                        and e["stack"][:2] == ["21f0", ret]
                    ),
                    None,
                )
                readers = [
                    e for e in run["cursorEvents"] if e["ram"] == i and e["byte"] == val
                ]
                lab.require(marker is not None, key, ("selector writer", i))
                control.setdefault("markers", []).append(
                    {"writer": marker, "readers": readers}
                )
        lab.save(key + ".json", report)
    lab.save(group + "-execution.json", runs)
    if group == "verify":
        lab.verify(trials, jobs, "flow-circuit.json")
    print("Verified", len(runs), "cold playback paths in", lab.OUT)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=["loops", "branches", "flow", "verify"])
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    generate(args.group, args.jobs)
