"""Generate comparable tables directly from the measured ROMs."""

import json
from statistics import geometric_mean
from .profile import OUT


def table(head, rows):
    return [
        "| " + " | ".join(map(str, row)) + " |"
        for row in (head, ["---"] * len(head), *rows)
    ] + [""]


def report(results, editor):
    winner = results["winner"]
    if editor["engine"] != winner:
        raise ValueError("revisit editor choice after benchmark change")
    rows = results["rows"]
    lines = [
        "# Iskra interpreter experiment",
        "",
        f"Core `{results['core']}`, 4 KiB RAM. Times are nominal microseconds unless marked otherwise.",
        "",
        "## Selection",
        "",
        "Each ratio divides guest time by the assembly control. Lower is faster.",
        "",
    ]
    lines += table(
        [
            "Engine",
            "Arithmetic",
            "Control",
            "Arrays",
            "Score",
            "Mean code B",
            "ROM B",
            "Circuit steps",
        ],
        [
            [
                e,
                *[
                    f"{v[k]:.2f}"
                    for k in ("arithmetic", "control", "arrays", "score", "bytes")
                ],
                v["rom"],
                results["circuit"][e]["retirements"],
            ]
            for e, v in sorted(results["scores"].items(), key=lambda x: x[1]["score"])
        ],
    )
    for title, group in [
        ("Selection inputs", rows),
        ("Fresh inputs", results["holdout"]),
    ]:
        tags = ["asm", "O2", winner, "П7", "ALGOL", "FORTRAN"]
        lines += ["## " + title, ""]
        lines += table(
            ["Case", *tags, "Code B", "Scalar B", "Ops", "Dispatch and fetch"],
            [
                [
                    key,
                    *[
                        f"{v[tag]['ticks'] / 10:.1f}" if tag in v else "—"
                        for tag in tags
                    ],
                    v[winner]["bytes"],
                    v[winner]["scalarBytes"],
                    v[winner]["operations"],
                    f"{(v[winner]['fetch'] + v[winner]['dispatch']) / v[winner]['ticks']:.1%}",
                ]
                for key, v in group.items()
            ],
        )
        for tag in tags:
            if tag == winner:
                continue
            ratios = [
                v[tag]["ticks"] / v[winner]["ticks"] for v in group.values() if tag in v
            ]
            if ratios:
                lines += [
                    f"* {tag} time / {winner} time across {len(ratios)} matched cases is {geometric_mean(ratios):.3f}×."
                ]
        lines += [""]
    lines += [
        "## Work inside the selected engine",
        "",
        "The operation counts include HALT. Other time includes operand access, computation and entry.",
        "",
    ]
    lines += table(
        ["Case", "Fetch", "Dispatch", "Other", "Most frequent operations"],
        [
            [
                key,
                *[f"{row[winner][k] / 10:.1f}" for k in ("fetch", "dispatch", "other")],
                ", ".join(
                    f"{op} × {count}"
                    for op, count in sorted(
                        row[winner]["opCounts"].items(), key=lambda x: -x[1]
                    )[:3]
                ),
            ]
            for key, row in rows.items()
        ],
    )
    lines += ["## Per operation after subtracting empty execution", ""]
    lines += table(
        ["Operation", "Engine", "Total", "Fetch", "Dispatch", "Rest", "Instructions"],
        [
            [
                op,
                e,
                *[f"{v[k] / 10:.1f}" for k in ("ticks", "fetch", "dispatch", "other")],
                f"{v['instructions']:g}",
            ]
            for op, batch in results["micro"].items()
            for e, v in batch.items()
        ],
    )
    lines += ["## Packed decimal", ""]
    tags = ["asm", "O2", winner, "П7"]
    lines += table(
        ["Operation", *tags],
        [
            [op, *[f"{v[t] / 10:.1f}" for t in tags]]
            for op, v in results["decimal"].items()
        ],
    )
    m = results["mandelbrot"]
    lines += [
        "## Mandelbrot",
        "",
        f"The two {m['bytes']}-byte strip runs together took {m['ticks'] / 1e7:.3f} s. Assembly took {m['asm'] / 1e7:.3f} s and FAST O2 took {m['native'] / 1e7:.3f} s. All 512 escape counts match.",
        "",
        "## Keyboard replay",
        "",
        f"{len(editor['keys'])} contacts, {editor['ticks'] / 1e4:.2f} ms of CPU activity including translation and display. Human delays are excluded. The independent circuit replay matched through {editor['circuit']['retirements']} instructions.",
        "",
        "\x60\x60\x60text",
        editor["screen"].strip().replace("\r", ""),
        "\x60\x60\x60",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    text = report(
        *(
            json.loads((OUT / name).read_text())
            for name in ("results.json", "editor.json")
        )
    )
    (OUT / "report.md").write_text(text)
    print(OUT / "report.md")
