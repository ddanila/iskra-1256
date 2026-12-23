"""Reproducible, local 4 KiB trainer TABLE pilot."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import trainer_keyboard_routes as keyboard
from . import trainer_symbolic_slice as lift
from . import trainer_symbolic_solver as solver
from .trainer_rom import digest, require
from .trainer_symbolic_probe import (
    OUT,
    PILOT,
    baseline,
    batch,
    cases,
    identity,
    inventory,
    read,
    save,
    trace,
)

CONTROLS = {0x1F5: [0x102], 0x59: [0x3D, 0x40, 0x41, 0x44]}


def fragment(reader, entry):
    if reader == 0x1F5:
        return 0x1F3
    require(entry in (0x4E, 0x53), "unmodeled entry")
    return entry


def check(reader, records):
    for slot, name, step, _index, _caller, entry, _writer, b, a in records:
        path = fragment(reader, entry)
        require(
            slot == (reader & 0xFF00) | solver.evaluate(path, a, b)[0],
            (name, step, slot),
        )
    for control in CONTROLS[reader]:
        require(
            any(
                r[0] == control
                and r[1] == ("tail-zero" if reader == 0x1F5 else f"keys-{control:04x}")
                for r in records
            ),
            "missing control",
        )


def seeds(reader, records):
    """Shortest control and one example per observed selector writer."""
    chosen = {}
    for r in sorted(records, key=lambda r: r[2]):
        chosen.setdefault(("writer", r[6]), r)
        if r[0] in CONTROLS[reader]:
            chosen.setdefault(("control", r[0]), r)
    return list({tuple(r): r for r in chosen.values()}.values())


def slices(reader, data):
    for r in seeds(reader, data["records"]):
        file = OUT / f"slice-{reader:04x}-{r[0]:04x}-{r[6]:04x}.json"
        if file.exists():
            t = read(file)
            if t["stamp"] == data["stamp"] and t["event"] == r:
                t["nodes"] = {int(k): v for k, v in t["nodes"].items()}
                yield t
                continue
        t = trace(reader, r)
        require(lift.predict(t["nodes"], {}) == r[0], "baseline propagation")
        t["stamp"] = data["stamp"]
        save(file, t)
        yield t


def queries(reader, targets):
    return {
        f"{slot:04x}": {
            f"{pc:04x}": solver.solve(pc, slot)
            for pc, seq in solver.PATHS.items()
            if seq[-1] == reader
        }
        for slot in sorted(set(targets + CONTROLS[reader]))
    }


def replay(reader, slot, keys, hit):
    step, count, *_ = hit
    keys = keys[:count]
    status, _, _, hits, _ = batch(reader, [(keys, step)])[0]
    require(status == "budget" and hits.get(slot) == hit, "cold replay mismatch")
    return keyboard.compare(
        {
            "id": f"{slot:04x}",
            "contacts": keys,
            "retired": None,
            "events": [[step, "L", slot, reader]],
        }
    )


def search(reader, t, targets, jobs, limit):
    _slot, name, step, count, caller, entry, *_ = t["event"]
    if reader in PILOT:
        path = fragment(reader, entry)
        possible = [x for x in targets if solver.inverse(path, x)]
    else:
        possible = targets
    keys = cases()[name][0][:count]
    stamp = identity(
        [
            reader,
            t["stamp"],
            t["event"],
            targets,
            limit,
            digest(Path(__file__)),
            digest(Path(lift.__file__)),
            digest(Path(solver.__file__)),
            digest(Path(keyboard.__file__)),
            *[
                digest(Path("build/circuit/library-" + model))
                for model in ("edge", "reference")
            ],
        ]
    )
    file = OUT / f"trial-{stamp}.json"
    if file.exists():
        return read(file)
    variants = list(lift.proposals(t, keys, possible, limit))
    trials = sorted((k, step + 16000) for k, _ in variants)
    predicted = {tuple(k): v for k, v in variants if v in possible}
    stats = Counter()
    blocked = {}
    found = {}
    controls = set()
    with ThreadPoolExecutor(jobs) as pool:
        parts = [trials[i : i + 32] for i in range(0, len(trials), 32)]
        for group, results in zip(
            parts, pool.map(lambda g: batch(reader, g), parts), strict=True
        ):
            for (contacts, _), (status, _steps, shared, hits, _) in zip(
                group, results, strict=True
            ):
                stats[status] += 1
                stats["shared_contacts"] += shared
                if predicted.get(tuple(contacts)) in hits:
                    stats["predicted_hits"] += 1
                for address, hit in hits.items():
                    if hit[2:4] == [caller, entry]:
                        controls.add(address)
                    if address in targets and address not in found:
                        try:
                            found[address] = replay(reader, address, contacts, hit)
                        except ValueError as exc:
                            detail = exc.args[0]
                            if (
                                not isinstance(detail, tuple)
                                or detail[0] != "model disagreement"
                                or not detail[2]
                            ):
                                raise
                            blocked[address] = {
                                "stop": detail[2],
                                "step": hit[0],
                                "contacts": contacts[: hit[1]],
                            }
    result = {
        "seed": name,
        "step": step,
        "positions": t["positions"],
        "keyboard": t["keyboard"],
        "predicted": len(predicted),
        "trials": len(trials),
        "outcomes": stats,
        "same_route": sorted(controls),
        "verified": list(found.values()),
        "circuit_stops": blocked,
    }
    print(name, len(trials), len(predicted), list(found), flush=True)
    save(file, result)
    return result


def benchmark(material, jobs):
    """Hold out the discoveries. Compare equally many one-key edits on the old seed."""
    t = next(t for t in material if t["event"][1] == "keys-0040")
    keys = cases()["keys-0040"][0]
    targets = [0x3A, 0x42, 0x45]
    variants = list(lift.proposals(t, keys, targets, 32))
    require(all(v in targets for _, v in variants), "insufficient predictions")
    # Same contact positions, original contact-code order without target ranking.
    control = list(lift.proposals(t, keys, [], len(variants)))
    results = {}
    for label, group in (("directed", variants), ("unranked", control)):
        trials = [(k, t["event"][2] + 16000) for k, _ in group]
        with ThreadPoolExecutor(jobs) as pool:
            chunks = list(
                pool.map(
                    lambda g: batch(0x59, g),
                    [trials[i : i + 8] for i in range(0, len(trials), 8)],
                )
            )
        hits = {}
        for i, (_, _, _, observed, _) in enumerate(
            x for chunk in chunks for x in chunk
        ):
            for slot in targets:
                if slot in observed and (label == "unranked" or group[i][1] == slot):
                    hits.setdefault(slot, (i + 1, group[i][0], observed[slot]))
        results[label] = {
            "trials": len(group),
            "first": {s: h[0] for s, h in hits.items()},
        }
        if label == "directed":
            require(set(hits) == set(targets), "lost held-out target")

            def compare(slot, hits=hits):
                _, contacts, hit = hits[slot]
                record = replay(0x59, slot, contacts, hit)
                require(
                    record["events"] == [[hit[0], "L", slot, 0x59]],
                    "different recovered route",
                )

            with ThreadPoolExecutor(jobs) as pool:
                list(pool.map(compare, targets))
    save(OUT / "benchmark.json", results)
    print(results, flush=True)


def run(cmd, readers, target, jobs, budget):
    if cmd == "report":
        for reader in readers:
            r = read(OUT / f"report-{reader:04x}.json")
            require(
                r["stamp"] == baseline(reader, jobs)["stamp"]
                and r["targets"] == [s for s, _ in inventory()[reader]],
                "stale pilot",
            )
            print(
                f"${reader:04X} | {r['trials']} trials | {len(r['verified'])} new verified slots"
            )
            for slot in r["targets"]:
                label = f"{slot:04x}"
                status = ", ".join(
                    f"{p} {q['status']}" for p, q in r["queries"][label].items()
                )
                stops = {
                    trial["circuit_stops"][str(slot)]["stop"]
                    for trial in r["search"]
                    if str(slot) in trial["circuit_stops"]
                }
                print(
                    f"  ${slot:04X} | {status} |",
                    "verified" if label in r["verified"] else "open",
                    *sorted(stops),
                )
        return
    if cmd == "smoke":
        solver.verify(False)
        return
    if cmd in ("verify", "pilot"):
        solver.verify(True)
        for h in keyboard.reviewed():
            if h["id"] in ("07dd", "07df"):
                require(keyboard.compare(h) == h, "dispatch control")
        if cmd == "verify":
            return
    ranked = inventory()
    save(OUT / "inventory.json", list(ranked.items()))
    for reader in readers:
        targets = [s for s, _ in ranked[reader]]
        if target is not None:
            require(target in targets, "not an open pilot target")
            targets = [target]
        data = baseline(reader, jobs)
        records = data["records"]
        check(reader, records)
        report = {
            "reader": reader,
            "sessions": len(cases()),
            "writers": data["writers"],
            "first_hits": len(records),
            "targets": targets,
            "stamp": data["stamp"],
        }
        print(f"{reader:04x}", len(records), "first hits", flush=True)
        if cmd == "baseline":
            continue
        if cmd == "trace":
            list(slices(reader, data))
            continue
        report["queries"] = queries(reader, targets)
        if cmd != "solve":
            material = list(slices(reader, data))
            if reader == 0x59 and cmd == "pilot":
                benchmark(material, jobs)
            report["search"] = [
                search(reader, t, targets, jobs, budget // len(material))
                for t in material
            ]
            report["trials"] = sum(r["trials"] for r in report["search"])
            report["verified"] = sorted(
                {h["id"] for r in report["search"] for h in r["verified"]}
            )
            print(reader, report["trials"], "trials, verified", report["verified"])
        suffix = f"-{target:04x}" if target is not None else ""
        save(
            OUT
            / f"{'solve' if cmd == 'solve' else 'report'}-{reader:04x}{suffix}.json",
            report,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=[
            "baseline",
            "solve",
            "trace",
            "search",
            "pilot",
            "verify",
            "smoke",
            "report",
        ],
    )
    parser.add_argument("--reader", type=lambda s: int(s, 16), choices=PILOT)
    parser.add_argument("--target", type=lambda s: int(s, 16))
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--budget", type=int, default=1024)
    args = parser.parse_args()
    require(1 <= args.budget <= 10000 and args.jobs >= 1, "invalid limits")
    readers = [args.reader] if args.reader else PILOT
    if args.target is not None:
        readers = [r for r in readers if args.target >> 8 == r >> 8]
        require(readers, "no corresponding pilot reader")
    run(args.command, readers, args.target, args.jobs, args.budget)


if __name__ == "__main__":
    main()
