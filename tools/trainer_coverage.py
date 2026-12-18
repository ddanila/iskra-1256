"""Profile language tests independently of the frozen museum ISA corpus."""

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from . import circuit_library as circuit
from .console import display
from .trainer import BUILD, prepare
from .trainer_cases import Case, candidates, cases

OUT = Path("build/trainer-coverage")


def check(case, text):
    errors = re.findall(r"!(\d+) ERROR", text)
    if case.error:
        if (
            not errors
            or errors[0] != case.error
            or ("!0017 STOP" in text and not case.name.startswith("a-editor-"))
        ):
            raise ValueError(f"expected {case.error}, got {errors[:1]}")
        return
    if errors or "BUST" in text:
        raise ValueError(f"unexpected diagnostic {errors[:1]}")
    if (
        case.marker == "!0013 TOO BIG"
        and case.marker in text
        and "!0017 STOP" not in text
    ):
        return
    if "!0003 RUN" not in text or "!0017 STOP" not in text.split("!0003 RUN", 1)[1]:
        raise ValueError("incomplete execution")
    body = text.split("!0003 RUN", 1)[1]
    if case.marker and case.marker not in body:
        raise ValueError("missing " + case.marker)
    if case.expected:
        output = body.split("!0017 STOP")[0]
        if case.lang == "f":
            output = "\n".join(l for l in output.splitlines() if "=" not in l)
        numbers = [
            float(x)
            for x in re.findall(
                r"(?m)^\s*(?:[A-Z]+=\s*)?([+-]?\d+\.?\d*(?:E[+-]?\d+)?)\s*$", output
            )
        ]
        if len(numbers) != len(case.expected) or not all(
            math.isclose(x, y, rel_tol=1e-10, abs_tol=1e-12)
            if case.keys.startswith("<D-RUN>")
            else math.isclose(x, y, rel_tol=1.2e-5, abs_tol=1e-7)
            for x, y in zip(numbers, case.expected)
        ):
            raise ValueError(f"expected {case.expected}, got {numbers[:5]}")


def execute(case, profile=False, keys=None):
    stream = case.stream() if keys is None else keys
    with TemporaryDirectory() as folder:
        path = Path(folder)
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        env.update(
            ISKRA_TRAINER="1",
            ISKRA_RAM_KIB=str(case.ram),
            ISKRA_PRINTER=str(path / "paper"),
        )
        if profile:
            env["ISKRA_SEMANTIC"] = str(path / "events")
        if keys is not None:
            env["ISKRA_LONG_RUN"] = "1"
        p = subprocess.run(
            ["build/functional/terminal", BUILD / "rom.bin", BUILD / "valid.bin"],
            env=env,
            input=" ".join(stream).encode(),
            capture_output=True,
            check=False,
            timeout=60,
        )
        text = display(p.stdout)
        stop = re.search(rb"keyboard wait 0f10 after (\d+) instructions", p.stderr)
        if p.returncode or not stop:
            raise ValueError((case.name, p.stderr[-100:]))
        if keys is None:
            if case.paper and case.paper not in display((path / "paper").read_bytes()):
                raise ValueError(case.name + " printer")
            try:
                check(case, text)
            except ValueError as exc:
                raise ValueError(f"{case.name} {exc} {text[-80:]!r}") from exc
        events = read_events(path / "events") if profile else set()
        return int(stop[1]), events


def test(case):
    try:
        execute(case)
    except ValueError as exc:
        return str(exc)
    return ""


def read_events(path):
    events = set()
    with path.open() as stream:
        for line in stream:
            if line[0] not in "PET":
                continue
            kind, pc, addr, mask, *_ = line.split()
            if kind == "P":
                events.add((kind, int(pc)))
            elif kind == "E":
                events.add((kind, int(pc), int(addr)))
            else:
                events.add((kind, int(pc), int(addr), int(mask)))
    return events


def baseline():
    from .firmware_trace import tests
    from .trainer_catalog import programs

    data = {"programs": [], "trainer": {"programs": programs()}}
    for image, item, group in tests(data):
        if image != "trainer":
            continue
        name = item["id"]
        lang = (
            "cold"
            if name == "cold"
            else (
                "a"
                if name.startswith("a-") or item.get("language") == "ALGOL 60"
                else "f"
            )
        )
        yield (
            Case(
                group + "-" + name,
                lang,
                "\n".join(item.get("lines", [])),
                keys=""
                if name == "cold"
                else "<DISPLAY>"
                + (" ".join(item["inputs"]) + " " if "inputs" in item else ""),
            ),
            item["contacts"],
        )


def profile(pair):
    case, keys = pair
    count, events = execute(case, True, keys)
    return case, keys if keys is not None else case.stream(), count, events


def next_byte(pc, delta):
    return (pc & 0x3F00) | ((pc + delta) & 255)


def roles(events, rom):
    from .assembler import isa

    instructions = isa()
    result = bytearray(16384)
    for e in events:
        pc = e[1]
        if e[0] == "P":
            result[pc] |= 1
            if instructions[rom[pc]]["size"] == 2:
                result[next_byte(pc, 1)] |= 2
        if e[0] == "T":
            result[e[2]] |= 4
    return result


def summarize(events, rom):
    role = roles(events, rom)
    branches = {}
    for e in sorted(events):
        if e[0] == "E" and 44 <= rom[e[1]] <= 46:
            branches.setdefault(e[1], []).append(e[2])
    return {
        "pc": sum(bool(v & 1) for v in role),
        "operand": sum(bool(v & 2) for v in role),
        "read": sum(bool(v & 4) for v in role),
        "unknown": role.count(0),
        "both": sum(len(dest) == 2 for dest in branches.values()),
        "conditional": len(branches),
        "selectors": sum(e[0] == "T" and rom[e[1]] in (48, 56) for e in events),
    }


def collect(pool, deck):
    rom = (BUILD / "rom.bin").read_bytes()
    groups = {
        k: set()
        for k in (
            "a",
            "f",
            "cold",
            "baseline",
            "all",
            "diagnostics",
            "success",
            "expanded",
            "double",
        )
    }
    owners = {}
    runs = []
    for case, stream, count, events in pool.map(profile, deck):
        if case.name.startswith(("catalog-", "probe-")):
            groups["baseline"].update(events)
        if case.error or case.marker == "!0013 TOO BIG":
            groups["diagnostics"].update(events)
        elif case.expected:
            groups["success"].update(events)
        if case.keys.startswith("<D-RUN>"):
            groups["double"].update(events)
        if case.ram > 4:
            groups["expanded"].update(events)
        groups[case.lang].update(events)
        groups["all"].update(events)
        idx = len(runs)
        for e in events:
            if e not in owners or len(stream) < len(runs[owners[e]]["contacts"]):
                owners[e] = idx
        runs.append(
            {
                "id": case.name,
                "lang": case.lang,
                "retired": count,
                "contacts": stream,
                "source": case.source,
                "paper": case.paper,
                "expected": case.expected,
                "error": case.error,
                "marker": case.marker,
                "ram": case.ram,
                "keys": case.keys,
            }
        )
    summary = {k: summarize(v, rom) for k, v in groups.items()}
    for k, v in summary.items():
        print(k, v, flush=True)
    return runs, groups, owners


def fixed():
    return [*baseline(), *((c, None) for c in cases())]


def terminal_result(engine, run):
    args = [
        circuit.OUT / ("library-" + engine),
        "1",
        "0",
        "0",
        str(run["ram"]),
        str(run["retired"] + 100000),
        "0",
    ]
    data = circuit.image("trainer") + " ".join(run["contacts"]).encode()
    log = (
        subprocess.run(args, input=data, capture_output=True, check=True, timeout=60)
        .stdout.decode()
        .splitlines()
    )
    stops = [s for s in log if s.startswith("W ")]
    if len(stops) != len(run["contacts"]) + 1 or any(s.startswith("S ") for s in log):
        raise ValueError(f"{engine} {run['id']} incomplete after divergence")
    output = bytes(int(l.split()[2], 16) for l in log if l.startswith("D "))
    return {
        "text": display(output).split("!0003 RUN")[-1].strip(),
        "steps": int(stops[-1].split()[1]),
    }


def differential(run):
    item = {**run, "id": "trainer-" + run["id"], "ramKiB": run["ram"]}
    result = circuit.replay(item, True, run["retired"])
    if result["matched"]:
        return None
    trace = (circuit.FOLDER / (item["id"] + ".txt")).read_text().splitlines()[1:]
    first = next(l for l in trace if l.split(" | ")[0] != l.split(" | ")[1])
    # Bound the exception to observed cases and the precise first differing edge.
    if not (
        re.fullmatch(r"[af]-(expr-4|error-7|power-[012])", run["id"])
        and "3a9d 2e -> 3aae" in first.split(" | ")[0]
        and "3a9d 2e -> 3a9f" in first.split(" | ")[1]
    ):
        raise ValueError(f"{run['id']} new divergence {first}")
    result = {
        "id": run["id"],
        "first": first,
        "reference": terminal_result("reference", run),
        "edge": terminal_result("edge", run),
    }
    if (result["reference"]["text"] != result["edge"]["text"]) != (
        run["id"] == "f-error-7"
    ):
        raise ValueError(result)
    if run["id"] == "f-error-7" and (
        result["reference"]["text"] != "!0115 ERROR"
        or result["edge"]["text"].splitlines() != ["0.0", "!0017 STOP"]
    ):
        raise ValueError(result)
    return result


def compare(runs, pool):
    circuit.FOLDER.mkdir(exist_ok=True, parents=True)
    divergent = [x for x in pool.map(differential, runs) if x]
    report = {
        "total": len(runs),
        "matched": len(runs) - len(divergent),
        "differences": divergent,
    }
    save("comparison.json", report)
    print(report["matched"], "matched,", len(divergent), "open W2 differences")
    return report


def save(name, value):
    (OUT / name).write_text(
        json.dumps(value, separators=(",", ":"), ensure_ascii=False, sort_keys=True)
        + "\n"
    )


def profile_candidate(c):
    try:
        return profile((c, None))
    except (ValueError, subprocess.TimeoutExpired) as e:
        return {"case": asdict(c), "reason": str(e)[:250]}


def search(pool, seed, count):
    # Reproducible order even when workers finish out of order. Reduce the
    # corpus by discarding any case whose contributions survive its removal.
    from collections import Counter

    _, groups, _ = collect(pool, fixed())
    base = groups["all"]
    new = []
    errors = []
    for result in pool.map(profile_candidate, candidates(seed, count)):
        if isinstance(result, dict):
            errors.append(result)
            continue
        c, keys, _, events = result
        delta = events - base
        if delta:
            new.append((len(keys), c, delta))
    hits = Counter(e for _, _, events in new for e in events)
    kept = []
    for _, c, events in sorted(new, key=lambda row: -row[0]):
        if all(hits[e] > 1 for e in events):
            hits.subtract(events)
        else:
            kept.append(asdict(c))
    save(
        "search.json",
        {"seed": seed, "attempts": count, "corpus": kept, "review": errors},
    )
    print("New events", len(hits), "retained", len(kept), "for review", len(errors))


def save_coverage(runs, groups, owners):
    from .recovery import load

    rom = (BUILD / "rom.bin").read_bytes()
    source = load("trainer")
    if source["rom"] != rom:
        raise ValueError("coverage ROM changed")
    summary = {k: summarize(v, rom) for k, v in groups.items()}
    maps = {k: roles(v, rom) for k, v in groups.items()}
    if {pc for pc, v in enumerate(maps["baseline"]) if v & 1} != set(source["hits"]):
        raise ValueError("missing baseline instructions")
    entries = source["entries"] | {
        e[2]
        for e in groups["all"]
        if e[0] == "E" and (rom[e[1]] < 32 or rom[e[1]] in (48, 56))
    }
    summary["all"]["entryCount"] = len(entries)
    summary["all"]["baselineEntries"] = len(source["entries"])
    missing = sorted(pc for pc in entries if not maps["all"][pc] & 1)
    summary["all"]["missingEntries"] = missing
    branches = {}
    selectors = {}
    witnesses = {}
    for e, idx in sorted(owners.items()):
        pc = e[1]
        if e[0] == "E" and 44 <= rom[pc] <= 46:
            branches.setdefault(pc, {})[e[2]] = idx
        elif e[0] == "T":
            selectors.setdefault(pc, []).append([e[3], e[2], idx])
            witnesses[e[2]] = idx
        elif e[0] == "P":
            witnesses[pc] = idx
    # Keep operand and table reads separate from retirements.
    for pc, v in enumerate(maps["all"]):
        if v == 2:
            witnesses[pc] = witnesses[next_byte(pc, -1)]
    report = {
        "rom": hashlib.sha256(rom).hexdigest(),
        "summary": summary,
        "roles": {k: "".join(map(str, v)) for k, v in maps.items()},
        "branches": branches,
        "selectors": selectors,
        "witness": witnesses,
        "runs": runs,
    }
    baseline = summary["baseline"]
    if (
        summary["all"]["unknown"] >= baseline["unknown"]
        or summary["all"]["both"] <= baseline["both"]
    ):
        raise ValueError("no coverage gains over baseline")
    save("coverage.json", report)
    lines = [
        "# Trainer gaps",
        "",
        "Offsets in hexadecimal. Candidate sites may be data.",
        "",
        "## Entries without retirement",
        "",
    ]
    lines.extend(
        f"- {p:04X} {source['decoded'].get(p, 'overlap or unresolved')}"
        for p in missing
    )
    lines += ["", "## Conditional sites with one observed successor", ""]
    for pc, dest in branches.items():
        if len(dest) == 1:
            targets = {next_byte(pc, 2), (pc & 0x3F00) | rom[next_byte(pc, 1)]}
            todo = targets - set(dest)
            lines.append(
                f"- {pc:04X} → "
                + ", ".join(f"{p:04X}" for p in todo)
                + f" · vary {runs[next(iter(dest.values()))]['id']}"
            )
    lines += ["", "## Unobserved ranges by page", ""]
    for match in re.finditer("0+", report["roles"]["all"]):
        start, end = match.span()
        while start < end:
            stop = min(end, (start | 255) + 1)
            lines.append(
                f"- {start:04X}–{stop - 1:04X} · {source['decoded'].get(start, 'check code and table readers')}"
            )
            start = stop
    (OUT / "gaps.md").write_text("\n".join(lines) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("test", "coverage", "search", "diff", "report")
    )
    parser.add_argument("--jobs", type=int, default=5)
    parser.add_argument("--seed", type=int, default=1256)
    parser.add_argument("--count", type=int, default=512)
    parser.add_argument(
        "--corpus", type=Path, help="Also replay a previously minimized search corpus"
    )
    args = parser.parse_args()
    prepare()
    OUT.mkdir(exist_ok=True, parents=True)
    deck = fixed()
    if not 1 <= args.jobs <= 32 or not 1 <= args.count <= 100000:
        parser.error("Use 1–32 workers and 1–100000 generated cases")
    if args.corpus:
        deck.extend(
            (Case(**c), None) for c in json.loads(args.corpus.read_text())["corpus"]
        )
    if any(
        not re.fullmatch(r"[a-z0-9-]+", c.name) or c.ram not in (4, 8) for c, _ in deck
    ):
        parser.error("Invalid case name or RAM size")
    if len({c.name for c, _ in deck}) != len(deck):
        raise ValueError("duplicate trainer case")
    with ThreadPoolExecutor(args.jobs) as pool:
        if args.action == "test":
            errors = list(
                filter(bool, pool.map(test, [c for c, k in deck if k is None]))
            )
            if errors:
                raise ValueError(errors)
            print("Passed", sum(k is None for c, k in deck), "trainer checks")
            return
        if args.action == "search":
            search(pool, args.seed, args.count)
            return
        runs, groups, owners = collect(pool, deck)
        if args.action == "diff":
            compare(runs, pool)
            return
        report = save_coverage(runs, groups, owners)
        if args.action == "coverage":
            return
        comparison = compare(runs, pool)
        if args.action == "report":
            for run in runs:
                run.pop("contacts")
            report.update(comparison=comparison)
            save("trainer-coverage.json", report)


if __name__ == "__main__":
    main()
