"""Combine the seven records with the verified subset of 1256 acceptance."""

import json
from pathlib import Path
from .analog_run import ROOT
from .supplement import inventory


def matrix():
    configs = json.loads(Path("docs/configurations.json").read_text())
    requirements = {
        "015-30": ("7.4", "ДАРО", "byte stream only"),
        "015-32": ("7.6", "ИСКРА", "printer missing"),
        "015-12 (2)": ("7.7", "ГРАФ", "plotter missing"),
        "015-22": ("7.8", "КНМЛ", "connector bench only, host protocol missing"),
        "015-10": ("7.9", "АНАЛОГ", "reconstructed loopback"),
        "015-99": ("7.10", "ТАЙМЕР", "timer missing"),
    }
    installed = {name: versions for name, versions, *_ in configs["rows"]}
    assert installed["015-10"] == installed["015-11"]
    assert installed["005-36-01"] == installed["015-22"]
    return {
        str(i): [
            dict(section=section, program=name, scope=scope)
            for device, (section, name, scope) in requirements.items()
            if str(i) in installed[device]
        ]
        for i in range(1, 8)
    }


def main():
    report = {"sources": {}, "executions": matrix()}
    for row in inventory():
        kinds = report["sources"].setdefault(row["id"], {})
        kinds[row["kind"]] = kinds.get(row["kind"], 0) + 1
    for mode in ("full", "soak"):
        f = ROOT / (mode + ".json")
        report[mode] = json.loads(f.read_text()) if f.exists() else "not run"
    report["historical_acceptance"] = {
        "7.3": "processor 5 and 8 require original test media, additional execution 1 programs unresolved",
        "7.5, 7.12": "015-34 printer variants outside the configuration table",
        "8.8": "system programs 8 and 10 unavailable",
        "8.9": "voltage trials require physical hardware",
        "8.10": "restart the full trial after a failure",
    }
    ROOT.mkdir(exist_ok=True, parents=True)
    path = ROOT / "report.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(path)


if __name__ == "__main__":
    main()
