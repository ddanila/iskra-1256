"""Enumerate single-byte overlays, retaining the workload behind every exclusion."""

import argparse
from collections import Counter, defaultdict
import json
import random

from . import p7_audit as audit
from . import p7_crosscheck as check
from .evidence import stamp

OUT = audit.OUT.parent / "confidence"


def constraint(rows):
    if not rows or any(r["result"] == "unreached" for r in rows):
        return "insufficient"
    if any(r["result"] == "same" for r in rows):
        return "ambiguous"
    if len(rows) != 255 or any(r["result"] == "budget" for r in rows):
        return "inconclusive"
    return "unique under sampled-state checks"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("smoke", "search", "verify", "report"))
    parser.add_argument("--address", type=lambda s: int(s, 16), choices=None)
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--seed", type=int, default=1256)
    parser.add_argument(
        "--budget",
        type=int,
        default=0,
        help="workloads selected per address and pooled, zero for all",
    )
    args = parser.parse_args()
    if args.jobs <= 0 or args.budget < 0:
        parser.error("invalid jobs or budget")
    if args.stage == "smoke":
        args.address = 0x225A
    if args.address is not None and args.address not in audit.OFFSETS:
        parser.error("expected a reconstructed П7 address")
    sites = audit.OFFSETS if args.address is None else [args.address]
    base = audit.load_base()
    by_address = defaultdict(dict)
    guards = defaultdict(list)
    for name, b in base.items():
        for addr, (role, _) in b["reads"].items():
            by_address[addr][name] = "".join(
                c for i, c in enumerate("IOT") if role & (1 << i)
            )
        if b["end"] == 0x303:
            guards[b["fault"]].append(name)
    names = sorted(base)
    if args.budget:
        rng = random.Random(args.seed)
        chosen = set()
        for addr in sites:
            pool = sorted(by_address[addr])
            chosen.update(rng.sample(pool, min(args.budget, len(pool))))
        names = sorted(chosen)
    tasks = [(a, v) for a in sites for v in range(256) if v != audit.ROM[a]]
    folder = OUT / ("full" if args.address is None else f"{args.address:04x}")
    if args.budget:
        folder = folder / f"{args.seed}-{args.budget}"
    rows = audit.summarize(audit.sweep(tasks, args.jobs, folder, True, names))
    grouped = defaultdict(list)
    for r in rows:
        grouped[r["task"][0]].append(r)
    if args.stage == "smoke" and not args.budget:
        if not any(r["result"] == "same" for r in rows) or not any(
            r["result"] == "internal" for r in rows
        ):
            raise ValueError("lost ANDI control at 225A")
    checks = []
    if args.stage in ("verify", "report"):
        good = [r for r in rows if r["result"] == "same"]
        sampled = [r for r in rows if r["result"] not in ("unreached", "budget")]
        checks = check.circuit(sampled, good, [], args.jobs, audit=False)
        for c in checks:
            if c["status"] != "match":
                print("overlay discrepancy", c, flush=True)
                if c["case"] != "synthetic" or tuple(c["task"]) not in {
                    (0x21F8, 0x2C),
                    (0x21F8, 0),
                }:
                    raise ValueError(c)
    addresses = []
    for a, kind in enumerate(audit.VALID):
        item = {
            "address": f"{a:04X}",
            "origin": ["unknown", "dump", "reconstructed"][kind],
        }
        if kind:
            item["value"] = audit.ROM[a]
        if kind == 2:
            variants = grouped[a]
            item.update(
                constraint=constraint(variants),
                readers=by_address[a],
                outcomes=Counter(r["result"] for r in variants),
                survivors=[r["task"][1] for r in variants if r["result"] == "same"],
            )
        elif not kind:
            item.update(
                constraint="observed guard" if guards[a] else "no observed access",
                guards=guards[a],
            )
        addresses.append(item)
    report = dict(
        addresses=addresses, checks=checks, workloads=names, options=vars(args)
    )
    result = folder / (args.stage + ".json")
    result.write_text(json.dumps(report, ensure_ascii=False) + "\n")
    (folder / "trials.json").write_text(json.dumps(rows) + "\n")
    command = "p7-confidence-" + args.stage
    if args.address is not None:
        command += f" ADDRESS={args.address:04X}"
    stamp(
        result,
        command + f" CONFIDENCE_BUDGET={args.budget} CONFIDENCE_SEED={args.seed}",
        vars(args),
    )
    counts = Counter(r.get("constraint", r["origin"]) for r in addresses)
    lines = [
        "# П7 single-byte overlays",
        "",
        "Only the selected workloads and sampled machine states constrain the alternatives.",
        "I, O and T indicate instruction, operand and lookup reads. Circuit checks use selected witnesses.",
        "",
        *(f"- {k} — {v}" for k, v in sorted(counts.items())),
        "",
        "Address | Constraint | Alternative values",
        "---|---|---",
    ]
    for c in checks:
        if c["status"] != "match":
            lines.insert(
                4,
                f"Overlay mismatch at {c['task'][0]:04X} with {c['task'][1]:02X} in {c['case']} — {c.get('difference')}",
            )
    for row in addresses:
        if row["origin"] != "dump":
            values = " ".join(f"{v:02X}" for v in row.get("survivors", []))
            lines.append(f"{row['address']} | {row['constraint']} | {values}")
    result.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print(result, counts)


if __name__ == "__main__":
    main()
