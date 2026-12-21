"""Combine the independent offline reports without changing the museum catalog."""

import hashlib
import json

from .literature_run import OUT, image


def read(name):
    return json.loads((OUT / (name + ".json")).read_text())


def report():
    counts = {}
    for group in (
        "cassette-grammar",
        "output-diff",
        "nord4-operator",
        "nord4-analysis",
        "rostov-bus",
    ):
        rows = read(group)["runs"]
        if not rows or not all(row["circuit"] for row in rows):
            raise ValueError(group)
        counts[group] = len(rows)
    trainer = read("trainer-defects")
    if not trainer or not all(row["circuit"]["matched"] for row in trainer):
        raise ValueError("trainer")
    counts["trainer-defects"] = len(trainer)
    stats = read("output-diff-summary")
    table = read("table4-analysis")
    result = {
        "comparisons": counts,
        "output": stats,
        "table4": table,
        "images": {
            key: hashlib.sha256(image(key)).hexdigest() for key in ["p7", "trainer"]
        },
    }
    (OUT / "deep.json").write_text(json.dumps(result, indent=2) + "\n")
    lines = [
        "# Offline literature checks",
        "",
        "Functional and circuit comparisons on 4 KiB machines. Each linked file contains the keyboard contacts and observed output.",
        "",
        "| Report | Sessions |",
        "|---|---:|",
    ]
    lines.extend(
        f"| [{name}]({name}.json) | {number} |" for name, number in counts.items()
    )
    lines.extend(
        [
            "",
            "## Guarded output",
            "",
            f"Of {sum(stats['counts'].values())} [pairs](output-pairs.tsv), {stats['counts']['match']} met the screen test. {stats['counts']['budget']} remained inconclusive at {stats['limit']} steps.",
            "Printer delimiters retained "
            + ", ".join(stats["retained"])
            + ". The production guard remains in place.",
            "",
            "## Table 4",
            "",
            "The net hypothesis misses rows "
            + ", ".join(map(str, table["misses"]))
            + ".",
            "The [shared denominator interval](table4-analysis.json) is empty. Printed mineral means total "
            + table["totals"]["printed"]
            + "%.",
            "",
            "See [interpretation and limits](../../docs/literature-deep.md) and [input hashes](deep.json).",
        ]
    )
    (OUT / "deep.md").write_text("\n".join(lines) + "\n")
    print(sum(counts.values()), "comparisons in", OUT / "deep.md")


if __name__ == "__main__":
    report()
