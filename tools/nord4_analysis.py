"""Competing readings of 249-Ф table 4 and equations 8 and 10."""

import csv
import json
from decimal import ROUND_DOWN, ROUND_HALF_UP
from decimal import Decimal as D

from .literature_run import OUT, Runs
from .nord4 import STEP, concentration, scan, stage

TENTH = D(".1")


def table():
    with open("examples/nord4/table4.csv") as source:
        data = list(csv.DictReader(source))
    std = D(data[0]["J"])
    base = D(data[0]["background"])
    results = []
    for i, record in enumerate(data[1:], 2):
        k, n, j, b, c = (
            D(record[key]) for key in ("K", "n", "J", "background", "printed")
        )
        net = k * j / std
        gross = concentration(k, j, b, n, std, base, D(data[0]["n"]))
        results.append(
            {
                "row": i,
                "printed": c,
                "net": net,
                "gross": gross,
                "nearest": net.quantize(TENTH, ROUND_HALF_UP) == c,
                "truncated": net.quantize(TENTH, ROUND_DOWN) == c,
                "grossNearest": gross.quantize(TENTH, ROUND_HALF_UP) == c,
                "lowerExclusive": k * j / (c + D(".05")),
                "upperInclusive": k * j / (c - D(".05")),
            }
        )
    lo = max(x["lowerExclusive"] for x in results)
    hi = min(x["upperInclusive"] for x in results)
    misses = [x["row"] for x in results if not x["nearest"]]
    if misses != [5, 6, 7, 13, 15, 17] or lo < hi:
        raise ValueError((misses, lo, hi))
    # Printed summary selects row 12 alone for баритоцелестин, omits row 13.
    groups = [
        (10, 16),
        (6, 18),
        (5, 11),
        (3, 8),
        (4,),
        (14,),
        (2,),
        (7,),
        (12,),
        (15,),
        (17,),
    ]

    def total(column):
        return sum(
            (sum(results[i - 2][column] for i in g) / len(g)).quantize(
                TENTH, ROUND_HALF_UP
            )
            for g in groups
        )

    if total("printed") != D("85.3"):
        raise ValueError("mineral total")
    return {
        "rows": results,
        "misses": misses,
        "lowerExclusive": lo,
        "upperInclusive": hi,
        "groups": groups,
        "totals": {key: total(key) for key in ["printed", "net", "gross"]},
    }


def verify(compare=True):
    runs = Runs(compare)
    analysis = table()
    thresholds = []
    for rise in (29, 30, 31):
        (peak,) = scan([100, 105, 110, 115, 100 + rise, 115, 110, 105, 100])
        if (peak["printed"], peak["exceeds"]) != (rise < 30, rise > 30):
            raise ValueError(peak)
        thresholds.append(peak)
    analysis["thresholds"] = thresholds
    for name, l, m, r in [
        ("left", 15, 20, 10),
        ("right", 10, 20, 15),
        ("center", 10, 20, 10),
        ("flat", 20, 20, 20),
    ]:
        for literal in [True, False]:
            # theta, J-, Jm, J+
            if literal:
                formula = (
                    "А00+А00*(2*А02-А03-А01-(А03-А01))/((А02-А01)*(А02-А03))*(А03-А01)"
                )
                num, den = 20 * (2 * m - r - l - (r - l)) * (r - l), (m - l) * (m - r)
            else:
                formula = "А00+0.05*(А03-А01)/(2*(2*А02-А01-А03))"
                num, den = STEP * (r - l), 2 * (2 * m - l - r)
            ref = D(20) + D(num) / den if den else None
            item = stage(
                name + ("-print" if literal else "-fit"),
                "Peak",
                [20, l, m, r],
                formula,
                ref,
                "Synthetic",
            )
            s, _, _ = runs.run(item["id"], item["contacts"])
            if ref is None:
                if "OШИБKA 25\r\n" not in s:
                    raise ValueError(s)
            else:
                if "OШИБKA" in s or abs(D(s.splitlines()[-3]) - ref) > D(".000001"):
                    raise ValueError(s)
            runs.records[-1].update(reference=str(ref), formula=formula)
    runs.save("nord4-analysis")
    (OUT / "table4-analysis.json").write_text(
        json.dumps(analysis, default=str, indent=2) + "\n"
    )


if __name__ == "__main__":
    verify()
