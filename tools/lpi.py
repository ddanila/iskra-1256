"""New classroom examples constrained by Starostin's topic list."""

from . import circuit_library as circuit
from .literature_run import SOURCES, Runs
from .trainer import prepare
from .trainer_cases import Case
from .trainer_catalog import entry, manual_programs
from .trainer_coverage import session

LESSONS = [
    ("linear", "Evaluate 12 × 3 + 4", "40.0"),
    ("branch", "Keep the larger value", "9.0"),
    ("loop", "Sum 1 through 10", "55"),
    ("physics", "Free fall after two seconds", "19.60"),
    ("table", "Table of squares", "4  16"),
    ("drawing", "Draw a triangle", "*****"),
]


def verify(compare=False):
    prepare()
    runs = Runs(compare)
    circuit.FOLDER.mkdir(parents=True, exist_ok=True)
    source = SOURCES["lpi86"]
    for key, title, value in LESSONS:
        item = entry(
            "history-" + key,
            title,
            value,
            source=source["title"],
            url=source["url"] + "#page=3",
            corrections="Reconstruction · new exercise on a documented topic. The original LPI assignments are missing.",
        )
        runs.examples.append(item)
    runs.examples.extend(
        item for item in manual_programs() if item["id"] in ("f86-root", "f86-simp")
    )
    for item in runs.examples:
        name = item["id"]
        count, _, text, _ = session(Case(name, "f", ""), keys=item["contacts"])
        result = text.partition("!0003 RUN")[2]
        expected = {
            "history-table": "1   1\r\n   2   4\r\n   3   9\r\n   4  16",
            "history-drawing": "*\r\n  ***\r\n *****",
            "f86-root": "1.41456   0.00098  11",
            "f86-simp": "0.333333   8   1",
        }.get(name, item["expected"])
        if not result.endswith(expected + "\r\n!0017 STOP\r\n") or "ERROR" in text:
            raise ValueError((name, text))
        if compare and not circuit.replay(item, True, count)["matched"]:
            raise ValueError(name)
        runs.records.append(
            {"id": name, "screen": text, "circuit": compare, "retired": count}
        )
    runs.save("lpi")
