"""Finite translator controls. Sverdlov gives no specific reproducer."""

import json
import math

from . import circuit_library as circuit
from .literature_run import OUT
from .trainer import prepare
from .trainer_cases import Case, expression, fortran
from .trainer_coverage import session
from .trainer_manual import STOP, probes, verify


def search(compare=True):
    prepare()
    circuit.FOLDER.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []

    def pair(name, lang, source, expected, kind="numeric"):
        for double in (False, True):
            label = name + "-" + lang + ("-double" if double else "-single")
            case = Case(
                label, lang, source, keys="<D-RUN><DISPLAY>" if double else "<DISPLAY>"
            )
            count, _, s, p = session(case)
            row = {
                "id": label,
                "source": source,
                "contacts": case.stream(),
                "output": s,
                "paper": p,
                "kind": kind,
                "retired": count,
                "reference": expected,
            }
            if kind == "diagnostic":
                if expected not in s or STOP in s:
                    raise ValueError(row)
            else:
                if not s.endswith(STOP) or ("!0004 D-RUN" in s) != double or p:
                    raise ValueError(row)
                value = float(
                    s.removesuffix(STOP).strip().splitlines()[-1].split("=")[-1]
                )
                target = (
                    expected[int(double)] if isinstance(expected, list) else expected
                )
                if not math.isclose(
                    value, target, rel_tol=0 if kind == "format" else 0.000006
                ):
                    raise ValueError(row)
                row["value"] = value
            if compare:
                row["circuit"] = circuit.replay(row, True, count)
            rows.append(row)

    for name, formula, value in [
        ("power", "2.**3**2", 64),
        ("left", "(2.**3)**2", 64),
        ("right", "2.**(3**2)", 512),
        ("sign", "-2.**2", -4),
        ("negative", "(-2.)**2", 4),
        ("reciprocal", "2.**(-2)", 0.25),
        ("small", "1.0E-30", 1e-30),
        ("large", "1.0E30", 1e30),
        ("argument", "48.-3./9.", 48 - 1 / 3),
        ("sine", "SIN(48.-3./9.)", [-0.516544, math.sin(48 - 1 / 3)]),
    ]:
        for lang in "fa":
            pair(
                name,
                lang,
                expression(lang, formula),
                value,
                "precision" if name == "sine" else "numeric",
            )
    for digit in [4, 5, 6]:
        pair(
            "rounded-" + str(digit),
            "f",
            fortran("A=789.601" + str(digit), "F8.3"),
            [789.601, 789.602 if digit >= 5 else 789.601],
            "format",
        )
    for name, step in [("literal", "-2"), ("variable", "K")]:
        init = "K=-2\n" if step == "K" else ""
        pair(
            "descending-" + name,
            "f",
            fortran(init + f"A=0.\nDO1I=5,1,{step}\n1A=A+I"),
            "!0025 ERROR",
            "diagnostic",
        )
    for label, source in [
        ("bad-format", fortran("A=2.", "X0.2")),
        ("missing-write-label", fortran("A=2.").replace("7,1", "7,9")),
        ("missing-read-label", fortran("READ(7,3)A\n2FORMAT(F4.1)")),
    ]:
        pair(label, "f", source, "!0025 ERROR", "diagnostic")
    catalog = {p.name: p for p in probes()}
    for key in (
        "branch-5",
        "branch-8",
        "branch-11",
        "stride",
        "rank-7",
        "rank-8",
        "common",
        "sam",
        "read-1",
        "format-1",
        "write-4",
        "write-4-double",
        "edit",
        "correct",
    ):
        result = verify(catalog[key], compare)
        if "error" in result:
            raise ValueError(result)
        rows.append(result)
    if compare and not all(row["circuit"]["matched"] for row in rows):
        raise ValueError("trainer divergence")
    (OUT / "trainer-defects.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    )
    print(len(rows), "trainer controls")


if __name__ == "__main__":
    search()
