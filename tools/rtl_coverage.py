"""Select witnesses with the fast CPU and measure only verified RTL runs."""

import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import trainer_rtl as rtl
from .trainer_cases import Case
from .trainer_coverage import execute

OUT = Path("build/rtl-coverage")


def select(events):
    remaining = set().union(*events.values())
    chosen = []
    while remaining:
        name = min(events, key=lambda n: (-len(events[n] & remaining), n))
        chosen.append(name)
        remaining -= events[name]
    return chosen


def observations(folder):
    if not (folder / "result.json").exists():
        raise ValueError(f"{folder} has no verified result")
    points = set((folder / "observations").read_text().splitlines())
    hits = {p.split()[1] for p in points if p.startswith("fetch ")}
    retired = {p.split()[1] for p in points if p.startswith("retire ")}
    if not retired or retired - hits:
        raise ValueError(f"{folder} inconsistent capture and retirement")
    return points


def report(names):
    evidence = {}
    for name in sorted(names):
        root = rtl.OUT / "cases" / name
        image = "p7" if name == "p7" else "trainer"
        evidence[name] = {image + " " + p for p in observations(root)}
    chosen = select(evidence)
    owners = {}
    for name in chosen:
        for point in sorted(evidence[name]):
            owners.setdefault(point, name)
    counts = Counter(" ".join(point.split()[:2]) for point in owners)
    return {
        "cases": sorted(names),
        "witnesses": chosen,
        "counts": dict(counts),
        "owner": owners,
    }


def save(data):
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "coverage.json").write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n"
    )
    lines = [
        "# Integrated RTL observations",
        "",
        "Image and observation | Unique values",
        "---|---:",
    ]
    lines += [f"{k} | {v}" for k, v in sorted(data["counts"].items())]
    lines += ["", "Greedy witnesses in replay order", ", ".join(data["witnesses"])]
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--verilator", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    deck = {n: (s, t) for _, n, s, t in rtl.programs()}
    events = {}
    for name, (source, _) in deck.items():
        case = Case(
            name,
            "a",
            source,
            keys=("<D-RUN>" if name.endswith("-wide") else "") + "<DISPLAY>",
        )
        _, events[name] = execute(case, True, case.stream())
    names = select(events)

    def replay(n):
        rtl.run(n, *deck[n], accelerate=args.verilator)

    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(replay, names))
    rtl.run("p7", p7=True)
    for name in names:
        points = observations(rtl.OUT / "cases" / name)
        for tag, index, role in [("P", 1, "fetch"), ("T", 2, "lookup")]:
            fast = {e[index] for e in events[name] if e[0] == tag}
            actual = {int(p.split()[1], 16) for p in points if p.startswith(role + " ")}
            if fast != actual:
                raise ValueError((name, role, sorted(fast ^ actual)[:5]))
    names.append("p7")
    data = report(names)
    if args.verify:
        for name in ("add", "add-repeat"):
            rtl.run(name, *deck["add"], accelerate=args.verilator)
        root = rtl.OUT / "cases"
        if observations(root / "add") != observations(root / "add-repeat"):
            raise ValueError("non-deterministic RTL coverage")
        if report(data["witnesses"])["owner"].keys() != data["owner"].keys():
            raise ValueError("incomplete witness set")
    save(data)


if __name__ == "__main__":
    main()
