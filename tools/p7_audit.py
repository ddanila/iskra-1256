"""Reproduce the П7 bit audit with transient ROM overlays."""

import argparse
import concurrent.futures
import json
import os
import subprocess
import time
from pathlib import Path

from .p7_corpus import OUT, digest

ROM = Path("build/functional/p7.bin").read_bytes()
VALID = Path("build/functional/valid.bin").read_bytes()
OFFSETS = [i for i, v in enumerate(VALID) if v == 2]
CASES = json.loads((OUT / "cases.json").read_text())
FIELDS = [
    "offset",
    "value",
    "visible",
    "guard",
    "timing",
    "budget",
    "changed",
    "pc",
    "next",
    "acc",
    "expected",
    "expectedAcc",
    "finished",
    "oldEvent",
    "newEvent",
    "keysAtDrift",
    "keysAtStop",
    "delta",
]


def run(name, trials=(), exact=False, cold=False):
    case = CASES[name]
    contacts = []
    for token in case["keys"].split():
        key, _, stop = token.partition("+")
        contacts.append(f"{int(key, 16)} {int(stop or 0)}")
    header = " ".join(
        map(str, [*case["config"], len(case["tape"]) // 2, len(contacts), len(trials)])
    )
    rows = [header, *contacts, *(" ".join(map(str, (*t, 0, 0)[:4])) for t in trials)]
    data = (
        ("\n".join(rows) + "\n").encode()
        + ROM
        + VALID
        + bytes.fromhex(case["samples"] + case["tape"])
    )
    env = {k: v for k, v in os.environ.items() if not k.startswith("P7_")}
    if exact:
        env["P7_EXACT"] = "1"
    if cold:
        env["P7_COLD"] = "1"
    raw = subprocess.check_output([OUT / "runner"], input=data, timeout=900, env=env)
    if not trials:
        raw, events = raw.split(b"E\n", 1)
    lines = raw.decode().splitlines()
    steps, pc, end, nout, size, fault = map(int, lines[0].split()[1:])
    roles = {}
    tests = []
    for line in lines[1:]:
        kind, *values = line.split()
        if kind == "R":
            addr, role, first = map(int, values)
            roles[addr] = [role, first]
        else:
            assert kind == "T" and len(values) == len(FIELDS)
            tests.append(dict(zip(FIELDS, map(int, values))))
    if trials:
        assert len(tests) == len(trials)
        return tests
    if "display" in case:
        assert len(events) == nout * 2 + size
        for bit, key in enumerate(["display", "paper"]):
            stream = bytes(
                v
                for v, k in zip(events[: 2 * nout : 2], events[1 : 2 * nout : 2])
                if k == bit
            )
            assert digest(stream) == case[key], (name, key, steps)
        if case["output"]:
            assert digest(events[nout * 2 :]) == case["output"], name
        assert (end == 513) == case["success"], (name, end, pc)
    return {"steps": steps, "pc": pc, "end": end, "fault": fault, "reads": roles}


def baseline(jobs):
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        cases = dict(zip(CASES, pool.map(run, CASES)))
    reached = set().union(
        *(set(row["reads"]) for name, row in cases.items() if name != "synthetic")
    )
    print(
        "natural",
        len(reached),
        "missing",
        [hex(i) for i in OFFSETS if i not in reached],
    )
    (OUT / "baseline.json").write_text(json.dumps(cases))
    return cases


def load_base():
    base = json.loads((OUT / "baseline.json").read_text())
    for r in base.values():
        r["reads"] = {int(k): v for k, v in r["reads"].items()}
    return base


def sweep(tasks, jobs, folder, exact=False, names=None):
    base = load_base()
    folder.mkdir(parents=True, exist_ok=True)
    order = sorted(base if names is None else names, key=lambda k: base[k]["steps"])
    pending = set(tasks)
    start = time.monotonic()

    def execute(batch):
        name, variants = batch
        key = digest(
            (OUT / "runner").read_bytes()
            + ROM
            + VALID
            + json.dumps([exact, CASES[name], variants], sort_keys=True).encode()
        )
        path = folder / (name + ".json")
        if path.exists():
            cached = json.loads(path.read_text())
            if cached["key"] == key:
                return cached["rows"]
        rows = run(name, variants, exact)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"key": key, "rows": rows}))
        tmp.replace(path)
        return rows

    results = {t: [] for t in tasks}
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        while order and pending:
            batch = []
            for name in order[: min(8, len(order))]:
                variants = sorted(
                    t for t in pending if any(i in base[name]["reads"] for i in t[::2])
                )
                if variants:
                    batch.append((name, variants))
            del order[:8]
            for (name, variants), rows in zip(batch, pool.map(execute, batch)):
                for t, r in zip(variants, rows):
                    results[t].append((name, r))
                    if (
                        r["visible"]
                        or r["guard"]
                        or (exact and (r["changed"] or r["timing"] or r["budget"]))
                    ):
                        pending.discard(t)
            if batch and not os.getenv("P7_QUIET"):
                print(
                    round(time.monotonic() - start, 1),
                    len(order),
                    "cases left",
                    len(pending),
                    "pending",
                    flush=True,
                )
    return results


def bits():
    return [(addr, ROM[addr] ^ (1 << i)) for addr in OFFSETS for i in range(8)]


def outcome(row):
    if row["guard"]:
        return "guard"
    if row["visible"]:
        return "visible"
    if row["budget"]:
        return "budget"
    if row["timing"]:
        return "timing"
    if row["changed"]:
        return "internal"
    return "same"


def summarize(results):
    records = []
    for task, samples in results.items():
        witnesses = {}
        for name, row in samples:
            for flag in ["guard", "visible", "budget", "timing", "changed"]:
                if row[flag]:
                    witnesses.setdefault(flag, name)
        if samples:
            name, r = min(
                samples,
                key=lambda item: [
                    "visible",
                    "guard",
                    "budget",
                    "timing",
                    "internal",
                    "same",
                ].index(outcome(item[1])),
            )
            records.append(
                {
                    "task": task,
                    "runs": len(samples),
                    "case": name,
                    "result": outcome(r),
                    "effects": witnesses,
                    "witness": r,
                }
            )
        else:
            records.append(
                {"task": task, "runs": 0, "result": "unreached", "effects": {}}
            )
    return records


def save(name, records):
    (OUT / name).write_text(
        json.dumps(records, ensure_ascii=False, separators=(",", ":")) + "\n"
    )


def singles(jobs):
    result = summarize(sweep(bits(), jobs, OUT / "bits"))
    assert all(row["runs"] for row in result)
    save("singles.json", result)
    return result


def alternatives(records, jobs):
    addrs = sorted({r["task"][0] for r in records if r["result"] == "same"})
    changes = [(a, v) for a in addrs for v in range(256) if v != ROM[a]]
    candidates = summarize(sweep(changes, jobs, OUT / "alternatives", True))
    good = [r for r in candidates if r["result"] == "same"]
    assert {tuple(r["task"]) for r in records if r["result"] == "same"} <= {
        tuple(r["task"]) for r in good
    }
    save("replacements.json", candidates)
    return good


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage", choices=["baseline", "bits", "alternatives", "circuit"]
    )
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--address", type=lambda s: int(s, 16))
    parser.add_argument("--bit", type=int, choices=range(8))
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("jobs must be positive")
    if args.stage == "baseline":
        baseline(args.jobs)
    elif args.stage == "bits":
        if args.address is None and args.bit is None:
            singles(args.jobs)
            return
        if args.address not in OFFSETS:
            parser.error("choose a reconstructed offset in hex")
        selected = [
            t
            for t in bits()
            if t[0] == args.address
            and (args.bit is None or t[1] ^ ROM[t[0]] == 1 << args.bit)
        ]
        for row in summarize(sweep(selected, args.jobs, OUT / "focused")):
            print(json.dumps(row, indent=2))
    else:
        singles_data = json.loads((OUT / "singles.json").read_text())
        if args.stage == "alternatives":
            from .p7_crosscheck import sequence_trials

            sequence_trials(alternatives(singles_data, args.jobs), args.jobs)
        else:
            from .p7_crosscheck import circuit, cold_check

            good = [
                r
                for r in json.loads((OUT / "replacements.json").read_text())
                if r["result"] == "same"
            ]
            pairs = json.loads((OUT / "pairs.json").read_text())
            save("cold.json", cold_check(singles_data))
            circuit(singles_data, good, pairs, args.jobs)


if __name__ == "__main__":
    main()
