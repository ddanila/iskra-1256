"""Reproduce the two tables in firmware/readability-goal.md after firmware-reader."""

import argparse
import csv
import json
from pathlib import Path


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
    return {
        "source": data["research"],
        "sessions": len(audit["runs"]),
        "paths": len(data["paths"]),
        "steps": reader["total"],
        "declared": declared,
        "retired": retired,
        "bytes": [pc for pc, bits in enumerate(audit["roles"]) if bits != "0"],
        "unknown": unknown,
        "flags": set(map(int, reader["flags"])),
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
        "Declared starts never executed": f"{declared - retired:,}",
        "Byte coverage": f"{count('bytes') / (hi - lo):.2%}",
        "Unclassified bytes": f"{count('unknown'):,}",
        "Conditional sites never visited": f"{count('conditions') - count('flags'):,}",
        "Visited decisions missing a distinct second successor": f"{count('one'):,}",
        "Names flagged for review": f"{count('names'):,}",
        "Handwritten routine contracts": f"{count('contracts'):,}",
    }


def checkpoint(data):
    return {
        "Declared instruction starts in source and stock listing": f"{len(data['declared']):,}",
        "Distinct instructions retired in the audit": f"{len(data['retired']):,}",
        "Retired starts still represented as raw bytes": f"{len(data['retired'] - data['declared']):,}",
        "Conditional sites with recorded flag writers": f"{len(data['flags']):,}",
        "Conditional sites with no recorded visit": f"{len(data['conditions'] - data['flags']):,}",
        "Visited decisions missing a distinct second successor": f"{len(data['one']):,}",
        "Entries with a recorded example through return": f"{len(data['samples']):,}",
        "Unclassified bytes": f"{len(data['unknown']):,}",
    }


def rows(*columns):
    return "\n".join(
        "| " + " | ".join([key, *(col[key] for col in columns)]) + " |"
        for key in columns[0]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="reject stale goal tables")
    args = parser.parse_args()
    p7, trainer = map(load, ("p7", "trainer"))
    if p7["source"] != trainer["source"]:
        raise ValueError("Mixed source revisions")
    tables = [
        rows(counts(trainer, 0, 8192), counts(trainer, 8192), counts(trainer)),
        rows(checkpoint(p7), checkpoint(trainer)),
    ]
    print(*tables, sep="\n\n")
    for image, data in zip(("П7", "Trainer"), (p7, trainer)):
        print(
            image,
            data["source"][:7],
            data["sessions"],
            "sessions,",
            data["paths"],
            "recordings,",
            f"{data['steps']:,} steps,",
            len(data["segments"]),
            "named entries",
        )
    if args.check:
        goal = Path("firmware/readability-goal.md").read_text()
        if not all(table in goal for table in tables):
            raise SystemExit("Readability goal tables differ from this build")


if __name__ == "__main__":
    main()
