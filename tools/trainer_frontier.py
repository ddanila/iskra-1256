"""Find unresolved DISPATCH edges and test the highest-priority live readers."""

import argparse
import subprocess
from collections import defaultdict

from . import trainer_context as context
from . import trainer_reach as reach
from .trainer_rom import SIZE, next_byte, require, rom
from .trainer_symbolic import search
from .trainer_symbolic_probe import ENGINE, OUT, baseline, inventory, save, trace

DISPATCH = (0x30, 0x38)
CLEARS = (0x2C, 0x2D, 0x2E, *DISPATCH)


def check_edges(edges):
    data = "".join(f"{p:x} {q:x}\n" for p, q in edges).encode()
    output = subprocess.check_output(
        [ENGINE, "clear", "0"], input=rom() + data, timeout=60
    )
    result = {}
    for pair, line in zip(edges, output.splitlines(), strict=True):
        p, q, n = line.split()
        require(
            (int(p, 16), int(q, 16)) == pair and 0 < int(n) <= 2048, "edge certificate"
        )
        result[pair] = int(n)
    return result


def partitions():
    image = rom()
    context.verify()
    targets = {pc: items for pc, items in inventory().items() if image[pc] in DISPATCH}
    incoming = defaultdict(set)
    roles = bytearray(SIZE)
    for pc, bank, mask, flags in context.entries():
        # Include the continuation of every CALL, even without a known
        # matching return. Never apply the CALL's input ACC to that edge.
        for dest, _, _, _ in reach.transitions(
            image, pc, bank, int(mask, 16), flags, roles
        ):
            if dest in targets:
                incoming[dest].add(pc)
    edges = sorted(
        (p, q) for q, src in incoming.items() for p in src if image[p] in CLEARS
    )
    proved = check_edges(edges)
    rows = []
    for q, slots in targets.items():
        fixed = {p: proved[p, q] for p in sorted(incoming[q]) if (p, q) in proved}
        other = sorted(incoming[q] - fixed.keys())
        remaining = [
            s for s, a in slots if other or not fixed or q in (0, 256) or a == 0
        ]
        rows.append(
            {
                "reader": q,
                "zero_edges": fixed,
                "other": other,
                "targets": remaining,
                "conditional_exclusions": [s for s, a in slots if fixed and a],
            }
        )
    save(OUT / "edges.json", rows)
    print(len(proved), "checked edges across", len(rows), "observed dispatch readers")
    return rows


def census(jobs):
    samples = defaultdict(dict)
    for packed, *fields in baseline(None, jobs)["records"]:
        pc, a = divmod(packed, 256)
        require(rom()[pc] in DISPATCH and a == fields[6], "invalid dispatch sample")
        event = [next_byte(pc, a + 2), *fields]
        by_selector = samples[pc]
        if a not in by_selector or event[2] < by_selector[a][2]:
            by_selector[a] = event
    return samples


def rank(rows, samples):
    candidates = []
    for row in rows:
        pc = row["reader"]
        if not row["targets"]:
            continue
        records = list(samples[pc].values())
        selectors = set()
        for addr, _, _, _, _, prev, _, a, _ in records:
            require(addr == next_byte(pc, a + 2), "selector mismatch")
            require(prev not in row["zero_edges"] or not a, "violated clearing edge")
            selectors.add(a)
        if not selectors:
            continue
        candidates.append(dict(**row, selectors=sorted(selectors)))
    candidates.sort(
        key=lambda r: (
            len(r["selectors"]) == 1,
            -len(r["targets"]),
            -len(r["selectors"]),
            r["reader"],
        )
    )
    save(OUT / "rank.json", candidates)
    return candidates


def explore(row, samples, jobs, budget):
    pc = row["reader"]
    seeds = sorted(samples[pc].values(), key=lambda r: r[2])[:budget]
    trials = []
    for event in seeds:
        t = trace(pc, event, 1024)
        t["stamp"] = baseline(None, jobs)["stamp"]
        trials.append(search(pc, t, row["targets"], jobs, budget // len(seeds)))
    save(OUT / f"dispatch-{pc:04x}.json", {"ranking": row, "search": trials})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--proof-only", action="store_true")
    parser.add_argument("--readers", type=int, default=3)
    parser.add_argument("--budget", type=int, default=256)
    args = parser.parse_args()
    require(0 <= args.readers and 0 < args.budget <= 10000, "invalid limits")
    rows = partitions()
    if not args.proof_only:
        samples = census(args.jobs)
        for r in rank(rows, samples)[: args.readers]:
            print(
                f"${r['reader']:04X}",
                len(r["selectors"]),
                "selectors",
                len(r["targets"]),
                "targets",
            )
            explore(r, samples, args.jobs, args.budget)
