"""Separate keyboard translation, ordinary cold runs and edited-media experiments."""

import argparse
import itertools
import math
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from . import trainer_program as lab
from .reading_cases import TRAINER
from .trainer_cases import algol, fortran
from .trainer_computation import inspect
from .trainer_invocations import link
from .trainer_program_inspect import inspect_block

ROOT = Path("build/trainer-recursion")
FACT = "N*G(N-1)"
HEADING = "REAL PROCEDURE F(N);VALUE N;INTEGER N;"


def chain(n, expression=FACT, base=1):
    return algol(
        f"A:=F({n})",
        "REAL A;REAL PROCEDURE G(M);VALUE M;INTEGER M;"
        f"G:={base};{HEADING}F:=IF N=0 THEN {base} ELSE {expression};",
    )


def factorial(n=4):
    return algol(f"A:=F({n})", f"REAL A;{HEADING}F:=IF N=0 THEN 1 ELSE N*F(N-1);")


def decision(path, rejected):
    """Slice the last lookup feeding the $1AA9 comparison, including prior writes."""
    writes = {}
    events = []
    step = 0
    with path.open() as trace:
        for line in trace:
            if line.startswith("K "):
                continue
            step += 1
            pc = int(line.split(" ", 1)[0])
            if pc not in (
                0x2133,
                0x223F,
                0x306D,
                0x306F,
                0x2C44,
                0x2C46,
                0x2BDC,
                0x2BF3,
                0x2BF5,
                0x1AC5,
                0x2EE0,
                0x2EEA,
                0x2EEE,
                0x2EF0,
                0x2EF3,
                0x2EF5,
            ):
                continue
            row = list(map(int, line.split()))
            event = {
                "step": step,
                "pc": f"{pc:04x}",
                "next": f"{row[1]:04x}",
                "acc": row[3] & 255,
                "result": row[4] & 255,
            }
            if pc == 0x223F:
                writes.setdefault(row[-4], []).append(
                    dict(event, old=row[-2], byte=row[-1])
                )
                continue
            if pc == 0x2133:
                event.update(address=row[-4], byte=row[-1])
            if pc == 0x1AC5:
                event.update(slot=row[7], byte=row[8])
            if pc in (0x2BF5, 0x2EE0, 0x2EEA, 0x2EF0):
                event.update(address=row[-4], byte=row[-1])
            events.append(event)

    def prior(pc, before):
        return next(e for e in reversed(events) if e["step"] < before and e["pc"] == pc)

    arg = next(e for e in events if e.get("slot") == 0x1AA9)
    branch = next(e for e in events if e["step"] > arg["step"] and e["pc"] == "2eee")
    compare = prior("2eea", branch["step"])
    load = prior("2ee0", compare["step"])
    save = prior("2bf5", load["step"])
    mask = prior("2bf3", save["step"])
    tag = prior("2bdc", mask["step"])
    read = prior("2133", tag["step"])
    history = [w for w in writes[read["address"]] if w["step"] < read["step"]]
    flag = 16 if rejected else 0
    lab.require(
        history[-1]["byte"] == read["byte"] == tag["acc"] == mask["acc"]
        and mask["result"] == save["byte"] == compare["byte"] == flag
        and save["address"] == compare["address"] == 0x3E
        and arg["byte"] == load["byte"] == 6
        and load["address"] == 0x47
        and branch["next"] == ("2ef0" if rejected else "2e7c"),
        read,
        [save, compare, branch],
    )
    path_events = [read, tag, mask, save, arg, load, compare, branch]
    if rejected:
        initial = next(w for w in history if w["byte"] & 16)
        mark = prior("306f" if read["byte"] == 0xF1 else "2c46", initial["step"])
        lab.require(mark["acc"] == initial["byte"] and mark["acc"] & 16, mark, history)
        marking = prior("306d" if mark["pc"] == "306f" else "2c44", mark["step"])
        lab.require(
            marking["result"] == mark["acc"] and marking["next"] == mark["pc"],
            mark,
            marking,
        )
        path_events[:0] = [marking, mark]
        error = [e for e in events if e["step"] > branch["step"]][:3]
        lab.require(
            [e["pc"] for e in error] == ["2ef0", "2ef3", "2ef5"]
            and error[0]["address"] == 0x35
            and error[0]["byte"] == 0
            and error[-1]["next"] == "213c",
            "report",
            error,
        )
        path_events.extend(error)
    return {
        "tagWrites": history,
        "events": path_events,
        "position": f"{arg['slot'] - 0x1600:04o}",
    }


def translation(trials):
    pair = "BEGIN\nPROCEDURE Q;BEGIN END;PROCEDURE P;"
    for name, keys, reject in [
        ("minimal", "BEGIN\nPROCEDURE P;P;", True),
        ("active", pair + "P;", True),
        ("completed", pair + "Q;", False),
        ("factorial", factorial().split("F(N-1)")[0] + "F(", True),
    ]:
        key = "rec-" + name
        with TemporaryDirectory() as folder:
            trace = Path(folder) / "steps"
            item, after = lab.run(key, keys, journey=trace)
            evidence = decision(trace, reject)
        lab.require(
            evidence["position"] == "2251"
            and (
                "!2251 ERROR" in item["output"]
                if reject
                else "ERROR" not in item["output"]
            ),
            key,
            item["output"],
        )
        lab.save(key + ".json", dict(source=keys, translation=item, **evidence))
        trials.append((item, b"", after))


def search(trials):
    decl = "REAL A;REAL PROCEDURE F(N);"
    for name, src, code in [
        ("value", factorial(), "2251"),
        ("name", algol("A:=F(4)", decl + "INTEGER N;F:=F(N);"), "2251"),
        ("nullary", algol("A:=F", "REAL A;REAL PROCEDURE F;F:=F;"), "2251"),
        (
            "enclosing",
            algol("A:=0;P", "REAL A;PROCEDURE P;BEGIN PROCEDURE Q;P;Q END;"),
            "2251",
        ),
        ("forward", "BEGIN\nPROCEDURE P;Q;PROCEDURE Q;P;P\nEND", "0050"),
        ("formal", algol("A:=0;P(P)", "REAL A;PROCEDURE P(T);PROCEDURE T;T;"), "2301"),
        (
            "formal-forward",
            algol(
                "A:=3;P(P)",
                "REAL A;PROCEDURE P(T);PROCEDURE T;BEGIN A:=A-1;IF A>0 THEN T(T) END;",
            ),
            "2301",
        ),
        (
            "separate",
            TRAINER["bridge-af-real"]["source"].split("$")[0]
            + "$\nREAL PROCEDURE P(X);VALUE X;REAL X;P:=P(X);$",
            "2251",
        ),
        ("nested", algol("A:=F(F(2))", "REAL A;" + HEADING + "F:=N+1;"), "2301"),
        (
            "function",
            fortran("A=F(1.)") + "$\nFUNCTION F(X)\nF=F(X)\nRETURN\nEND$",
            "2251",
        ),
        (
            "subroutine",
            fortran("CALL P(A)") + "$\nSUBROUTINE P(X)\nCALL P(X)\nRETURN\nEND$",
            "2251",
        ),
        (
            "mutual",
            fortran("CALL P(A)")
            + "$\nSUBROUTINE P(X)\nCALL Q(X)\nRETURN\nEND$\nSUBROUTINE Q(X)\nCALL P(X)\nRETURN\nEND$",
            "0074",
        ),
        (
            "external",
            fortran("A=F(1.)") + "$\nFUNCTION F(X)\nEXTERNAL F\nF=F(X)\nRETURN\nEND$",
            "0052",
        ),
        (
            "mixed-af",
            TRAINER["bridge-af-real"]["source"].replace("P=X+1.", "P=P(X)"),
            "2251",
        ),
        (
            "mixed-fa",
            TRAINER["bridge-fa-value"]["source"].replace("P:=X+1", "P:=P(X)"),
            "2251",
        ),
    ]:
        key = "rec-search-" + name
        item, after = lab.run(key, lab.program(src))
        first = re.search(r"!(\d{4}) ERROR[^\r\n]*", item["output"])
        lab.require(first and first[1] == code, key, item["output"][:220])
        lab.save(
            key + ".json",
            {"source": src, "translation": item, "firstDiagnostic": first[0]},
        )
        trials.append((item, b"", after))


def record(trials, key, src):
    item, block = lab.record("rec", key, src)
    trials.append((item, b"", block))
    (ROOT / (item["id"] + ".block")).write_bytes(block)
    return {"source": src, "record": item}, block


def playback(trials, key, info, block, expected, detail=True):
    (ROOT / (key + ".block")).write_bytes(block)
    play, after = lab.run("play-" + key, "<TAPE><DISPLAY>", block, True, compute=detail)
    trials.append((play, block, after))
    lines = play["output"].strip().splitlines()
    lab.require(after == block, key, "medium changed")
    if expected is None:
        lab.require(lines[-3:] == ["!0013 TOO BIG", "", "!0003 RUN"], key, lines)
    else:
        lab.require(
            lines[-1] == "!0017 STOP" and float(lines[-2].split("=")[-1]) == expected,
            key,
            lines,
        )
    info = dict(info, playback=play)
    if detail:
        info.update(inspect(key, info))
    else:
        info["growth"] = growth(play["id"], block, expected is None)
    lab.save(key + ".json", info)
    return info


def runtime(trials):
    for name, src, total in [
        ("chain", chain(4), 4),
        (
            "shadow",
            algol("A:=0;P", "REAL A;PROCEDURE P;BEGIN PROCEDURE P;A:=2;P END;"),
            2,
        ),
        (
            "sequential",
            algol(
                "A:=F(2);A:=F(A)", "REAL A;REAL PROCEDURE F(N);VALUE N;REAL N;F:=N+1;"
            ),
            4,
        ),
    ]:
        info, b = record(trials, name, src)
        report = playback(trials, "rec-" + name, info, b, total)
        a, c = report["calls"]
        sequential = name == "sequential"
        lab.require(
            (a["tag"] == c["tag"]) == sequential
            and (
                a["exit"] < c["step"]
                if sequential
                else c["parent"] == a["id"] and c["exit"] < a["exit"]
            )
            and all("reentryOf" not in v for v in (a, c)),
            name,
            "incorrect frame relationship",
        )


def redirect(block):
    """Retarget the sole G call inside F. Never edit the original recording."""
    layout = inspect_block(block)
    g, f = layout["procedures"]
    site, main = layout["callSites"]
    lab.require(
        layout["checksum"]["valid"]
        and g["name"] == "G"
        and f["name"] == "F"
        and g["tag"] == site["tag"]
        and main["tag"] == f["tag"]
        and f["entry"] < site["ram"] < f["end"] <= main["ram"],
        "layout",
        site,
    )
    edited = bytearray(block)
    for i, byte in enumerate(f["tag"].to_bytes(2, "big")):
        edited[lab.tape.ADDRESSES.index(site["ram"] + i)] = byte
    edited[-1] = lab.checksum(edited)
    changes = lab.changes(block, edited)
    lab.require({d["ram"] for d in changes} == {site["ram"] + 1, None}, "diff", changes)
    return bytes(edited), changes


def frames(key, report, n, formula):
    calls = report["calls"]
    lab.require(len(calls) == n + 1, key, len(calls))
    slots = set()
    for i, c in enumerate(calls):
        (b,) = c["bindings"]
        slots.add(b["address"])
        lab.require(
            c["name"] == "F"
            and c["parent"] == c.get("reentryOf") == (i or None)
            and b["storage"] == "private"
            and int(b["selection"]["x"]) == n - i
            and len(slots) == i + 1
            and c["step"] < c["exit"]
            and (not i or c["exit"] < calls[i - 1]["exit"]),
            key,
            c["id"],
        )
        if formula:
            lab.require(float(c["value"]) == formula(n - i), key, c["value"])
    lab.require(
        len({c["resultStores"][-1]["address"] for c in calls}) == 1, key, "result slot"
    )
    lab.require(
        float(report["updates"][-1]["value"]) == float(calls[0]["value"]),
        key,
        "caller store",
    )


def growth(name, block, overflow):
    # Stream the large boundary traces. Compare the installed formal link
    # with each cursor save and the reverse sequence of return reads.
    formal = inspect_block(block)["procedures"][1]["parameters"][0]["tag"]
    links = []
    saves = []
    pops = []
    for event in lab.observations(name, range(lab.BASE, 4096)):
        if event["contact"] != "53":
            continue
        caller = event["stack"][1]
        if (
            caller == "3ca6"
            and event["op"] == "W"
            and event["ram"] in (formal + 2, formal + 3)
        ):
            links.append(event)
        if caller == "3623" and event["op"] == "W":
            saves.append(event)
        if caller == "3a08" and event["op"] == "R":
            pops.append(event)

    def pair(e):
        return e["ram"], e["byte"]

    lab.require(
        len(links) == len(saves) == 356
        and list(map(pair, pops))
        == ([] if overflow else list(map(pair, reversed(saves)))),
        name,
        "stack",
    )
    rows = []
    for i in range(0, len(links), 2):
        hi, lo = links[i : i + 2]
        low, high = saves[i : i + 2]
        addr = hi["byte"] * 256 + lo["byte"]
        lab.require(
            hi["ram"] == formal + 2
            and lo["ram"] == formal + 3
            and high["ram"] + 1 == low["ram"]
            and lo["step"] < low["step"]
            and addr + 4 <= high["ram"]
            and (
                not rows
                or addr == rows[-1]["argument"] + 12
                and high["ram"] == rows[-1]["cursor"] - 9
            ),
            name,
            i,
        )
        rows.append({"step": high["step"], "argument": addr, "cursor": high["ram"]})
    return rows


def experimental(trials):
    for name, expr, base, formula in [
        ("factorial", FACT, 1, math.factorial),
        ("count", "G(N-1)+1", 0, lambda n: n),
        ("sum", "N+G(N-1)", 0, lambda n: n * (n + 1) // 2),
        ("late", "G(N-1)+N", 0, None),
    ]:
        depths = range(5) if formula else [3]
        if name == "count":
            depths = [*depths, 177, 178]
        for n in depths:
            case = f"{name}-{n}"
            info, block = record(trials, "original-" + case, chain(n, expr, base))
            if n == 3:
                control = {"factorial": 3, "count": 1, "sum": 3, "late": 3}[name]
                playback(trials, "rec-original-" + case, info, block, control)
            edited, diff = redirect(block)
            key = "rec-edited-" + case
            info.update(experimental=True, changes=diff)
            expected = (formula(n) if formula else 0.120300e-62) if n < 178 else None
            report = playback(trials, key, info, edited, expected, n <= 4)
            if n <= 4:
                frames(key, report, n, formula)
            if name == "late":
                check_late(key, report)


def check_late(key, report):
    run = report["execution"]
    calls = report["calls"]
    deepest = calls[-1]["bindings"][0]["address"]
    for parent, child in itertools.pairwise(calls):
        b = parent["bindings"][0]
        reads = [
            r
            for r in run["numericReads"]
            if child["exit"] < r["step"] < parent["resultStores"][-1]["step"]
        ]
        lab.require(
            link(run, b["tag"], b["link"], parent["step"]) == b["address"]
            and link(run, b["tag"], b["link"], child["exit"]) == deepest
            and [r["ram"] for r in reads] == list(range(deepest, deepest + 4)),
            key,
            reads,
        )


if __name__ == "__main__":
    groups = {
        "translation": translation,
        "search": search,
        "runtime": runtime,
        "experimental": experimental,
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=groups, nargs="?")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    lab.OUT = ROOT
    trials = []
    for name, run in groups.items():
        if (
            args.group == name
            or not args.group
            and (name != "experimental" or args.verify)
        ):
            run(trials)
            print("Checked", name, flush=True)
    if args.verify:
        lab.verify(trials, args.jobs, "recursion-circuit.json")
