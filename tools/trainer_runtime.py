"""Cold keyboard experiments for formal links, local storage and memory limits."""

import argparse
from pathlib import Path

from . import trainer_program as lab
from .reading_cases import TRAINER
from .trainer_cases import algol, fortran
from .trainer_recursion import chain, redirect

ROOT = Path("build/trainer-runtime")
GROUPS = ("bindings", "locals", "memory")


def procedure(body, decl):
    return algol(body, "REAL A;" + decl)


def local(n):
    return procedure(
        "A:=2;P", f"PROCEDURE P;BEGIN REAL ARRAY Y[1:{n}];Y[2]:=7;A:=Y[2] END;"
    )


def examples():
    named = "PROCEDURE P(X);REAL X;X:=X+1;"
    value = "PROCEDURE P(X);VALUE X;REAL X;X:=X+1;"
    for name, src, total in [
        ("name", procedure("A:=2;P(A)", named), 3),
        ("value", procedure("A:=2;P(A)", value), 2),
        ("value-wide", procedure("A:=2;P(A)", value), 2),
        (
            "values",
            procedure("A:=2;P(A,A)", "PROCEDURE P(X,Y);VALUE X,Y;REAL X,Y;A:=X+Y;"),
            4,
        ),
        (
            "alias",
            procedure(
                "A:=2;P(A,A)", "PROCEDURE P(X,Y);REAL X,Y;BEGIN X:=5;Y:=Y+1 END;"
            ),
            6,
        ),
        (
            "forward",
            procedure(
                "A:=2;P(A)",
                "PROCEDURE Q(Y);REAL Y;Y:=Y+1;PROCEDURE P(X);REAL X;BEGIN Q(X);X:=X+3 END;",
            ),
            6,
        ),
        ("rebind", procedure("A:=2;B:=7;P(A);P(B);A:=A+B", "REAL B;" + named), 11),
        (
            "temporary",
            fortran("A=P(2.+3.)") + "$\nFUNCTION P(X)\nP=X+1.\nRETURN\nEND$",
            6,
        ),
        ("rejected", procedure("A:=2;P(A+1)", "PROCEDURE P(X);REAL X;A:=X+2;"), "0073"),
        ("edited-late", chain(3, "G(N-1)+N", 0), 0.120300e-62),
    ]:
        yield "bindings", name, src, total
        if name == "values":
            yield "bindings", "values-wide", src, total
    for name, total in [
        ("bridge-sub-name", 3),
        ("bridge-sub-value", 2),
        ("bridge-af-real", 3),
        ("array-parameter", 1),
    ]:
        yield "bindings", name, TRAINER[name]["source"], total
    for name, src, total in [
        (
            "repeat",
            procedure(
                "A:=2;P(A);P(A)", "PROCEDURE P(X);REAL X;BEGIN REAL Y;Y:=X+1;X:=Y END;"
            ),
            4,
        ),
        (
            "unset",
            procedure(
                "A:=1;P;P", "PROCEDURE P;BEGIN REAL Y;IF A=1 THEN Y:=7;A:=Y END;"
            ),
            "0102",
        ),
        (
            "skip",
            procedure(
                "A:=2;P", "PROCEDURE P;BEGIN REAL Y;IF A=1 THEN Y:=7;A:=A+1 END;"
            ),
            3,
        ),
        (
            "shadow",
            procedure(
                "Y:=2;P;A:=A+Y", "REAL Y;PROCEDURE P;BEGIN REAL Y;Y:=7;A:=Y END;"
            ),
            9,
        ),
        (
            "both",
            procedure(
                "A:=2;P",
                "PROCEDURE Q;BEGIN REAL Y;Y:=5;A:=Y END;PROCEDURE P;BEGIN REAL Y;Y:=7;Q;A:=A+Y END;",
            ),
            12,
        ),
        (
            "enclosing",
            procedure(
                "A:=2;P(A)",
                "PROCEDURE P(X);REAL X;BEGIN REAL Y;PROCEDURE Q;Y:=Y+3;Y:=X;Q;X:=Y END;",
            ),
            5,
        ),
        (
            "fortran",
            fortran("A=1.\nCALL P(A)\nCALL P(A)")
            + "$\nSUBROUTINE P(X)\nIF(X-1.)2,2,3\n2Y=7.\n3X=Y+X\nRETURN\nEND$",
            15,
        ),
    ]:
        yield "locals", name, src, total
    for name, body, total in [
        ("none", "A:=7", 7),
        ("one", "REAL Y;Y:=7;A:=Y", 7),
        ("integer", "INTEGER Y;Y:=7;A:=Y", 7),
        ("two", "REAL Y,Z;Y:=7;Z:=3;A:=Y+Z", 10),
        ("matrix", "REAL ARRAY Y[1:2,1:3];Y[1,2]:=7;A:=Y[1,2]", 7),
    ]:
        for suffix in ["", "-wide"] if name in ("one", "two") else [""]:
            yield (
                "memory",
                name + suffix,
                procedure("A:=2;P", "PROCEDURE P;BEGIN " + body + " END;"),
                total,
            )
    for name, expr in [
        ("priority", "2+3*4"),
        ("group", "2*(3+4)"),
        ("double", "2*((3+4))"),
    ]:
        for suffix in ("", "-wide"):
            yield "memory", name + suffix, algol("A:=" + expr), 14
    for suffix, limit in [("", 942), ("-wide", 537)]:
        for n in [3, 23, 421 if suffix else 71, limit, limit + 1] + (
            [] if suffix else [945, 946]
        ):
            yield "memory", f"array-{n}" + suffix, local(n), 7 if n <= limit else "0013"
    for n in [177, 178]:
        yield (
            "memory",
            f"edited-{n}",
            chain(n, "G(N-1)+1", 0),
            177 if n == 177 else "0013",
        )


def capture(group):
    trials = []
    runs = {}
    for section, name, source, total in examples():
        if section != group:
            continue
        key = "rt-" + name
        if total == "0073":
            item, after = lab.run(key, lab.program(source))
            lab.require(
                item["output"].split("!", 1)[1].startswith("0073 ERROR  X"),
                key,
                item["output"][:200],
            )
            trials.append((item, b"", after))
            lab.save(
                key + ".json",
                {"source": source, "translation": item, "diagnostic": total},
            )
            continue
        item, block = lab.record("rt", name, source)
        trials.append((item, b"", block))
        info = {"source": source, "record": item, "expected": total}
        if name.startswith("edited-"):
            (ROOT / (key + "-original.block")).write_bytes(block)
            block, diff = redirect(block)
            info.update(experimental=True, changes=diff)
        (ROOT / (key + ".block")).write_bytes(block)
        keys = "<TAPE>" + ("<D-RUN>" if name.endswith("-wide") else "") + "<DISPLAY>"
        play, after = lab.run(
            "play-" + key, keys, block, True, compute=True, runtime=True
        )
        lab.require(block == after, key, "medium changed")
        lines = play["output"].strip().splitlines()
        if total == "0013":
            ok = lines[-3:] == ["!0013 TOO BIG", "", "!0003 RUN"]
        elif total == "0102":
            ok = lines[-1] == "!0102 ERROR"
        else:
            ok = lines[-1] == "!0017 STOP" and float(lines[-2].split("=")[-1]) == total
        lab.require(ok, key, lines)
        trials.append((play, block, after))
        runs[key] = dict(info, playback=play)
        print(key, lines[-1], flush=True)
    lab.save(group + "-inputs.json", runs)
    return trials


def check_links(key, report, width):
    calls = report["calls"]
    if report["procedures"]:
        lab.require(calls, key, "procedure declared but no observed entry")
    for c in calls:
        lab.require(c["completeBindings"], key, "missing formal")
        if "exit" not in c:
            lab.require(
                key == "rt-unset" or report["memory"].get("failure"),
                key,
                "missing return",
            )
            continue
        m = c["memory"]
        copied = 0
        for b in c["bindings"]:
            lab.require(
                b.get("accesses") and b["previousLink"] is not None, key, b["name"]
            )
            if b["storage"] == "private":
                lab.require(
                    b.get("copiedValue") is not None, key, "missing argument copy"
                )
                copied += width + (4 if b.get("temporary") else 0)
            if key != "rt-edited-late":
                lab.require(
                    b["linkOnReturn"] == b["address"] and len(b["linkHistory"]) == 2,
                    key,
                    "unexpected rebinding",
                )
        lab.require(
            m["before"]["stack"] == m["last"]["stack"]
            and m["before"]["workspace"] == m["last"]["workspace"]
            and m["start"]["workspace"] - m["restored"]["workspace"] == copied
            and m["restored"]["workspace"] - m["last"]["workspace"] == 3
            and m["last"]["stack"] - m["start"]["stack"] == 4,
            key,
            "return pointers",
        )
    if not calls:
        return
    params = calls[0]["bindings"]
    if key == "rt-forward":
        _outer, inner = calls
        x, y = params[0], inner["bindings"][0]
        lab.require(
            y["linkPath"] == [y["tag"], *x["linkPath"]]
            and y["effective"] == x["effective"]
            and any(
                e["step"] > inner["exit"] and e["op"] == "W" for e in x["accesses"]
            ),
            key,
            "forwarding",
        )
    if key == "rt-rebind":
        second = calls[1]["bindings"][0]
        lab.require(
            second["previousLink"] == params[0]["address"] != second["address"],
            key,
            "stale actual",
        )
    if key in ("rt-alias", "rt-values", "rt-values-wide"):
        x, y = params
        lab.require(
            (x["effective"] == y["effective"]) == (key == "rt-alias"), key, "aliasing"
        )
    if key in (
        "rt-value",
        "rt-value-wide",
        "rt-bridge-sub-value",
        "rt-values",
        "rt-values-wide",
    ):
        lab.require(all(b["copiedValue"] == "2" for b in params), key, "VALUE")
    if key in ("rt-name", "rt-bridge-sub-name"):
        lab.require(
            params[0]["effective"] == report["variables"][0]["finalLink"],
            key,
            "shared cell",
        )
    if key in ("rt-temporary", "rt-bridge-af-real"):
        lab.require(
            params[0]["temporary"]
            and params[0]["copiedValue"] == ("5" if key == "rt-temporary" else "2"),
            key,
            "temporary",
        )
    if key == "rt-array-parameter":
        a = report["arrays"][0]
        lab.require(
            params[0]["table"] != a["boundsAddress"]
            and params[0]["effective"] == a["base"],
            key,
            "array link",
        )
    if key == "rt-edited-late":
        from .trainer_recursion import check_late

        check_late(key, report)


def check_locals(key, report, width):
    calls = report["calls"]
    slots = [s for c in calls for s in c["localCells"]]
    if key.removesuffix("-wide") in ("rt-one", "rt-integer", "rt-two"):
        lab.require(
            len(slots) == (2 if key.startswith("rt-two") else 1)
            and all(
                s["address"] == calls[0]["memory"]["start"]["workspace"] + 2 + i * width
                for i, s in enumerate(slots)
            ),
            key,
            "local allocation",
        )
    for s in slots:
        lab.require("address" in s, key, s["name"])
        if key != "rt-fortran" and "boundsAddress" not in s:
            lab.require(
                s["initialization"]["byte"] == 255 and s["size"] == width, key, s["tag"]
            )
        if "aboveWorkspaceOnReturn" in s:
            lab.require(
                s["aboveWorkspaceOnReturn"] == (key != "rt-fortran"), key, "release"
            )
    if (
        key == "rt-matrix"
        or key.startswith("rt-array-")
        and key != "rt-array-parameter"
    ):
        (a,) = report["arrays"]
        (cell,) = slots
        lab.require(
            cell["size"] == width * a["elements"]
            and cell["address"] - cell["boundsAddress"] == 2 * width * len(a["bounds"]),
            key,
            "array dimensions",
        )
    if key in ("rt-repeat", "rt-unset", "rt-fortran"):
        x, y = slots
        lab.require(x["address"] == y["address"] and "firstStore" in x, key, "reuse")
        if key == "rt-fortran":
            lab.require(
                "allocation" not in y
                and "firstStore" not in y
                and "initialization" not in y
                and x["firstStore"]["byte"] == y["firstRead"]["byte"] == 0x70,
                key,
                "FORTRAN retention",
            )
        elif key == "rt-unset":
            lab.require(
                "exit" not in calls[-1]
                and "firstStore" not in y
                and y["firstRead"]["byte"] == 255,
                key,
                "unset",
            )
        else:
            lab.require(
                x["firstStore"]["byte"] == 0x30 and y["firstStore"]["byte"] == 0x40,
                key,
                "second initialization",
            )
    if key == "rt-skip":
        lab.require(
            "firstStore" not in slots[0] and "firstRead" not in slots[0],
            key,
            "skipped local",
        )
    if key == "rt-both":
        x, y = slots
        lab.require(
            x["name"] == y["name"]
            and x["tag"] != y["tag"]
            and x["address"] + width <= y["address"]
            and x["firstRead"]["step"] > calls[1]["exit"],
            key,
            "overlap",
        )
    if key == "rt-shadow":
        outer, inner = [v for v in report["variables"] if v["name"] == "Y"]
        lab.require(
            slots[0]["tag"] == inner["tag"]
            and outer["finalLink"] != inner["finalLink"],
            key,
            "shadow",
        )
    if key == "rt-enclosing":
        child = calls[1]
        lab.require(
            any(
                child["step"] < e["step"] < child["exit"] and e["op"] == "W"
                for e in slots[0]["accesses"]
            ),
            key,
            "enclosing",
        )


def collision(name, rows, expected):
    branches = {"20c1": "20c8", "2168": "2173", "225a": "225d"}
    tests = [r for r in rows if r["pc"] in branches]
    lab.require(
        tests
        and all(
            (r["workspace"] >= r["stack"])
            == r["w2"]
            == (branches[r["pc"]] == r["next"])
            for r in tests
        ),
        name,
        "limit comparison",
    )
    failed = [r for r in tests if r["w2"]]
    if expected != "0013":
        lab.require(not failed, name, failed)
        return None
    (fail,) = failed
    pc = fail["pc"]
    step = fail["step"]
    lab.require(
        any(r["pc"] == "20ed" and r["step"] == step + 2 for r in rows),
        name,
        "missing error",
    )
    # Match the return address as well as the operation. Two consecutive
    # appends at different call sites can be fewer than 100 steps apart.
    previous = max(r["step"] for r in tests if r["step"] < step)
    recent = []
    for e in lab.observations(name, range(4096)):
        if e["step"] >= step:
            break
        if (
            e["step"] > previous
            and fail["caller"] in e["stack"][1:]
            and e["op"] == "W"
            and (e["ram"] >= lab.BASE or e["ram"] in (0x66, 0x67, 0x6C, 0x6D))
        ):
            recent.append(e)
    at = fail["stack"]
    if pc == "20c1":
        writes = recent
        ok = (
            len(writes) == 1
            and writes[0]["ram"] == 0x67
            and writes[0]["byte"] == at % 256
        )
    elif pc == "2168":
        writes = recent
        ok = [w["ram"] for w in writes] == [0x67, at + 1, 0x67] and writes[1]["stack"][
            0
        ] == "2164"
    else:
        writes = [w for w in recent if w["stack"][0] in ("224c", "2256", "218f")]
        stores = [w for w in writes if w["ram"] >= lab.BASE]
        ok = [w["ram"] for w in stores] == (
            [at - 1] if name == "play-rt-edited-178" else [at - 2, at - 1]
        ) and writes[-1]["ram"] == 0x6D
        if name == "play-rt-edited-178":
            ok = ok and stores[-1]["byte"] == 0 and fail["caller"] == "3afd"
    known = {
        "rt-array-943": ("225a", 0xFE6),
        "rt-array-945": ("2168", 0xFE9),
        "rt-array-946": ("20c1", 0xFED),
        "rt-array-538-wide": ("20c1", 0xFE6),
        "rt-edited-178": ("225a", 0x9AE),
    }
    lab.require(
        ok
        and at == fail["workspace"]
        and known[name.removeprefix("play-")] == (pc, at),
        name,
        fail,
    )
    return dict(fail, writes=writes)


def model(key, report, width, expected):
    summary = report["memory"]
    # Costs are relative to the first cursor sample of each cold playback.
    name = key.removeprefix("rt-").removesuffix("-wide")
    start = summary["start"]
    if name.startswith("array-") and name != "array-parameter":
        elements = report["arrays"][0]["elements"]
        cost = 40 + (elements + 3) * width
    elif name in ("priority", "group", "double"):
        cost = 15 + 3 * width + ("priority", "group", "double").index(name)
    else:
        cost = {
            "one": 30 + 2 * width,
            "integer": 30 + 2 * width,
            "two": 32 + 4 * width,
            "value": 26 + 3 * width,
            "name": 26 + 2 * width,
        }.get(name)
    if cost is not None:
        predicted = start["stack"] - start["workspace"] - cost
        lab.require(
            (
                predicted <= 0
                if expected == "0013"
                else predicted == summary["minimumGap"] > 0
            ),
            key,
            predicted,
        )
        summary.update(predictedDemand=cost, predictedGap=predicted)


def analyze(group):
    import json

    from .trainer_computation import inspect
    from .trainer_lifetimes import checkpoints, memory
    from .trainer_recursion import growth

    runs = {}
    for key, info in json.loads((ROOT / (group + "-inputs.json")).read_text()).items():
        name = info["playback"]["id"]
        rows = list(checkpoints(ROOT / (name + ".memory")))
        width = 7 if key.endswith("-wide") else 4
        expected = info["expected"]
        failure = collision(name, rows, expected)
        if key in ("rt-edited-177", "rt-edited-178"):
            block = (ROOT / (key + ".block")).read_bytes()
            report = {
                "memory": memory(rows),
                "growth": growth(name, block, failure is not None),
            }
        else:
            report = inspect(key, info, memory_events=rows)
            runs[key] = report["execution"]
        summary = report["memory"]
        if failure:
            summary["failure"] = failure
        model(key, report, width, expected)
        if "execution" in report:
            runs[key]["memoryEvidence"] = {
                k: summary[k]
                for k in ("predictedDemand", "predictedGap", "failure")
                if k in summary
            }
            check_links(key, report, width)
            check_locals(key, report, width)
        lab.save(key + ".json", {**info, **report})
    lab.save(group + "-execution.json", runs)
    print("Checked", group, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=GROUPS, nargs="?")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    lab.OUT = ROOT
    trials = []
    for group in [args.group] if args.group else GROUPS:
        trials.extend(capture(group))
        analyze(group)
    if args.verify:
        lab.verify(trials, args.jobs, "runtime-circuit.json")
