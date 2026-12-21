"""LPI §2.5. Retain the printed control flow independently of its repair."""

import math
import re

from . import circuit_library as circuit
from .trainer import prepare
from .trainer_cases import Case
from .trainer_catalog import entry
from .trainer_coverage import session


def euler(values):
    a, f, v, c, rho, t, target, furnace, dt, b1, b2, c1 = map(float, values)
    if (
        not all(math.isfinite(float(x)) for x in values)
        or min(a, f, v, c, rho, dt) <= 0
        or not t < target < furnace
    ):
        raise ValueError("invalid heating conditions")
    ratio = a * f * dt / (v * c * rho)
    result = []
    for step in range(1, 1001):
        time = step * dt
        if 1 + c1 * t <= 0:
            raise ValueError("nonpositive capacity")
        t += ratio * (furnace - t) * (1 + b1 * time + b2 * t**3) / (1 + c1 * t)
        if step % 20 == 0:
            result.append((time, t))
        if t >= target:
            return result + [(time, t)]
    raise ValueError("target unreachable within 1000 steps")


def verify(runs, source):
    prepare()
    circuit.FOLDER.mkdir(parents=True, exist_ok=True)
    ref = {"source": source["title"], "url": source["url"]}
    original = entry(
        "history-ingot-print",
        "Ingot · printed diagnostic",
        "0076 ERROR  NO",
        **ref,
        corrections="Printed p. 33 · Expected diagnostic. NP is initialized but NO is tested. Stop at the first unit terminator.",
    )
    heating = entry(
        "history-ingot-heat",
        "Ingot · corrected heating",
        "20 → 87.842 and 22 → 90.152",
        **ref,
        inputGuide="ALFA0 F V C0 RO T0 TK TP DLTAU B1 B2 C1. Use T0 < TK < TP and a positive step.",
        corrections="Adaptation · NO → NP and T>TK → T<TK. Synthetic inputs. The last row is always printed.",
    )
    literal = "\n".join(original["lines"])
    corrected = "\n".join(heating["lines"])
    if literal.replace("K<NO", "K<NP").replace("T>TK", "T<TK") != corrected:
        raise ValueError("unexpected transcription difference")
    original["contacts"] = original["contacts"][:-2]  # Stop before the second $ and DISPLAY.
    runs.examples.extend([original, heating])
    values = heating["inputs"]

    def run(name, src, inputs, double=False, error=None, want=None):
        keys = (
            ("<D-RUN>" if double else "")
            + "<DISPLAY>"
            + (" ".join(inputs) + " " if inputs else "")
        )
        if name == original["id"]:
            src, keys = src + "$", ""
        case = Case(name, "f", src, keys=keys)
        stream = case.stream()
        for item in runs.examples:
            if name == item["id"] and item["contacts"] != stream:
                raise ValueError("export differs from replay")
        count, _, s, p = session(case)
        rows = [
            tuple(map(float, m))
            for m in re.findall(r"TAU=\s*([\d.]+)\s+T=\s*([\d.]+)", s)
        ]
        if error:
            ok = error in s and not rows and "!0017 STOP" not in s
        else:
            want = euler(inputs) if want is None else want
            ok = (
                s.endswith("!0017 STOP\r\n")
                and "ERROR" not in s
                and len(rows) == len(want)
                and all(
                    abs(x - u) < 0.00051
                    and abs(y - v) < (0.00051 if double else 0.00151)
                    for (x, y), (u, v) in zip(rows, want)
                )
            )
        if not ok or p or (double and "!0004 D-RUN" not in s):
            raise ValueError((name, want, s[-240:]))
        if (
            runs.compare
            and not circuit.replay({"id": name, "contacts": stream}, True, count)[
                "matched"
            ]
        ):
            raise ValueError(name)
        runs.records.append(
            {
                "id": name,
                "screen": s,
                "contacts": stream,
                "retired": count,
                "reference": want,
                "observed": rows,
                "diagnostic": error,
                "circuit": runs.compare,
            }
        )

    run(original["id"], literal, [], error="!0076 ERROR  NO")
    run("counter-only", literal.replace("K<NO", "K<NP"), values, want=[(1, 10)])
    run(
        "split",
        corrected.replace("T=T0 TAU=0 K=0 NP=20", "T=T0\nTAU=0\nK=0\nNP=20"),
        values,
    )
    for double in (False, True):
        for name, changes in [
            (heating["id"], {}),
            ("half", {8: ".5"}),
            ("nonlinear", {9: ".01", 10: ".0000001", 11: ".001"}),
            ("exact", {6: "10"}),
            ("twentieth", {6: "87"}),
            ("zero-capacity", {3: "0"}),
        ]:
            inp = [changes.get(i, x) for i, x in enumerate(values)]
            run(
                name + ("-double" if double else ""),
                corrected,
                inp,
                double,
                "!0115 ERROR" if name == "zero-capacity" else None,
            )
    if runs.records[2]["observed"] != runs.records[3]["observed"] or runs.records[3][
        "observed"
    ] != [(20, 87.842), (22, 90.152)]:
        raise ValueError("baseline changed")
    if runs.records[4]["observed"][0] != (10, 64.152) or runs.records[10]["observed"][
        0
    ] != (10, 64.151):
        raise ValueError("precision changed")
    # Compare at fixed physical time, before the stopping event.
    exact = 100 * (1 - math.exp(-2))
    seq = [100 * (1 - (1 - h / 10) ** round(20 / h)) for h in (1, 0.5, 0.25)]
    if not seq[0] > seq[1] > seq[2] > exact:
        raise ValueError("Euler convergence")
    runs.records[3]["convergence"] = {
        "time": 20,
        "exact": exact,
        "euler": seq,
        "rungeCoarse": 2 * (seq[0] - seq[1]),
    }
