"""Group observed instructions by entry and address, keeping the strict run separate."""
from pathlib import Path
import json
import sys


def instructions(runs):
    for run in runs:
        captures = run["captures"]
        for index, capture in enumerate(captures):
            item = dict(capture)
            item.update(reset=run["reset"], x1_30=run["x1_30"])
            if index + 1 < len(captures):
                item["next_capture"] = captures[index + 1]["address"]
            else:
                item["boundary"] = run["stop"]
            yield item


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    modes = {"strict": "strict-map.json", "projection": "rom-map.json"}
    report = {mode: list(instructions(json.loads((directory / path).read_text())))
              for mode, path in modes.items()}
    (directory / "instruction-map.json").write_text(json.dumps(report, indent=2) + "\n")
