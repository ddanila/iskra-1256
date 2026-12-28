"""Observe W2 use without applying any policy to production CPUs."""

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .circuit import image
from .console import display
from .trainer import prepare
from .trainer_cases import Case, algol, expression, fortran
from .trainer_coverage import fixed

OUT = Path("build/w2")


def save(name, value):
    (OUT / (name + ".json")).write_text(
        json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n"
    )


def run(item, engine, rule=-1):
    env = {k: v for k, v in os.environ.items() if not k.startswith("W2_")}
    if rule >= 0:
        env["W2_RULE"] = str(rule)
    if "expr" in item:
        env["W2_POWER"] = "1"
    trainer = item["image"] == "trainer"
    keys = item["contacts"]
    args = [
        OUT / engine,
        int(trainer),
        int(bool(item.get("rally"))),
        int(bool(item.get("adc"))),
        item.get("ramKiB", 4),
        item.get("budget", 800000),
        0,
        *([1, 0, 0] if item.get("emptyTape") else []),
    ]
    proc = subprocess.run(
        list(map(str, args)),
        input=image(item["image"]) + " ".join(keys).encode(),
        check=False,
        capture_output=True,
        env=env,
        timeout=240,
    )
    lines = proc.stdout.decode().splitlines()
    log = [l for l in lines if l.startswith("L ")]
    if proc.returncode == 3 and rule == 5 and log:
        return {"out": "unknown", "uses": log}
    if (
        proc.returncode
        or any(l.startswith("S ") for l in lines)
        or len([l for l in lines if l.startswith("W ")]) != len(keys) + 1
    ):
        raise ValueError(
            (
                item["id"],
                engine,
                rule,
                proc.stderr[:200],
                [l for l in lines if l.startswith("S ")][:2],
            )
        )
    core = "\n".join(l for l in lines if l[:2] not in ("L ", "V ", "T "))
    result = {
        "uses": log,
        "digest": hashlib.sha256(core.encode()).hexdigest(),
        "steps": int(next(l for l in reversed(lines) if l.startswith("W ")).split()[1]),
    }
    if trainer:
        screen = display(
            bytes(int(l.split()[2], 16) for l in lines if l.startswith("D "))
        )
        text = screen.split("!0003 RUN")[-1].strip()
        result["out"] = text.split("!0017 STOP")[0].strip().removeprefix("A=").strip()
        if "expr" in item:
            if "!0017 STOP" not in text and "ERROR" not in text:
                raise ValueError((item["id"], text[-90:]))
            result["clocks"] = [l for l in lines if l.startswith("T ")]
            result["trace"] = [l for l in lines if l.startswith("V ")]
    return result


def compare(item):
    fast = run(item, "fast")
    edge = run(item, "edge")
    same = fast["digest"] == edge["digest"]
    if (
        not same
        or fast["uses"] != edge["uses"]
        or fast.get("trace") != edge.get("trace")
    ):
        raise ValueError(
            ("CPU disagreement", item["id"], fast["uses"][:1], edge["uses"][:1])
        )
    result = {k: v for k, v in item.items() if k not in ("contacts", "budget")}
    result.update(fast=fast, edge=edge, matched=same, keys=len(item["contacts"]))
    if fast["uses"]:
        # A rule which agrees on all consumed values follows the same path.
        # Replay every distinct alternative and check both native policies.
        trials = [edge if i == 4 else run(item, "fast", i) for i in range(6)]
        if (
            trials[1]["digest"] != fast["digest"]
            or trials[1]["digest"] != edge["digest"]
            or trials[4]["uses"] != trials[1]["uses"]
            or trials[5]["out"] != "unknown"
        ):
            raise ValueError(("unexplained replay", item["id"]))
        result["legacy"] = trials[0]
        result["rules"] = [t.get("out", t.get("digest")) for t in trials]
    return result


def library():
    data = json.loads(Path("build/workloads.json").read_text())
    sessions = json.loads(Path("build/isa-profile/sessions.json").read_text())
    for item in data["programs"]:
        yield {
            **{
                k: item[k]
                for k in ("id", "ramKiB", "contacts", "adc", "rally")
                if k in item
            },
            "image": "p7",
            "budget": 1 + sum(sessions[item["id"]]["counts"].values()),
        }
    for c, keys in fixed():
        yield {
            "image": "trainer",
            "id": c.name,
            "contacts": c.stream() if keys is None else keys,
            "ramKiB": c.ram,
            "budget": 40000000,
        }


def powers():
    for lang in "fa":
        source = (
            "PROGRAM\nA=0**(-1)\nEND"
            if lang == "f"
            else "BEGIN\nREAL A;A:=0**(-1)\nEND"
        )
        yield power(lang, "0**(-1)", source, "assignment")
        for x in range(-10, 11):
            for y in range(-10, 11):
                a = f"({x})" if x < 0 else str(x)
                b = f"({y})" if y < 0 else str(y)
                yield power(lang, a + "**" + b, x=x, y=y)
        for e in [
            "1/0",
            "1/2",
            "1/(2**3)",
            "1/(2*2*2)",
            "1./(2.*2.*2.)",
            "2*2*2",
            "(-2)*(-2)*(-2)",
            "(1-1)**(-1)",
            "0**(1-2)",
            "(-0)**(-1)",
            "(-0.)**(-1)",
            "0**(-1.)",
            "0**(-0.5)",
            "(-2)**0.5",
            "4.**0.5",
            "1./(2.**3)",
            "1E60**2",
            "1E-60**2",
            "2**(-1.)",
        ]:
            yield power(lang, e)
        for x in [-2, -1, 0, 1, 2]:
            for y in [-3, -2, -1, 0, 1, 2]:
                a = f"({x}.)" if x < 0 else f"{x}."
                b = f"({y})" if y < 0 else str(y)
                yield power(lang, a + "**" + b)
                yield power(lang, f"({x})**({y})", mode="double")
            for kind in ["variable", "input"]:
                if lang == "a":
                    body = "ВВОД(I)" if kind == "input" else f"I:={x}"
                    source = algol(body + ";A:=I**(-1)", "INTEGER I;REAL A;")
                else:
                    body = "READ(5)I" if kind == "input" else f"I={x}"
                    source = fortran(body + "\nA=I**(-1)")
                yield power(
                    lang,
                    f"I**(-1), I={x}",
                    source,
                    kind,
                    (str(x) + " ") if kind == "input" else "",
                )


def power(lang, expr, source=None, mode="literal", suffix="", **values):
    keys = ("<D-RUN>" if mode == "double" else "") + "<DISPLAY>" + suffix
    c = Case(
        lang + "-" + mode + "-" + expr,
        lang,
        source or expression(lang, expr),
        keys=keys,
    )
    return dict(
        id=c.name,
        image="trainer",
        lang=lang,
        mode=mode,
        expr=expr,
        source=c.source,
        commands=keys,
        contacts=c.stream(),
        **values,
    )


def sweep(pool, deck, name):
    rows = []
    for i, r in enumerate(pool.map(compare, deck)):
        rows.append(r)
        if i % 100 == 0:
            print(name, i, r["id"], flush=True)
    save(name, rows)
    print(name, len(rows), "matched", sum(r["matched"] for r in rows), flush=True)
    return rows


def semantic(op):
    return op ^ 8 if op in (0x33, 0x37, 0x38, 0x39, 0x3D, 0x3E) else op


def writes(op):
    return op in (0x23, 0x24, 0x28, 0x29, 0x35, 0x36) or 0x40 <= op < 0xC0


def synthetic():
    """Branch through CALL, ST and RET on a separate seven-instruction ROM."""
    rows = []
    for op in (32, 33, 34):
        for a in (0x01, 0x7F, 0x80, 0xFE):
            for prior in (0, 1):
                rom = bytearray(16384)
                rom[:10] = bytes(
                    [35, 255 * prior, 35, a + prior, op, 128, 0, 20, 46, 16]
                )
                rom[20:23] = bytes([37, 20, 59])
                probes = []
                for engine, rule in [
                    ("fast", 0),
                    ("edge", 4),
                    ("fast", 1),
                    ("fast", 2),
                    ("fast", 3),
                    ("fast", 5),
                ]:
                    proc = subprocess.run(
                        [OUT / engine, "0", "0", "0", "4", "7", "0"],
                        input=rom + bytes([1]) * 16384,
                        env=dict(os.environ, W2_RULE=str(rule)),
                        capture_output=True,
                        timeout=10,
                        check=False,
                    )
                    lines = proc.stdout.decode().splitlines()
                    (use,) = [l for l in lines if l.startswith("L ")]
                    if rule == 5:
                        if proc.returncode != 3 or use != "L 0004 0008 unknown":
                            raise ValueError(use)
                    else:
                        proc.check_returncode()
                        _, src, pc, acc, arg, old, _, pin, _, flag, target, gap = (
                            use.split()
                        )
                        wanted = {
                            0: 1,
                            1: int(pin),
                            2: prior + 1,
                            3: 3 - int(pin),
                            4: int(pin),
                        }[rule]
                        if (
                            src,
                            pc,
                            int(acc, 16),
                            arg,
                            int(old),
                            int(flag),
                            target,
                            gap,
                        ) != (
                            "0004",
                            "0008",
                            a,
                            "80",
                            prior + 1,
                            wanted,
                            "0010" if wanted == 2 else "000a",
                            "4",
                        ):
                            raise ValueError(use)
                    probes.append(use)
                if probes[1] != probes[2]:
                    raise ValueError(probes)
                rows.append({"op": op, "a": a, "prior": prior, "traces": probes})
    save("synthetic", rows)
    print("Synthetic CALL/ST/RET probes", len(rows))


def starts():
    from . import circuit

    # circuit-matrix checks all retirements, including the long Reset tails.
    rows = json.loads((circuit.OUT / "matrix.json").read_text())
    if len(rows) != 78 or not all("digest" in r or "witnesses" in r for r in rows):
        raise ValueError("Run make circuit-matrix for the extended startup audit")
    save("starts", rows)
    return rows


def analyze(name):
    """May-reach analysis over decoded addresses. Observed RET destinations
    overapproximate caller contexts. No synthetic fallthrough past a call."""
    from .recovery import load
    from .trainer_coverage import next_byte

    d = load(name)
    rom = d["rom"]
    ops = {pc: semantic(rom[pc]) for pc in d["decoded"]}
    missing = set()
    pairs = []
    for pc, op in ops.items():
        if not 32 <= op <= 34:
            continue
        todo = [next_byte(pc, 2)]
        seen = set()
        while todo:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            if p not in ops:
                missing.add(p)
                continue
            o = ops[p]
            if writes(o) or 32 <= o <= 34:
                continue
            if o == 46:
                pairs.append([pc, p])
            if o < 32 or o in (48, 59):
                dest = d["edges"][p] | {
                    e[0] for e in d["details"].get(p, {}).get("E", [])
                }
                todo.extend(dest)
                if not dest:
                    missing.add(p)
            elif 44 <= o <= 47:
                todo.append((p & 0x3F00) | rom[next_byte(p, 1)])
                if o != 47:
                    todo.append(next_byte(p, 2))
            elif o in (37, 38, 39, 49, 63) or o >= 192:
                todo.append(next_byte(p, 2 if o == 37 else 1))
            else:
                missing.add(p)
    raw = [
        p for p, op in enumerate(rom) if 32 <= op <= 34 and rom[next_byte(p, 2)] == 46
    ]
    return {
        "raw": raw,
        "decoded": sum(32 <= o <= 34 for o in ops.values()),
        "consumers": sorted(p for p, o in ops.items() if o == 46),
        "pairs": sorted(pairs),
        "frontier": sorted(missing),
    }


def audit(rows):
    results = {}
    for name in ["trainer", "p7"]:
        data = analyze(name)
        uses = {}
        for r in sorted(rows, key=lambda item: item["keys"]):
            if r["image"] != name:
                continue
            for engine in ("fast", "edge"):
                for line in r[engine]["uses"]:
                    _, src, pc, *fields = line.split()
                    nxt = fields[-2]
                    key = f"{src}-{pc}"
                    entry = uses.setdefault(
                        key, {"fast": 0, "edge": 0, "witnesses": {}}
                    )
                    entry[engine] += 1
                    entry["witnesses"].setdefault(f"{engine}-{nxt}", [r["id"], line])
        results[name] = dict(**data, observed=uses)
    save("audit", results)
    return results


def oracle(row):
    """Report arithmetic independently of either emulator's diagnostic numbering."""
    if "x" not in row:
        return None
    x, y = row["x"], row["y"]
    if not x and y <= 0:
        return "domain"
    # Repeated multiplication avoids using host exponentiation as an oracle.
    value = math.prod([x] * abs(y))
    if y >= 0:
        return value
    if row["lang"] == "f":
        return math.trunc(1 / value)
    return 1 / value


def agreement(value, reference):
    text = value.splitlines()[-1].strip().removeprefix("A=")
    if reference == "domain":
        return bool(re.fullmatch(r"!\d{4} ERROR", text))
    try:
        return math.isclose(float(text), reference, rel_tol=1.2e-5)
    except ValueError:
        return False


def summarize(rows):
    grid = [r for r in rows if "x" in r]
    result = {
        "total": len(rows),
        "same": sum(r["matched"] for r in rows),
        "visible": sum(r["fast"].get("out") != r["edge"].get("out") for r in rows),
        "timing": sum(r["fast"]["steps"] != r["edge"]["steps"] for r in rows),
        "consumed": sum(bool(r["fast"]["uses"]) for r in rows),
    }
    result["legacyDifferences"] = sum(
        r.get("legacy", r["fast"]).get("out") != r["fast"].get("out") for r in rows
    )
    if not grid:
        return result
    for lang in "af":
        sample = [r for r in grid if r["lang"] == lang]
        result[lang] = [
            sum(
                agreement(r.get("rules", [r["fast"]["out"]] * 6)[i], oracle(r))
                for r in sample
            )
            for i in range(6)
        ]
    return result


def check_diagnostic(row):
    # Pin observed table data and control flow independently of engine agreement.
    probes = {
        "0**(-1)": ("0115", "4d", "0812"),
        "(1-1)**(-1)": ("0114", "4c", "0812"),
        "0**(1-2)": ("0114", "4c", "0812"),
        "0**(-8)": ("0115", "4d", "0812"),
        "0**(-9)": ("0116", "4e", "0842"),
        "0**(-1.)": ("0116", "4e", None),
    }
    if row.get("mode") != "literal" or row["expr"] not in probes:
        return
    code, value, target = probes[row["expr"]]
    result = row["fast"]
    if row["lang"] == "f" and row["expr"] != "0**(-1.)":
        assert result["out"] == "0.0" and result["uses"][0].split()[10] == "3aae"
        return
    trace = {v.split()[2]: v.split()[3:5] for v in result["trace"]}
    assert result["out"] == "!" + code + " ERROR", row["id"]
    assert trace["0059"][1] == value, row["id"]
    assert trace.get("0810", [None])[0] == target, row["id"]


def validate(rows):
    for r in rows:
        check_diagnostic(r)
        # Positive powers, zero exponents and ALGOL arithmetic constrain both models.
        # The FORTRAN negative integer cases are the experiment.
        if (
            "x" in r
            and (r["lang"] == "a" or r["y"] >= 0)
            and not all(agreement(r[e]["out"], oracle(r)) for e in ("fast", "edge"))
        ):
            raise ValueError(("arithmetic", r["id"]))
        for e in ("fast", "edge"):
            for event in r[e].get("trace", []):
                fields = event.split()
                if fields[2] == "0059" and "ERROR" in r[e]["out"]:
                    value = int(fields[4], 16)
                    if f"!{value:04o} ERROR" not in r[e]["out"]:
                        raise ValueError(("octal diagnostic", r["id"], e, event))
            for line in r[e]["uses"]:
                _, src, pc, a, b, _prior, _c4, c8, w1, w2, nxt, gap = line.split()
                if (r["image"], src, pc, b, gap) != (
                    "trainer",
                    "3a9b",
                    "3a9d",
                    "80",
                    "1",
                ):
                    raise ValueError(("new consumer", r["id"], line))
                if (
                    int(w1) != 1 + (a == "80")
                    or int(c8) != 1 + (int(a, 16) >> 7)
                    or nxt != ("3aae" if w2 == "2" else "3a9f")
                ):
                    raise ValueError(("branch mismatch", line))
        if not r["matched"] and r["fast"]["uses"] == r["edge"]["uses"]:
            raise ValueError(("unexplained difference", r["id"]))


def compact(row):
    result = {k: row[k] for k in ("id", "lang", "mode", "source", "expr", "commands")}
    result.update(reference=oracle(row), rules=row.get("rules"))
    for key in ("edge", "fast", "legacy"):
        if key not in row:
            continue
        side = row[key]
        result[key] = {
            "out": side["out"],
            "steps": side["steps"],
            "trace": side["trace"],
            "uses": side["uses"],
            "clocks": side["clocks"],
        }
    return result


def publish(p, lib, boots, sites):
    examples = [
        "0**(-1)",
        "1**(-1)",
        "(-1)**(-1)",
        "(-1)**(-2)",
        "2**(-3)",
        "2.**(-3)",
        "2**3",
        "0**1",
        "(1-1)**(-1)",
        "0**(-1.)",
        "0.**(-1)",
        "I**(-1), I=2",
        "1/(2**3)",
        "(0)**(-1)",
        "0**(-8)",
        "0**(-9)",
        "0**(1-2)",
    ]
    cases = [
        compact(r) for r in p if r["expr"] in examples and r["mode"] != "assignment"
    ]
    cases.sort(key=lambda r: (examples.index(r["expr"]), r["lang"] != "f"))
    report = {
        "powers": summarize(p),
        "library": summarize(lib),
        "cases": cases,
        "boots": len(boots),
        "sites": sites,
    }
    save("report", report)
    for name in ["powers", "library"]:
        print(name, report[name])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["power-test", "w2-audit", "w2-compare", "w2-report"]
    )
    parser.add_argument("--jobs", type=int, default=6, choices=range(1, 33))
    args = parser.parse_args()
    prepare()
    synthetic()
    with ThreadPoolExecutor(args.jobs) as pool:
        p = sweep(pool, powers(), "powers") if args.action != "w2-audit" else []
        validate(p)
        if args.action == "power-test":
            print(summarize(p))
            return
        lib = sweep(pool, library(), "library")
        validate(lib)
        boots = starts()
        sites = audit(p + lib)
        if args.action != "w2-audit":
            publish(p, lib, boots, sites)


if __name__ == "__main__":
    main()
