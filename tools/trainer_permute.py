"""Reproducible trainer quotient campaigns. No synthetic results enter the ROM audit."""

import argparse
import hashlib
import json
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import circuit_library, quorum, reading_cases, trainer

OUT = Path("build/trainer-permute")
RUNNER = OUT / "runner"
FAMILIES = ("reachable", "derived", "synthetic")
LIMIT = 8192
WIDTH = 36
BATCH = 8192


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fixture():
    image = trainer.upper_rom() + bytes([1]) * 16384
    case = next(r for r in reading_cases.runs("trainer") if r["id"] == "split-high-a")
    keys = bytes.fromhex("".join(case["contacts"]))
    return case, image + bytes([len(keys)]) + keys


def vectors(smoke):
    raw = subprocess.check_output(["node", "tools/trainer-permute.mjs", "smoke" if smoke else "full"])
    rows = {}
    for line in raw.splitlines():
        name, sample, expected = line.decode().split()
        check(name not in rows and len(sample) == 40 and len(expected) == 64, name)
        rows[name] = bytes.fromhex(sample), bytes.fromhex(expected)
    check(len(rows) == (453 if smoke else 220659), len(rows))
    return rows


def native(seed, data, *, fault=0, trace=False, limit=LIMIT, bench=False, config=(), out=OUT):
    p = subprocess.run([RUNNER, str(fault), str(int(trace)), str(limit), str(int(bench)), *map(str, config)],
                       input=seed + data, capture_output=True, timeout=60, check=False)
    check(p.returncode == 0 and len(p.stdout) * 20 == len(data) * WIDTH, p.stderr[-500:])
    stats = dict(hits={}, branches={})
    for line in p.stderr.decode().splitlines():
        key, *args = line.split()
        if key == "pc":
            pc, hits, mask = args
            stats["hits"][pc] = int(hits)
            if int(mask):
                stats["branches"][pc] = int(mask)
        elif key == "cold":
            stats.update(cold=float(args[0]), retired=int(args[1]))
        elif key in ("restore", "elapsed"):
            stats[key] = float(args[0])
    if trace:
        stats["vectors"] = [tuple(map(bytes.fromhex, line.split()[1:]))
                            for line in p.stderr.decode().splitlines()
                            if line.startswith("vector ")]
        if trace == 1:
            (out / "trace.txt").write_bytes(p.stderr)
    return p.stdout, stats


def failures(rows, data):
    for i, (name, (sample, expected)) in enumerate(rows):
        actual = data[i * WIDTH:i * WIDTH + 32]
        if expected != actual:
            yield dict(id=name, input=sample.hex(), expected=expected.hex(), actual=actual.hex(),
                       replay=f"python3 -m tools.trainer_permute --case {name}")


def batch(seed, identity, rows, resume, config=(), out=OUT):
    payload = b"".join(v[0] for _, v in rows)
    # Cache the native measurement. Always recompare with the current oracle.
    path = out / "cache" / digest(identity + payload)
    if resume and path.exists():
        with path.open("rb") as f:
            stats = json.loads(f.readline())
            data = f.read()
        check(digest(data) == stats["sha256"] and len(data) == WIDTH * len(rows), path)
    else:
        data, stats = native(seed, payload, config=config)
        stats["sha256"] = digest(data)
        if resume and not any(data[31::WIDTH]):
            with NamedTemporaryFile(dir=path.parent, delete=False) as f:
                f.write(json.dumps(stats).encode() + b"\n" + data)
            Path(f.name).replace(path)
    return data, stats


def execute_batches(seed, identity, chunks, jobs, resume, inspect, config=(), out=OUT):
    """Reduce concurrent batches in input order for deterministic digests."""
    results = {i: dict(cases=0, steps=0, hits=Counter(), branches={}) for i, _ in chunks}
    evidence = hashlib.sha256()

    with ThreadPoolExecutor(jobs) as pool:
        tasks = [pool.submit(batch, seed, identity, part, resume, config, out) for _, part in chunks]
        for (i, part), task in zip(chunks, tasks, strict=True):
            data, stats = task.result()
            inspect(part, data, stats)
            result = results[i]
            result["cases"] += len(part)
            result["hits"].update(stats["hits"])
            for pc, bits in stats["branches"].items():
                result["branches"][pc] = result["branches"].get(pc, 0) | bits
            total = sum(int.from_bytes(data[j:j+4], "little") for j in range(32, len(data), WIDTH))
            check(total == sum(stats["hits"].values()), stats)
            result["steps"] += total
            evidence.update(data)
    return results, evidence


def campaign(seed, rows, jobs, resume):
    identity = hashlib.sha256(seed + RUNNER.read_bytes() + str(LIMIT).encode()).digest()
    groups = [[] for _ in FAMILIES]
    for name, pair in rows.items():
        groups[pair[0][0]].append((name, pair))
    chunks = [(i, group[j:j+BATCH]) for i, group in enumerate(groups)
              for j in range(0, len(group), BATCH)]
    bad = []

    def inspect(part, data, stats):
        bad.extend(failures(part, data))

    by_family, evidence = execute_batches(seed, identity, chunks, jobs, resume, inspect)
    results = {name: by_family[i] for i, name in enumerate(FAMILIES)}
    failures_path = OUT / ("failures-" + identity.hex()[:16] + ".json")
    if bad:
        failures_path.write_text(json.dumps(bad, indent=2))
        sample = rows[bad[0]["id"]][0]
        native(seed, sample, trace=True)
        raise ValueError((failures_path, len(bad), bad[0]))
    for family, result in results.items():
        synthetic = family == "synthetic"
        check(result["branches"]["06C9"] == (3 if synthetic else 2), family)
        for pc in ("06CB", "06CC", "06CE", "06D0", "06D1"):
            check(result["hits"][pc] == (240 if synthetic else 0), (family, pc))
    return dict(rom=digest(seed[:16384]), fixture=digest(seed), runner=digest(RUNNER.read_bytes()),
                results=evidence.hexdigest(), groups=results)


def self_test(seed, rows):
    items = list(rows.items())
    data, stats = native(seed, b"".join(v[0] for _, v in items))
    check(not any(failures(items, data)), "baseline")
    reverse, _ = native(seed, b"".join(v[0] for _, v in reversed(items)))
    check(data == b"".join(reverse[i:i+WIDTH] for i in range(len(data)-WIDTH, -1, -WIDTH)),
          "case order changed results")
    one = [("selector-1", rows["selector-1"])]
    for fault in (1, 2, 3):
        changed, _ = native(seed, one[0][1][0], fault=fault)
        check(any(failures(one, changed)), f"undetected fault {fault}")
    short, _ = native(seed, one[0][1][0], limit=1)
    check(short[31] == 1 and any(failures(one, short)), "budget not enforced")
    return stats["retired"]


def peers(rows):
    folder = OUT / "peers"
    quorum.OUT.mkdir(parents=True, exist_ok=True)
    model = quorum.restore()
    quorum.build(folder)
    subtract, branch = [], []
    for mode in range(256):
        acc, flags, dest = rows[f"selector-{mode}"][1][28:31]
        w1, w2 = flags & 1, flags >> 1
        subtract.append((bytes([1, 0x53, 0, 0xc8, 0, 0, 0, 0, 0, 0, 0, mode, 4]),
                         dict(acc=acc, w1=w1, w2=w2, address_low=27)))
        branch.append((bytes([0x2e, 0xdb, 6, 0xc9, acc, w1, w2, 0]), dict(taken=int(dest == 0xdb))))
    for cases in (subtract, branch):
        outputs = quorum.execute([row for row, _ in cases], model, folder)
        for (row, expected), obs in zip(cases, outputs, strict=True):
            fields = dict(quorum.observations(row, *obs))
            for key, values in fields.items():
                check(quorum.verdict(values) in ("unanimous", "two_way"), (row.hex(), key, values))
            for key, value in expected.items():
                check(fields[key] == (value,) * 3, (row.hex(), key, fields[key], value))
    return dict(model=quorum.digest(model), cases=len(subtract) + len(branch))


def benchmark(seed, rows):
    payload = b"".join(v[0] for v in rows.values() if v[0][0] == 1)
    data, stats = native(seed, payload, bench=True)
    derived = [(name, v) for name, v in rows.items() if v[0][0] == 1]
    check(not any(failures(derived, data)), "timed corpus disagrees with reference")
    count = len(data) // WIDTH
    rate = count / stats["elapsed"]
    baseline, timing = native(seed, rows["split-high-a"][0] * 10000)
    check(baseline[:32] == rows["split-high-a"][1] and baseline == baseline[:WIDTH] * 10000, "unstable timing corpus")
    return dict(derivedCases=count, casesPerSecond=rate,
                instructionsPerSecond=sum(stats["hits"].values()) / stats["elapsed"],
                restoreNs=stats["restore"] * 1e9, coldSessionMs=stats["cold"] * 1000,
                restoredSplitUs=timing["elapsed"] * 100,
                coldSessionToSplitRatio=stats["cold"] * 10000 / timing["elapsed"])


def report(summary):
    lines = ["# Trainer quotient campaign", "", "Result SHA-256 `" + summary["results"] + "`", "",
             "| Evidence | Cases | Steps | Distinct PCs | Branch outcomes |",
             "|---|---:|---:|---:|---:|"]
    for name, group in summary["groups"].items():
        outcomes = sum(v.bit_count() for v in group["branches"].values())
        lines.append(f"| {name} | {group['cases']} | {group['steps']} | {len(group['hits'])} | {outcomes} |")
    lines += ["", "Only synthetic selectors reach $06CB. This report is separate from the ROM audit."]
    (OUT / "report.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", default="trainer-permute")
    parser.add_argument("--case")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--fresh", action="store_true")
    args = parser.parse_args()
    action = args.target.removeprefix("trainer-permute").lstrip("-") or "full"
    check(action in ("full", "smoke", "report", "verify", "bench"), action)
    start = time.monotonic()
    (OUT / "cache").mkdir(parents=True, exist_ok=True)
    case, seed = fixture()
    rows = vectors(action == "smoke")
    if args.case:
        one = [(args.case, rows[args.case])]
        data, _stats = native(seed, one[0][1][0], trace=True)
        print(data.hex(), OUT / "trace.txt")
        check(not any(failures(one, data)), list(failures(one, data)))
        return
    if action == "bench":
        result = benchmark(seed, rows)
        print(json.dumps(result, indent=2))
    else:
        result = campaign(seed, rows, args.jobs, action != "smoke" and not args.fresh)
        if action == "smoke":
            check(result == campaign(seed, rows, 1, False), "batch scheduling changed results")
        if action in ("smoke", "verify"):
            small = rows if action == "smoke" else vectors(True)
            retired = self_test(seed, small)
            if action == "verify":
                result["circuit"] = circuit_library.replay(case, True, retired, rom_image=seed[:32768])
                check(result["circuit"]["matched"], result["circuit"])
                result["peers"] = peers(rows)
        if action in ("report", "verify", "full"):
            report(result)
        print(f"PASS {len(rows)} cases {result['results']} in {time.monotonic()-start:.2f}s")
    (OUT / (action + ".json")).write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
