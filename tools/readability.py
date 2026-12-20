"""Summarize firmware-reader evidence by image and trainer ROM."""

import argparse
import csv
import json
from pathlib import Path

from .assembler import bounded_starts


def load(image):
    folder = Path("build/semantic")
    audit = json.loads(Path(f"build/firmware-audit/{image}.json").read_text())
    data = json.loads((folder / f"{image}.json").read_text())
    reader = data["reader"]
    if data["research"] != audit["revision"] or reader["runs"] != audit["runs"]:
        raise ValueError(f"{image} source and audit differ")
    with (folder / image / "naming.csv").open() as stream:
        flagged = [
            int(row["pc"], 16) for row in csv.DictReader(stream) if row["review_flags"]
        ]
    if len(flagged) != data["review"]["naming"]["flagged"]:
        raise ValueError(f"{image} stale naming review")
    declared = set(map(int, reader["lines"]))
    retired = set(map(int, audit["hits"]))
    unknown = {
        pc
        for lo, hi, kind, *_ in data["regions"]
        if kind == "unknown"
        for pc in range(lo, hi + 1)
    }
    if retired - declared or unknown & retired:
        raise ValueError(f"{image} retired instruction outside declared code")
    bounded = {
        i: dict(name=meta["session"], **meta["prefix"])
        for i, meta in enumerate(data["paths"])
        if "prefix" in meta
    }
    if list(bounded.values()) != audit.get("prefixes", []) or any(
        entry["name"] in audit["runs"] for entry in bounded.values()
    ):
        raise ValueError(f"{image} mixed completed and bounded recordings")
    if reader["prefixSteps"] != sum(entry["end"] for entry in bounded.values()):
        raise ValueError(f"{image} stale bounded step total")
    extra = set()
    for pc, events in reader["prefixes"].items():
        address = int(pc)
        for path, step, role in events:
            if path not in bounded or not 1 <= step <= bounded[path]["end"]:
                raise ValueError(f"{image} invalid bounded step at {address:04X}")
            if role == "instruction":
                extra.add(address)
            elif role not in ("reader", "table", "operand", "outcome"):
                raise ValueError(f"{image} invalid bounded role at {address:04X}")
    other_exits = set()
    for pc, witnesses in reader["prefixOutcomes"].items():
        line = reader["lines"][pc]
        for path, step, writer, bit in witnesses:
            dest = line["taken" if bit != (line["op"] == "!W1") else "fall"]
            if (
                path not in bounded or not 1 <= step <= bounded[path]["end"]
                or not any(p == path and role == "outcome" for p, _, role in reader["prefixes"][pc])
                or dest in audit["edges"].get(pc, [])
                or writer != 16384 and "tests" not in reader["lines"][str(writer)]
                or bit not in (0, 1)
            ):
                raise ValueError(f"{image} invalid bounded exit at {int(pc):04X}")
        if witnesses and "one successor" in audit["issues"].get(pc, []):
            other_exits.add(int(pc))
    if extra != set(map(int, bounded_starts(image))) or extra - declared or extra & (unknown | retired):
        raise ValueError(f"{image} misclassified bounded instruction")
    for pc, condition in reader["conditions"].items():
        if (
            "one successor" not in audit["issues"].get(pc, [])
            or audit["edges"][pc] != [condition["dest"]]
            or [e[:2] for e in reader["flags"][pc]]
            != [[condition["writer"], condition["bit"]]]
        ):
            raise ValueError(f"{image} conflicting caller condition at {int(pc):04X}")
    return {
        "source": data["research"],
        "sessions": len(audit["runs"]),
        "paths": len(data["paths"]) - len(bounded),
        "bounded": len(bounded),
        "prefix_steps": reader["prefixSteps"],
        "extra": extra,
        "other_exits": other_exits,
        "steps": reader["total"],
        "declared": declared,
        "retired": retired,
        "baseline": audit["baseline"],
        "roles": audit["roles"],
        "bytes": [pc for pc, bits in enumerate(audit["roles"]) if bits != "0"],
        "unknown": unknown,
        "flags": set(map(int, reader["flags"])),
        "arguments": set(map(int, reader["conditions"])),
        "conditions": {
            int(pc) for pc, line in reader["lines"].items() if "taken" in line
        },
        "one": [
            int(pc)
            for pc, issues in audit["issues"].items()
            if "one successor" in issues
        ],
        "names": flagged,
        "contracts": [
            int(pc) for pc, rec in data["records"].items() if rec.get("contract")
        ],
        "samples": set(map(int, reader["samples"])),
        "segments": set(map(int, reader["segments"])),
    }


def counts(data, lo=0, hi=16384):
    def count(key):
        return sum(lo <= pc < hi for pc in data[key])

    declared, retired = count("declared"), count("retired")
    return {
        "Retired / declared instruction starts": f"{retired:,} / {declared:,}",
        "Instruction coverage": f"{retired / declared:.2%}",
        "Declared starts absent from completed sessions": f"{declared - retired:,}",
        "Of these, executed in bounded recordings": f"{count('extra'):,}",
        "Byte coverage": f"{count('bytes') / (hi - lo):.2%}",
        "Unclassified bytes": f"{count('unknown'):,}",
        "Conditional sites never visited": f"{count('conditions') - count('flags'):,}",
        "Visited decisions missing a distinct second successor": f"{count('one'):,}",
        "Of these, with checked caller conditions": f"{count('arguments'):,}",
        "Names flagged for review": f"{count('names'):,}",
        "Handwritten routine contracts": f"{count('contracts'):,}",
    }


def coverage(roles):
    seen = len(roles) - roles.count("0")
    return {
        "Instruction starts": f"{sum(bool(int(bits) & 1) for bits in roles):,}",
        "Operand bytes": f"{sum(bool(int(bits) & 2) for bits in roles):,}",
        "Table bytes": f"{sum(bool(int(bits) & 4) for bits in roles):,}",
        "Distinct bytes": f"{seen:,}",
        "Unseen bytes": f"{len(roles) - seen:,}",
        "Byte coverage": f"{seen / len(roles):.2%}",
    }


def checkpoint(data):
    return {
        "Audit sessions": f"{data['sessions']:,}",
        "Completed step recordings": f"{data['paths']:,}",
        "Steps in completed recordings": f"{data['steps']:,}",
        "Separate bounded recordings": f"{data['bounded']:,}",
        "Steps in bounded recordings": f"{data['prefix_steps']:,}",
        "Starts seen only in bounded recordings": f"{len(data['extra']):,}",
        "Named entries": f"{len(data['segments']):,}",
        "Declared instruction starts in source and stock listing": f"{len(data['declared']):,}",
        "Distinct instructions retired in the audit": f"{len(data['retired']):,}",
        "Retired starts still represented as raw bytes": f"{len(data['retired'] - data['declared']):,}",
        "Conditional sites with recorded flag writers": f"{len(data['flags']):,}",
        "Conditional sites with no recorded visit": f"{len(data['conditions'] - data['flags']):,}",
        "Visited decisions missing a second successor in completed sessions": f"{len(data['one']):,}",
        "Of these, with a second exit in bounded recordings": f"{len(data['other_exits']):,}",
        "Of these, with checked caller conditions": f"{len(data['arguments']):,}",
        "Entries with a recorded example through return": f"{len(data['samples']):,}",
        "Unclassified bytes": f"{len(data['unknown']):,}",
    }


def rows(*columns):
    return "\n".join(
        "| " + " | ".join([key, *(col[key] for col in columns)]) + " |"
        for key in columns[0]
    )


def report():
    p7, trainer = map(load, ("p7", "trainer"))
    if p7["source"] != trainer["source"]:
        raise ValueError("Mixed source revisions")
    maps = [
        coverage(data[key]) for data in (p7, trainer) for key in ("baseline", "roles")
    ]
    return f"""# Firmware readability

Research revision `{p7["source"]}`

| Evidence | П7 | Trainer |
|---|---:|---:|
{rows(checkpoint(p7), checkpoint(trainer))}

## Byte roles

A byte can have several roles. Coverage counts it once. Bounded recordings
are checked separately and do not contribute to any coverage percentage.
Caller conditions explain a missing outcome under the stated assumptions.
They add no instruction, visit or branch to the audit.

| Evidence | П7 baseline | П7 audit | Trainer baseline | Trainer audit |
|---|---:|---:|---:|---:|
{rows(*maps)}

## Trainer by ROM

| Evidence | П10 ($0000–$1FFF) | П9 ($2000–$3FFF) | Combined |
|---|---:|---:|---:|
{rows(counts(trainer, 0, 8192), counts(trainer, 8192), counts(trainer))}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="reject a stale report")
    parser.add_argument("--output", type=Path, help="write the report to this file")
    args = parser.parse_args()
    result = report()
    if args.check:
        path = args.output or Path("build/semantic/readability.md")
        if not path.is_file() or path.read_text() != result:
            raise SystemExit(f"Missing or stale {path}. Run make firmware-reader.")
    elif args.output:
        args.output.write_text(result)
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
