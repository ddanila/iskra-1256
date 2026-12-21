"""Small П7 reconstructions for three independent engineering sources."""

import itertools
import json
import math
from decimal import Decimal
from pathlib import Path

from . import nord4
from .literature_run import contacts

DATA = json.loads(Path("examples/engineering.json").read_text())


def d50(edges, shares):
    """Median by linear interpolation across a supplied histogram."""
    if (
        not 2 <= len(shares) <= 15
        or len(edges) != len(shares) + 1
        or not all(math.isfinite(x) and x >= 0 for x in edges + shares)
        or any(a <= b for a, b in itertools.pairwise(edges))
        or not math.isclose(sum(shares), 100, abs_tol=1e-8)
    ):
        raise ValueError("invalid sieve histogram")
    below = 0
    for i in reversed(range(len(shares))):
        if below + shares[i] >= 50:
            return edges[i + 1] + (edges[i] - edges[i + 1]) * (50 - below) / shares[i]
        below += shares[i]
    raise ValueError("no crossing")


def passes(edges, quarry, first, second):
    initial = d50(edges, quarry)
    if quarry[0] < 3:
        raise ValueError("combine the first fractions")
    return [initial, d50(edges, first), d50(edges, second)]


def fund(runs, program):
    rows = DATA["fund"]
    body = ["А00=>А10", "1.4=>А11"]
    for i, row in enumerate(rows[1:], 1):
        body.extend(
            [
                f"А0{i}>А10ПЕРЕХ М0{i}",
                f"А0{i}=А10ПЕРЕХ М0{i}",
                f"А0{i}=>А10",
                f"{row[2]}=>А11",
                f"М0{i}",
            ]
        )
    body.append("ПЕЧАТЬ(А11,А10,)")
    costs = [r[-1] for r in rows]
    for i, values in enumerate([costs, [1] * 9, costs[:-1] + [70]]):
        best = min(range(9), key=values.__getitem__)
        program(
            runs,
            "fund" if not i else f"fund-{i}",
            "shvetsov",
            "FUND · compare nine costs",
            body,
            values,
            [rows[best][2], values[best]],
            "Table 3.9, FUND. Nine historical costs in rubles for depths 1.4–2.2 m. Returns the first minimum depth and cost. Separate from BASIC Фундамент.",
            show=i == 0,
        )


def namyv(runs, program):
    fixture = DATA["namyv"]
    edges = fixture["edges_mm"]
    # Four bins. Accumulate from the coarse end, opposite to the host calculation.
    body = ["50=>А10"]
    for i in range(4):
        body.extend(
            [
                f"А10>А0{i}ПЕРЕХ М0{i}",
                f"{edges[i]}-({edges[i]}-{edges[i + 1]})*А10/А0{i}=>А11",
                "ПЕРЕХ М09",
                f"М0{i}",
                f"А10-А0{i}=>А10",
            ]
        )
    body += ["М09", "ПЕЧАТЬ(А11,)"]
    cases = [fixture["quarry"]]
    traces = []
    for row in fixture["sections"]:
        medians = passes(edges, fixture["quarry"], row["first"], row["second"])
        traces.append({"distance": row["distance_m"], "d50": medians})
        cases.extend([row["first"], row["second"]])
    start = len(runs.records)
    for i, shares in enumerate(cases + [[50, 20, 20, 10], [3, 7, 10, 80]]):
        program(
            runs,
            "namyv" if not i else f"namyv-{i}",
            "namyv",
            "Намыв · median size",
            body,
            shares,
            [d50(edges, shares)],
            "Synthetic sieve percentages from coarse to fine. Use four positive shares totaling 100 with at least 3 in the first bin. Linear interpolation gives d50 in mm. No flow simulation.",
            show=i == 0,
        )
    runs.records[start]["sections"] = traces
    for i, shares in enumerate(cases[1:], 1):
        printed(runs, f"namyv-paper-{i}", body, shares, d50(edges, shares))


def dron(runs, program):
    # Instrument identification from fig. 2.13. Sampling from the separate ВИМС study.
    samples = nord4.synthetic([(20, 12), (37, 6)])
    log, values = nord4.acquisition(
        [(3, 1, 2, 9, Decimal(6)), (2, 1, 2, 9, Decimal("6.85"))],
        [(5, 7, samples)],
        0,
    )
    if values[1] != Decimal("0.5"):
        raise ValueError(values)
    body = [
        "А00+А01+А02+А03+А04=>А10",
        "А10+А05+А06+А07+А08-9*А09=>А11",
        "ПЕЧАТЬ(А11,)",
    ]
    for center in (20, 37):
        window = samples[center - 4 : center + 5]
        net = nord4.intensity(window, 2) - 900
        program(
            runs,
            "dron" if center == 20 else "dron-secondary",
            "sulima",
            "ДРОН-УМ1 · photon counts",
            body,
            window + [100],
            [float(net)],
            "Synthetic nine-point НОРД-4 window, then background per point. Reports net counts. Fig. 2.13 identifies the hardware only.",
            show=center == 20,
        )
        runs.records[-1].update(scan=log, ratio=float(values[1]))
        printed(runs, f"dron-paper-{center}", body, window + [100], net)


def printed(runs, name, body, inputs, want):
    lines = (
        [f"#Н=>А{i:02d}" for i in range(len(inputs))]
        + ["#СЕЛЕКТ(3,12,128)"]
        + ["#" + s for s in body]
        + ["СЧЕТ"]
    )
    screen, paper, _ = runs.run(name, contacts(lines + list(map(str, inputs))))
    if "OШИБKA" in screen or not math.isclose(
        float(paper.strip()), float(want), abs_tol=1e-6
    ):
        raise ValueError((screen[-80:], paper))
    runs.records[-1].update(reference=float(want), observed=float(paper.strip()))


def exhibits():
    from .literature_run import OUT

    rows = json.loads((OUT / "engineering.json").read_text())["runs"]
    return {
        **DATA,
        "sections": next(r["sections"] for r in rows if r["id"] == "history-namyv"),
        "nets": [r["observed"] for r in rows if r["id"].startswith("dron-paper-")],
    }


def verify(runs, program):
    fund(runs, program)
    namyv(runs, program)
    washout(runs, program)
    dron(runs, program)


def washout(runs, program):
    # §4.19 is a separate empirical method. Split <0.01 across the two smallest bins.
    coefficients = [
        (100, 350, 900, 900, 1000),
        (25, 350, 800, 1000, 1000),
        (50, 300, 900, 900, 1000),
        (0, 110, 500, 600, 900),
        (150, 500, 900, 1000, 1000),
    ]
    body = []
    for i, group in enumerate(coefficients):
        terms = "+".join(f"{c}*А0{j}" for j, c in enumerate(group) if c)
        body.append(f"({terms})/1000=>А1{i}")
    body += ["ПЕЧАТЬ(А10,А11,А12,А13,А14,)"]
    for i, shares in enumerate([[20, 10, 5, 2, 1], [0, 0, 0, 1, 1], [10, 0, 0, 0, 0]]):
        a, b, c, d, e = shares
        want = [
            0.1 * a + 0.35 * b + 0.9 * (c + d) + e,
            0.025 * a + 0.35 * b + 0.8 * c + d + e,
            0.05 * a + 0.3 * b + 0.9 * (c + d) + e,
            0.11 * b + 0.5 * c + 0.6 * d + 0.9 * e,
            0.15 * a + 0.5 * b + 0.9 * c + d + e,
        ]
        program(
            runs,
            "washout" if not i else f"washout-{i}",
            "namyv",
            "ВНИИГ · washout comparisons",
            body,
            shares,
            want,
            "§4.19, separate from the tape program. Percentages for 0.25–0.10, 0.10–0.05, 0.05–0.01, 0.01–0.005 and below 0.005 mm. Shows groups 1–5 for comparison only.",
            show=i == 0,
        )
