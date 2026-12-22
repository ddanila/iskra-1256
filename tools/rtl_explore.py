"""Iterative physical-key search. Only chip-confirmed observations earn credit."""

import argparse
import hashlib
import json
import random
import re
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import rtl_batch as batch
from . import rtl_coverage as coverage
from . import rtl_search as search
from . import trainer_rtl as rtl
from .rtl_trials import rom_image
from .trainer_cases import candidates, cases

OUT = batch.OUT
FIXTURE = Path("tests/rtl-witnesses.json")
IMAGES = ("trainer", "p7")


def save(name, value):
    (OUT / name).write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )


def missing(points):
    result = set()
    for point in points:
        if " branch " in point:
            stem, side = point.rsplit(" ", 1)
            other = stem + (" skipped" if side == "taken" else " taken")
            if other not in points:
                result.add(other)
    return result


def seeds():
    for row in json.loads((search.OUT / "minimized.json").read_text()):
        yield row["image"], row["name"], row["contacts"]
    for row in json.loads(Path("build/workloads.json").read_text())["programs"]:
        keys = row["contacts"]
        if row["id"].startswith("manual-") and all(len(k) <= 2 for k in keys):
            yield "p7", row["id"], keys
    for case in cases():
        if not case.paper and case.ram == 4 and len(case.stream()) <= 120:
            yield "trainer", case.name, case.stream()


def mutate(rng, keys, donor, alphabet):
    out = keys.copy()
    i = rng.randrange(len(keys))
    op = rng.randrange(5)
    digits = [j for j, k in enumerate(out) if k in [f"{d:02x}" for d in range(11)]]
    if op == 0 and digits:
        out[rng.choice(digits)] = f"{rng.randrange(11):02x}"
    elif op == 1 and len(out) > 1:
        out.pop(i)
    elif op == 2:
        out.insert(i, rng.choice(alphabet))
    elif op == 3:
        out[i:] = donor[rng.randrange(len(donor)) :]
    else:
        out[i] = rng.choice(alphabet)
    return out[:160]


def generate(args, generation, corpus):
    rng = random.Random(args.seed + generation)
    catalog = list(seeds())
    fresh = iter(candidates(args.seed + generation, args.count))
    for image in IMAGES:
        original = [(name, k) for rom, name, k in catalog if rom == image and k]
        gained = [(r["name"], r["contacts"]) for r in corpus if r["image"] == image]
        alphabet = sorted({k for _, keys in original for k in keys})
        for i in range(IMAGES.index(image), args.count, 2):
            name, keys = rng.choice(gained if gained and i % 4 < 2 else original)
            parent = [name]
            if image == "trainer" and i % 8 == 6:
                case = next(fresh, None)
                if case:
                    keys = case.stream()
                    parent = [case.name]
            elif generation == 0 and i // 2 < min(40, len(original)):
                name, keys = original[i // 2]
                parent = [name]
            else:
                donor, other = rng.choice(original)
                keys = mutate(rng, keys, other, alphabet)
                parent.append(donor)
            yield {
                "name": f"g{generation}-{i}",
                "image": image,
                "ram": 8 if args.extended and (i // 2) % 2 else 4,
                "parents": parent,
                "contacts": keys,
            }


def native(row, keys=None):
    return search.fast(row["image"], keys or row["contacts"], row["ram"])


def screen(row):
    try:
        return row, native(row)[0], None
    except subprocess.TimeoutExpired:
        return row, set(), "timeout"
    except ValueError as exc:
        reason = str(exc)
        for tag in (
            "instruction limit",
            "invalid alias BCD digit",
            "unsupported opcode",
            "unknown P7 byte",
            "unarmed keyboard",
            "missing return address",
        ):
            if tag in reason:
                return row, set(), tag
        return row, set(), "incomplete input"


def choose(rows, base, limit):
    goals = missing(base)
    chosen = []
    known = base.copy()
    for image in IMAGES:
        for _ in range(limit):

            def score(pair):
                row, new = pair
                return (
                    -len(new & goals),
                    *(
                        -sum(f" {kind} " in p for p in new)
                        for kind in ("retire", "opcode", "lookup")
                    ),
                    -len(new),
                    len(row["contacts"]),
                    row["name"],
                )

            options = [
                (r, s - known) for r, s in rows if r["image"] == image and s - known
            ]
            if not options:
                break
            row, new = min(options, key=score)
            known.update(new)
            chosen.append(dict(row, goals=sorted(new)))
    return chosen


def reduce(row):
    def keep(keys):
        try:
            return set(row["goals"]) <= native(row, keys)[0]
        except (ValueError, subprocess.TimeoutExpired):
            return False

    return dict(
        row, contacts=search.minimize(row["contacts"], keep), original=row["contacts"]
    )


def chip(row):
    name = "explore-" + row["name"]
    p7 = row["image"] == "p7"
    case = ("8k-" if row["ram"] == 8 and not p7 else "") + name
    folder = rtl.OUT / "cases" / case
    seen, events, expected = native(row)
    if set(row["goals"]) - seen:
        raise ValueError((case, "lost native goals"))
    try:
        display = rtl.run(
            name,
            contacts=row["contacts"],
            ram=row["ram"],
            p7=p7,
            accelerate=True,
            variant="obj",
        )
    except ValueError:
        failure = folder / "failure.json"
        if not failure.exists():
            raise
        category = json.loads(failure.read_text())["category"]
        if category == "divergence":
            raise
        return category
    if display != expected:
        raise ValueError((case, "native display mismatch"))
    coverage.check_addresses(case, events)
    obs = coverage.observations(folder)
    if set(row["goals"]) - {row["image"] + " " + p for p in obs}:
        raise ValueError((case, "missing RTL goals"))
    steps = int(re.search(r"in (\d+) steps", (folder / "rtl.log").read_text())[1])
    return display, obs, steps, (folder / "native.log").read_text()


def confirm(rows, pool):
    # Independent reference also classifies strict hardware stops before
    # submitting a group to the all-or-nothing fork runner.
    start = time.monotonic()
    refs = list(pool.map(chip, rows))
    costs = {"chipSeconds": time.monotonic() - start, "groups": []}
    for image in IMAGES:
        for ram in [4, 8]:
            ids = [
                i
                for i, r in enumerate(rows)
                if r["image"] == image
                and r["ram"] == ram
                and not isinstance(refs[i], str)
            ]
            streams = [rows[i]["contacts"] for i in ids]
            profiles = [
                [int(n) for n in re.findall(r"wait .*? and (\d+) steps", refs[i][3])]
                for i in ids
            ]
            for prefix, indices in batch.groups(streams, image == "p7", profiles):
                results, cost = batch.execute(
                    [streams[j] for j in indices], prefix, image == "p7", ram
                )
                costs["groups"].append(cost)
                for j, actual in zip(indices, results, strict=True):
                    if actual != refs[ids[j]]:
                        raise ValueError((rows[ids[j]]["name"], "packed mismatch"))
    return refs, costs


def report():
    baseline = json.loads((OUT / "baseline.json").read_text())
    discovery = json.loads((OUT / "discoveries.json").read_text())
    corpus = json.loads((OUT / "corpus.json").read_text())
    blocked = json.loads((OUT / "blocked.json").read_text())
    points = set(baseline["owner"]) | set(discovery)
    gaps = missing(points)
    save(
        "gaps.json",
        {
            "branches": sorted(gaps),
            "unobservedOpcodes": {
                image: [
                    f"{n:02x}"
                    for n in range(256)
                    if f"{image} opcode {n:02x}" not in points
                ]
                for image in IMAGES
            },
        },
    )
    lines = [
        "# Verified keyboard discoveries",
        "",
        f"Stopped after {baseline['completed']} generations ({baseline['stop']}).",
        f"Covered {len(missing(baseline['owner']) & discovery.keys())} initial branch targets. {len(gaps)} one-sided branches remain, including newly reached branches.",
        "",
        "Case | Image | KiB | Contacts | New observations",
        "---|---|---:|---:|---:",
    ]
    for row in corpus:
        lines.append(
            f"{row['name']} | {row['image']} | {row['ram']} | {len(row['original'])} → {len(row['contacts'])} | {len(row['verified'])}"
        )
    lines += ["", "## Blocked candidates", ""] + [
        f"- {k} ({v})" for k, v in sorted(Counter(r["reason"] for r in blocked).items())
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def run(args, pool):
    from .evidence import validate
    baseline = validate(search.OUT / "combined/coverage.json")
    baseline.update(
        parameters=vars(args),
        rom={
            name: hashlib.sha256(rom_image(name == "p7")).hexdigest() for name in IMAGES
        },
        engine="Verilator resolved obj + packed batch, seed 1",
    )
    known = set(baseline["owner"])
    owners = {}
    corpus = []
    blocked = []
    perf = []
    tried = set()
    idle = 0
    for g in range(args.generations):
        start = time.monotonic()
        trial = []
        for row in generate(args, g, corpus):
            key = row["image"], row["ram"], tuple(row["contacts"])
            if key not in tried:
                tried.add(key)
                trial.append(row)
        poolrows = []
        for row, seen, reason in pool.map(screen, trial):
            if reason:
                blocked.append(dict(row, reason=reason))
            elif seen - known:
                poolrows.append((row, seen - known))
        winners = choose(poolrows, known, args.limit)
        print(
            g,
            "screened",
            len(trial),
            "selected",
            [r["name"] for r in winners],
            flush=True,
        )
        reduced = list(pool.map(reduce, winners))
        elapsed = time.monotonic() - start
        refs, cost = confirm(reduced, pool)
        perf.append(dict(cost, nativeSeconds=elapsed, candidates=len(trial)))
        before = len(known)
        for row, ref in zip(reduced, refs, strict=True):
            if isinstance(ref, str):
                blocked.append(dict(row, reason=ref))
                continue
            gain = {row["image"] + " " + x for x in ref[1]} - known
            if gain:
                known.update(gain)
                owners.update({p: row["name"] for p in gain})
                corpus.append(dict(row, verified=sorted(gain)))
        idle = idle + 1 if len(known) == before else 0
        baseline.update(
            completed=g + 1,
            stop="plateau"
            if idle >= args.patience
            else "budget"
            if g + 1 == args.generations
            else "in progress",
        )
        for name, value in [
            ("baseline", baseline),
            ("corpus", corpus),
            ("discoveries", owners),
            ("blocked", blocked),
            ("performance", perf),
        ]:
            save(name + ".json", value)
        report()
        if idle >= args.patience:
            break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["run", "report", "verify"])
    parser.add_argument("--extended", action="store_true")
    for option, default in [
        ("seed", 1256),
        ("generations", 5),
        ("count", 512),
        ("limit", 4),
        ("patience", 2),
        ("jobs", 3),
    ]:
        parser.add_argument("--" + option, type=int, default=default)
    args = parser.parse_args()
    if min(args.generations, args.count, args.limit, args.patience, args.jobs) < 1:
        parser.error("positive budgets required")
    OUT.mkdir(exist_ok=True, parents=True)
    if args.action == "report":
        return report()
    with ThreadPoolExecutor(args.jobs) as pool:
        if args.action == "verify":
            rows = json.loads(FIXTURE.read_text())
            for row in rows:
                row["contacts"] = row["contacts"].split()
            refs, _ = confirm(rows, pool)
            if not refs or any(isinstance(r, str) for r in refs):
                raise ValueError("lost witness")
        else:
            run(args, pool)


if __name__ == "__main__":
    main()
