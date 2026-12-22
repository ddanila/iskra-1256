"""Trainer REAL multiply/divide. Separate keyboard witnesses from changed operands."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import time
from decimal import Decimal
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from . import circuit_library, console, quorum, trainer
from .trainer_cases import Case, expression
from .trainer_permute import BATCH, LIMIT, RUNNER, WIDTH, check, digest, execute_batches, native

OUT = Path("build/trainer-arithmetic")
OPS = {"mul": (0x302, "9*3"), "div": (0x334, "9/3")}
EXITS = ("result", "division by zero", "overflow", "underflow")


def program(expr, digits):
    keys = ("<D-RUN>" if digits == 12 else "") + "<DISPLAY>"
    return Case("arithmetic", "a", expression("a", expr), keys=keys).stream()


def vectors(op, digits, smoke):
    raw = subprocess.check_output(["node", "tools/trainer-arithmetic.mjs", op, str(digits),
                                   "smoke" if smoke else "full"])
    rows = {}
    for line in raw.splitlines():
        name, sample, expected, ideal = line.decode().split()
        check(name not in rows and (len(sample), len(expected), len(ideal)) == (40, 64, 20), name)
        rows[name] = bytes.fromhex(sample), bytes.fromhex(expected), bytes.fromhex(ideal)
    check(len(rows) == (221 if smoke else 79967), len(rows))
    return rows


def significant(record, digits):
    # The low workspace contains a mixture of discarded digits and remainder.
    # Only the retained digits and the next high nibble feed final rounding.
    return record[:19] + record[27:32] + record[19:27][::-1].hex()[:digits+1].encode()


def display(record):
    if record[9]:
        return EXITS[record[9]]
    magnitude = int(record[:8][::-1].hex())
    if not magnitude:
        return "0"
    scale = (record[8] & 63) - (record[8] & 64)
    sign = "-" if record[8] & 128 else ""
    return sign + format(Decimal(magnitude).scaleb(scale - 15).normalize(), "f")


def integer(n):
    mag = str(abs(n))
    header = (len(mag) - 1) | (128 if n < 0 else 0)
    return bytes.fromhex(mag.ljust(16, "0"))[::-1] + bytes([header if n else 64, 0])


def properties(op, pairs):
    counts = Counter()
    for (x, y), result in pairs.items():
        if y == 1:
            check(result == integer(x), (op, x, "identity"))
            counts["identity"] += 1
        if op == "mul":
            check(result == pairs[y, x] == integer(x * y), (op, x, y))
            counts["commutativity"] += 1
        elif y and x % y == 0:
            check(result == integer(x // y), (op, x, y))
            counts["exact division"] += 1
        if x and y:
            absolute = pairs[abs(x), abs(y)]
            check(result[:8] == absolute[:8] and result[8] == absolute[8] ^ (128 if x*y < 0 else 0)
                  and result[9] == absolute[9] == 0, (op, x, y, "sign"))
            counts["sign"] += 1
    return counts


def controls(seed, config, rows, op):
    cases = ([(1, "cold"), (2, "carry-5"), (4, "guard-5"), (5, "pair-1-1")]
             if op == "mul" else [(3, "cold"), (6, "cold"), (7, "pair-1-0")])
    for fault, name in cases:
        sample, expected, _ = rows[name]
        data, _ = native(seed, sample, config=config, fault=fault)
        check(significant(data, config[1]) != significant(expected, config[1]),
              ("missed mutation", fault))
    return [f for f, _ in cases]


def campaign(image, op, digits, args, action):
    smoke = action == "smoke"
    label = f"{op}-{digits}"
    config = OPS[op][0], digits
    keys = bytes.fromhex("".join(program(OPS[op][1], digits)))
    seed = image + bytes([len(keys)]) + keys
    identity = hashlib.sha256(seed + RUNNER.read_bytes() + f"{config}/{LIMIT}".encode()).digest()
    rows = vectors(op, digits, smoke)
    if args.case:
        sample, expected, ideal = rows[args.case]
        data, _ = native(seed, sample, config=config, out=OUT, trace=True)
        check(significant(data, digits) == significant(expected, digits),
              (args.case, data.hex(), expected.hex()))
        print(label, args.case, "observed", display(data), "model", display(expected),
              "ideal", display(ideal), "guard", data[26-digits//2] >> 4 if any(data[19:27]) else "none",
              OUT / "trace.txt")
        return
    pairs, differences, errors = {}, [], []
    guards, shifts, outcomes = Counter(), Counter(), Counter()
    samples = list(rows.items())
    chunks = [("reachable", samples[:1])]
    for i in range(1, len(samples), BATCH):
        chunks.append(("derived", samples[i:i+BATCH]))

    def inspect(part, data, stats):
        for i, (name, (sample, expected, ideal)) in enumerate(part):
            r = data[i*WIDTH:(i+1)*WIDTH]
            if significant(r, digits) != significant(expected, digits):
                errors.append(dict(id=name, input=sample.hex(), observed=r.hex(),
                                   model=expected.hex(), ideal=ideal.hex(),
                                   replay=f"python3 -m tools.trainer_arithmetic --op {op} "
                                          f"--digits {digits} --case {name}"))
                continue
            if name.startswith("pair-"):
                x, y = re.fullmatch(r"pair-(-?\d+)-(-?\d+)", name).groups()
                pairs[int(x), int(y)] = r[:10]
            outcomes[EXITS[r[9]]] += 1
            if any(r[19:27]):
                guards[r[26-digits//2] >> 4] += 1
                shifts[r[28]] += 1
            if r[:10] != ideal:
                differences.append(dict(id=name, actual=display(r), ideal=display(ideal),
                                        reason="operand rounding" if op == "mul" else "BCDSUB bit 7"))

    groups, evidence = execute_batches(seed, identity, chunks, args.jobs,
                                      not args.fresh and not smoke, inspect, config, OUT)
    if errors:
        path = OUT / f"{label}-failures.json"
        path.write_text(json.dumps(errors, indent=2))
        native(seed, rows[errors[0]["id"]][0], config=config, trace=True, out=OUT)
        raise ValueError((path, len(errors), errors[0]))
    result = dict(groups=groups, digest=evidence.hexdigest(), fixture=digest(seed),
                  properties=properties(op, pairs), guard=guards, shifts=shifts,
                  outcomes=outcomes, differences=differences)
    if action in ("smoke", "verify"):
        result["mutations"] = controls(seed, config, rows, op)
        reverse = b"".join(v[0] for _, v in reversed(samples))
        data, _ = native(seed, reverse, config=config)
        ordered = b"".join(data[i:i+WIDTH] for i in range(len(data)-WIDTH, -1, -WIDTH))
        check(digest(ordered) == result["digest"], (label, "reverse order"))
    if action == "verify":
        result["peers"] = verify_vectors(seed, config, rows, op)
    if action == "bench":
        payload = b"".join(v[0] for _, v in samples[1:])
        data, stats = native(seed, payload, config=config, bench=True)
        cold, _ = native(seed, bytes(20), config=config)
        check(digest(cold + data) == result["digest"], "benchmark drift")
        result["timing"] = dict(casesPerSecond=(len(rows)-1)/stats["elapsed"],
                                instructionsPerSecond=sum(stats["hits"].values())/stats["elapsed"],
                                coldMs=1000*stats["cold"], restoreNs=stats["restore"]*1e9)
        print(label, result["timing"])
    print(label, len(rows), "cases", len(differences), "ideal differences", result["digest"])
    return result, pairs


def verify_vectors(seed, config, rows, op):
    names = (["cold", "pair-99-99", "carry-5", "guard-4", "scale-63-1", "scale--64--1"]
             if op == "mul" else ["cold", "pair-99-64", "pair-1-0", "pair-2-3",
                                  "scale-63--1", "scale--64-1"])
    data, stats = native(seed, b"".join(rows[name][0] for name in names), config=config, trace=2)
    for i, name in enumerate(names):
        check(significant(data[i*WIDTH:(i+1)*WIDTH], config[1]) ==
              significant(rows[name][1], config[1]), name)
    # A branch row omits RAM. Compare only the successor on those rows.
    batches = {8: {}, 31: {}}
    for row, after in stats["vectors"]:
        if len(row) == 8:
            if row[1] == (row[3]+2) % 256:
                continue
            expected = {"taken": int(row[1] == after[1])}
        else:
            check(quorum.valid(row), row.hex())
            expected = dict(w1=after[2], w2=after[3])
            expected.update({f"ram{i}": value for i, value in enumerate(after[4:])})
        check(batches[len(row)].setdefault(row, expected) == expected, row.hex())
    model = quorum.restore()
    for batch in batches.values():
        outputs = quorum.execute(list(batch), model, OUT / "peers")
        for (row, expected), obs in zip(batch.items(), outputs, strict=True):
            fields = dict(quorum.observations(row, *obs))
            for key, values in fields.items():
                check(quorum.verdict(values) in ("unanimous", "two_way"), (row.hex(), key, values))
            for key, value in expected.items():
                check(fields[key] == (value,)*3, (row.hex(), key, fields[key], value))
    if op == "div":
        check(any(r[1:3] == b"\x36\x90" for r in batches[31]), "missing 99/64 biased subtraction")
    return dict(cases=names, branches=len(batches[8]), decimal=len(batches[31]))


def replays(image, operation, precision):
    examples = [
        ("mul", "9*3", "27.0000", "27.0000000000"),
        ("mul", "99*99", "9801.00", "9801.00000000"),
        ("mul", "1.0E63*10", "!0117", "!0117"),
        ("div", "9/3", "3.00000", "3.00000000000"),
        ("div", "99/64", "1.54687", "1.54687500000"),
        ("div", "2/3", "0.666667", "0.666666666667"),
        ("div", "1/0", "!0115", "!0115"),
        ("div", "0/0", "!0115", "!0115"),
        ("div", "1.0E-64/10", "!0127", "!0127"),
    ]
    matched = []
    with TemporaryDirectory(dir=OUT) as work:
        paths = [Path(work) / name for name in ("rom", "mask")]
        paths[0].write_bytes(image[:16384])
        paths[1].write_bytes(image[16384:])
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        env["ISKRA_TRAINER"] = "1"
        for index, (op, expr, normal, wide) in enumerate(examples):
            if operation and operation != op:
                continue
            for digits, answer in ((6, normal), (12, wide)):
                if precision and precision != digits:
                    continue
                case = dict(id=f"arithmetic-{index}-{digits}", contacts=program(expr, digits), ramKiB=4)
                p = subprocess.run(["build/functional/terminal", *paths], capture_output=True,
                                   input=" ".join(case["contacts"]).encode(), env=env,
                                   check=True, timeout=30)
                wait = re.search(rb"keyboard wait 0f10 after (\d+) instructions", p.stderr)
                lines = [s.strip() for s in console.display(p.stdout).splitlines()]
                expected = ([answer + " ERROR"] if answer.startswith("!")
                            else ["A=" + answer, "!0017 STOP"])
                check(wait and lines[-len(expected):] == expected, (expr, lines))
                result = circuit_library.replay(case, True, int(wait[1]), rom_image=image)
                check(result["matched"], result)
                matched.append(dict(result, expression=expr, digits=digits, answer=answer))
    return matched


def write_report(action, summary):
    lines = ["# Trainer arithmetic", "",
             "| Operator | Cases | Steps | PCs | Branch outcomes | Ideal differences |",
             "|---|---:|---:|---:|---:|---:|"]
    for name, result in summary["runs"].items():
        group = result["groups"]["derived"]
        branches = sum(mask.bit_count() for mask in group["branches"].values())
        lines.append(f"| {name} | {group['cases']} | {group['steps']} | {len(group['hits'])} "
                     f"| {branches} | {len(result['differences'])} |")
    lines += ["", "## First difference from ideal rounding per run", ""]
    for name, result in summary["runs"].items():
        if result["differences"]:
            d = result["differences"][0]
            lines.append(f"- {name} `{d['id']}` gives {d['actual']} instead of {d['ideal']} "
                         f"due to {d['reason']}.")
    lines += ["", "Derived operands only. Each run also checks a separate unmodified keyboard example.",
              "The JSON includes guards, shifts, exits, individual differences and execution digests."]
    (OUT / f"{action}.json").write_text(json.dumps(summary, indent=2) + "\n")
    if action != "smoke":
        (OUT / "report.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", default="trainer-arithmetic")
    parser.add_argument("--case")
    parser.add_argument("--digits", type=int, choices=[6, 12])
    parser.add_argument("--op", choices=OPS)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--fresh", action="store_true")
    args = parser.parse_args()
    action = args.target.removeprefix("trainer-arithmetic").lstrip("-") or "full"
    check(action in ("full", "smoke", "report", "verify", "bench"), action)
    if args.case and not (args.op and args.digits):
        parser.error("--case requires --op and --digits")
    start = time.monotonic()
    (OUT / "cache").mkdir(parents=True, exist_ok=True)
    image = trainer.upper_rom() + bytes([1])*16384
    summary = dict(rom=digest(image[:16384]), runner=digest(RUNNER.read_bytes()), runs={})
    if action == "verify" and not args.case:
        summary["circuit"] = replays(image, args.op, args.digits)
        quorum.OUT.mkdir(parents=True, exist_ok=True)
        quorum.build(OUT / "peers")
        summary["model"] = quorum.digest(quorum.restore())
    for digits in ([args.digits] if args.digits else [6, 12]):
        pairs = {}
        for op in ([args.op] if args.op else OPS):
            run = campaign(image, op, digits, args, action)
            if args.case:
                return
            summary["runs"][f"{op}-{digits}"], pairs[op] = run
        if len(pairs) == 2:
            count = 0
            for (x, y), product in pairs["mul"].items():
                if y and (x*y, y) in pairs["div"]:
                    check(product == integer(x*y) and pairs["div"][x*y, y] == integer(x),
                          ("round trip", x, y))
                    count += 1
            summary["runs"][f"div-{digits}"]["properties"]["round trips"] = count
    write_report(action, summary)
    print(f"PASS {action} in {time.monotonic()-start:.2f}s")


if __name__ == "__main__":
    main()
