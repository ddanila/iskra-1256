"""Reproduce call and expression evidence from keyboard entry and cold playback."""

import argparse

from . import trainer_program as lab
from .reading_cases import TRAINER
from .trainer_cases import algol, fortran


def cases():
    fun = "REAL PROCEDURE P(X);VALUE X;REAL X;P:=X*X;"
    inc = "REAL PROCEDURE Q(Y);VALUE Y;REAL Y;Q:=Y+1;"
    for name, body, decl, total in [
        ("zero", "A:=P", "REAL PROCEDURE P;P:=3;", 3),
        (
            "local",
            "A:=2;P(A)",
            "PROCEDURE P(X);REAL X;BEGIN REAL Y;Y:=X+1;X:=Y END;",
            3,
        ),
        ("two", "A:=P(2,3)", "REAL PROCEDURE P(X,Y);VALUE X,Y;REAL X,Y;P:=X+Y;", 5),
        ("value", "A:=2;P(A)", "PROCEDURE P(X);VALUE X;REAL X;X:=X+1;", 2),
        ("name", "A:=2;P(A)", "PROCEDURE P(X);REAL X;X:=X+1;", 3),
        ("inner", "A:=P(2)", inc + "REAL PROCEDURE P(X);VALUE X;REAL X;P:=Q(X)*2;", 6),
    ]:
        yield "calls", "a", name, algol(body, "REAL A;" + decl), total
    for name, total in [
        ("bridge-sub-name", 3),
        ("bridge-sub-value", 2),
        ("bridge-af-real", 3),
        ("array-parameter", 1),
    ]:
        yield (
            "calls",
            "a" if name == "bridge-af-real" else "f",
            name,
            TRAINER[name]["source"],
            total,
        )
    yield (
        "calls",
        "f",
        "subroutine",
        fortran("A=2.\nCALL P(A)") + "$\nSUBROUTINE P(X)\nX=X+1.\nRETURN\nEND$",
        3,
    )
    for name, expr, total in [
        ("add", "2+3", 5),
        ("priority", "2+3*4", 14),
        ("group", "(2+3)*4", 20),
        ("subtract", "9-4-2", 3),
        ("divide", "12/3/2", 2),
        ("negative", "-3", -3),
        ("power", "2**3", 8),
        ("integer", "ENTIER(3.2)", 3),
        ("cancel", "1.00001-1", 0.00001),
        ("zero-divisor", "1/0", "0115"),
        ("equal", "IF 2=2 THEN 1 ELSE 0", 1),
        ("round-wide", "2/3", 0.666666666667),
        ("cancel-wide", "1.00001-1", 0.00001),
        ("compare", "IF 2<3 THEN 1 ELSE 0", 1),
        ("round", "2/3", 0.666667),
    ]:
        yield "expressions", "a", name, algol("A:=" + expr), total
    yield (
        "expressions",
        "a",
        "variables",
        algol("B:=2;C:=3;D:=4;A:=B+C*D", "REAL A,B,C,D;"),
        14,
    )
    yield "expressions", "f", "priority", fortran("A=2.+3.*4."), 14
    yield "expressions", "f", "divide", fortran("A=12./3./2."), 2
    for name, body, decl, total in [
        ("square", "A:=P(3)+2", fun, 11),
        ("argument", "A:=P(2+3)", fun, 25),
        ("subscript", "X[2]:=2+5;A:=X[1+1]", "ARRAY X[1:3];", 7),
        ("signed", "B:=2;A:=-B", "REAL B;", -2),
        ("nested", "A:=P(Q(3))", inc + fun, 16),
        ("order", "A:=P(3)+Q(2)", inc + fun, 12),
        ("loop", "A:=0;FOR I:=1,2,3 DO A:=A+P(I)", "INTEGER I;" + fun, 14),
        ("skip", "A:=1;IF A>2 THEN A:=P(3)", fun, 1),
        ("take", "A:=3;IF A>2 THEN A:=P(3)", fun, 9),
        ("indexed", "X[2]:=4;B:=3;A:=1+X[2]*B", "REAL B;ARRAY X[1:3];", 13),
        ("precision", "A:=1/3*3", "", 0.999999),
        ("precision-wide", "A:=1/3*3", "", 0.999999999999),
    ]:
        yield "computation", "a", name, algol(body, "REAL A;" + decl), total
    yield (
        "computation",
        "f",
        "modify",
        TRAINER["array-parameter"]["source"]
        .replace("P=T(1)", "T(1)=T(1)+2.\nP=T(1)")
        .replace("A=P(X)", "A=P(X)\nA=X(1)"),
        3,
    )
    yield (
        "computation",
        "f",
        "bridge",
        TRAINER["bridge-fa-ref"]["source"].replace("A=P(2.)", "A=P(2.)*4."),
        12,
    )


def capture(groups):
    runs = {}
    trials = []
    for group, lang, name, src, total in cases():
        if group not in groups:
            continue
        item, block = lab.record(lang, group + "-" + name, src)
        key = item["id"]
        (lab.OUT / (key + ".block")).write_bytes(block)
        play, after = lab.run(
            "play-" + key,
            "<TAPE>" + ("<D-RUN>" if name.endswith("-wide") else "") + "<DISPLAY>",
            block,
            True,
            compute=True,
        )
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
        runs[key] = {"source": src, "record": item, "playback": play}
        print(key, lines[-1], flush=True)
    return runs, trials


def inspect(key, info, *, memory_events=None):
    from .trainer_invocations import samples
    from .trainer_program_inspect import inspect_block

    play = info["playback"]
    lines = play["output"].strip().splitlines()
    output = lines[-2] if lines[-1] == "!0017 STOP" else lines[-1]
    block = (lab.OUT / (key + ".block")).read_bytes()
    events = lab.display_events(play["id"])
    run = lab.execution_record(block, output, events)
    run["samples"] = list(samples(lab.OUT / (play["id"] + ".cpu")))
    run["numericReads"] = [
        e
        for e in events
        if e["op"] == "R"
        and e["ram"] >= lab.BASE
        and e["pc"] in ("3e9a", "3ead")
        and e["stack"][0] == "32d5"
    ]
    if memory_events is not None:
        run["memoryEvents"] = memory_events
    return inspect_block(block, {key: run})


def rejected():
    for name, src, code in [
        (
            "recursion",
            algol(
                "A:=F(4)",
                "REAL A;REAL PROCEDURE F(N);VALUE N;INTEGER N;F:=IF N=0 THEN 1 ELSE N*F(N-1);",
            ),
            "2251",
        ),
        ("arity", algol("P(1,2)", "REAL PROCEDURE P(X);REAL X;P:=X;"), "3725"),
        ("missing", fortran("CALL F(A)"), "0074"),
    ]:
        item, after = lab.run("calls-" + name, lab.program(src) + "<RECORD>")
        lab.require("!" + code + " ERROR" in item["output"], name, item["output"])
        lab.save(
            item["id"] + ".json",
            {"source": src, "translation": item, "diagnostic": code},
        )
        yield item, b"", after


def check_calls(key, r):
    calls = r["calls"]
    expected = 2 if key.endswith("-inner") else 1
    lab.require(len(calls) == expected, key, "frame count")
    for c in calls:
        lab.require("exit" in c and c["completeBindings"], key, "incomplete invocation")
        if c["kind"] == "function":
            lab.require("value" in c, key, "result reload")
        for b in c["bindings"]:
            lab.require(b.get("effective") is not None, key, "unresolved storage")
    if len(calls) == 2:
        lab.require(
            calls[1]["parent"] == 1 and calls[1]["exit"] < calls[0]["exit"],
            key,
            "nesting",
        )
    if key.endswith(("-name", "-value")):
        binding = calls[0]["bindings"][0]
        before, after = r["updates"]
        shared = key.endswith("-name")
        lab.require(
            binding["effective"] == after["address"]
            and (before["address"] == after["address"]) == shared
            and after["value"] == "3",
            key,
            "caller alias",
        )
    if key.endswith("array-parameter"):
        write, read = r["arrayEvents"]
        lab.require(
            read["frame"] == 1 and read["address"] == write["address"],
            key,
            "shared array",
        )


def check_expression(key, r):
    expected = {
        "add": ["5"],
        "priority": ["12", "14"],
        "group": ["5", "20"],
        "subtract": ["5", "3"],
        "divide": ["4", "2"],
        "negative": ["-3"],
        "power": ["8"],
        "integer": ["3"],
        "cancel": ["0.00001"],
        "cancel-wide": ["0.00001"],
        "equal": [True],
        "compare": [True],
        "round": ["0.666667"],
        "round-wide": ["0.666666666667"],
        "zero-divisor": [None],
        "variables": ["12", "14"],
    }
    name = key.split("-", 2)[2]
    ops = r["operations"]
    lab.require(
        [o.get("value") for o in ops] == expected[name], key, "intermediate values"
    )
    if name.startswith("round"):
        guard = ops[0]["rounding"][-1]
        lab.require(
            guard["guard"] == "6" and guard["increment"], key, "guard and carry"
        )
    if name == "zero-divisor":
        lab.require(ops[0].get("error") == "0115", key, "division error")
    if name == "variables":
        lab.require(
            [e["name"] for e in r["loads"]] == ["B", "C", "D"], key, "read order"
        )
        lab.require(
            [e["operands"] for e in ops] == [["3", "4"], ["2", "12"]],
            key,
            "workspace groups",
        )
    if name.endswith("-wide"):
        lab.require(ops[0]["entry"]["digits"] == 12, key, "D-RUN")


def check_combined(key, r):
    name = key.split("-", 2)[2]
    calls = r["calls"]
    expected = {
        "nested": ["4", "16"],
        "order": ["9", "3"],
        "loop": ["1", "4", "9"],
        "take": ["9"],
        "square": ["9"],
        "bridge": ["3"],
        "modify": ["3"],
        "argument": ["25"],
    }
    lab.require(
        [c.get("value") for c in calls] == expected.get(name, []),
        key,
        "returned values",
    )
    lab.require(
        all(c["completeBindings"] and "consumer" in c for c in calls),
        key,
        "return consumption",
    )
    if name == "nested":
        lab.require(
            calls[0]["consumer"]["frame"] == calls[1]["id"]
            and calls[1]["bindings"][0]["value"] == "4",
            key,
            "nested argument",
        )
    if name == "loop":
        lab.require(
            [c["bindings"][0]["value"] for c in calls] == ["1", "2", "3"],
            key,
            "loop arguments",
        )
        lab.require(
            [u["value"] for u in r["updates"] if u["name"] == "A"]
            == ["0", "1", "5", "14"],
            key,
            "partial sums",
        )
    if name == "modify":
        events = r["arrayEvents"]
        lab.require(
            [e.get("frame") for e in events] == [None, 1, 1, 1, None]
            and len({e["address"] for e in events}) == 1
            and [e["value"] for e in events] == ["1", "1", "3", "3", "3"],
            key,
            "array sharing",
        )
    if name in ("skip", "take"):
        lab.require(
            len(r["callSites"]) == 1
            and r["decisions"][0]["outcome"] == ("true" if name == "take" else "false"),
            key,
            "conditional call",
        )
    if name.startswith("precision"):
        digits = 12 if name.endswith("-wide") else 6
        lab.require(
            [o["value"] for o in r["operations"]]
            == ["0." + "3" * digits, "0." + "9" * digits],
            key,
            "precision divergence",
        )
    if name == "subscript":
        lab.require(
            [o["consumer"]["kind"] for o in r["operations"]] == ["store", "index"],
            key,
            "array consumers",
        )
    if name == "argument":
        lab.require(
            r["operations"][0]["consumer"]["kind"] == "argument",
            key,
            "argument consumer",
        )
    if name == "indexed":
        lab.require(
            r["operations"][0]["operands"] == ["4", "3"], key, "indexed product"
        )


def layout(group):
    """Check static decoding without playback or the relocated keyboard copy."""
    from .trainer_program_inspect import inspect_block

    for category, lang, name, source, _ in cases():
        if category != group:
            continue
        item, block = lab.record(lang, group + "-" + name, source)
        key = item["id"]
        (lab.OUT / (key + ".block")).write_bytes(block)
        report = inspect_block(block)
        blank = bytearray(block)
        for i, addr in enumerate(lab.tape.ADDRESSES):
            if addr >= 0x4A8:
                blank[i] = 0
        blank[-1] = lab.checksum(blank)
        stripped = inspect_block(blank)
        for field in ("units", "procedures", "callSites", "expressions"):
            lab.require(stripped[field] == report[field], key, field)
        if group == "calls":
            lab.require(
                report["procedures"] and report["callSites"], key, "static call"
            )
        else:
            lab.require(
                any("op" in e["tree"] for e in report["expressions"]),
                key,
                "static expression",
            )
        lab.save(key + "-layout.json", report)


def generate(group, verify, jobs):
    groups = (
        ["calls", "expressions", "computation"] if group == "computation" else [group]
    )
    inputs, trials = capture(groups)
    if "calls" in groups:
        trials.extend(rejected())
    runs = {}
    for key, info in inputs.items():
        report = inspect(key, info)
        if "-calls-" in key:
            check_calls(key, report)
        if "-expressions-" in key:
            check_expression(key, report)
        if "-computation-" in key:
            check_combined(key, report)
        for op in report["operations"]:
            lab.require("consumer" in op or "error" in op, key, op["text"])
        runs[key] = report["execution"]
        lab.save(key + ".json", {**info, **report})
    lab.save(group + "-execution.json", runs)
    if verify:
        lab.verify(trials, jobs, group + "-circuit.json")
    print("Verified", len(runs), "cold recordings in", lab.OUT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=["calls", "expressions", "computation"])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify", action="store_true")
    mode.add_argument("--layout", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.layout:
        layout(args.group)
    else:
        generate(args.group, args.verify, args.jobs)
