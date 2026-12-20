"""Bind the manual pin transcription to local drawing revisions."""

import csv
import hashlib
import json
from pathlib import Path

SHEETS = {
    "P2": "П2 */Ревизия 1/3.055.147 *.jpg",
    "BP": "Бэкплейн/5.282.351 * (Лист 1).jpg",
    "P3": "П3 */3.093.356 *.jpg",
    "P4a": "П4 */3.093.357 * (1).jpg",
    "P4b": "П4 */3.093.357 * (2).jpg",
    "P5a": "П5 */3.093.358 * (1).jpg",
    "P5b": "П5 */3.093.358 * (2).jpg",
}


def main():
    sheets = {}
    for name, pattern in SHEETS.items():
        (path,) = Path("third_party/schematics").glob(pattern)
        sheets[name] = {
            "path": str(path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    with Path("docs/decimal-pins.csv").open() as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        if (
            None in row
            or not all(row.values())
            or row["sheet"] not in sheets
            or row["evidence"] not in {"trial", "partial", "drawn"}
        ):
            raise ValueError(row)
    for signal, route in {
        "terminal": ["P2", "BP", "P5a"],
        "feedback": ["P5b", "P5b", "BP", "P3"],
        "correction": ["P4a", "P4b", "BP", "P3"],
        "adjustment": ["P3"],
        "clock": ["BP", "P3"],
        "clear1": ["BP", "P3"],
        "clear2": ["P3"],
    }.items():
        if [
            r["sheet"]
            for r in rows
            if r["signal"] == signal and r["evidence"] != "trial"
        ] != route:
            raise ValueError(signal)
    out = Path("build/trainer-rtl/decimal-nets.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps({"drawings": sheets, "pins": rows}, indent=2, ensure_ascii=False)
        + "\n"
    )


if __name__ == "__main__":
    main()
