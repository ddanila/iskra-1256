"""Explain the evidence at each strict stop and projected conditional."""
import csv
import json
from pathlib import Path
import sys


def dependencies(run, branches):
    key = run["reset"], run["x1_30"]
    stop = run["stop"]
    result = dict(reset=key[0], x1_30=key[1], projection_stop=stop)
    captures = run["captures"]
    paths = [b for b in branches if (int(b["reset"]), int(b["x1_30"])) == key
             and int(b["blocked_edge"]) == stop["edge"] and b["rgm"] == stop["rgm"]]
    if stop["status"] != "P4_D5_condition" or not paths:
        return result
    result.update(flag=paths[0]["flag"], conditional=captures[-1]["address"],
                  hypotheses={b["hypothesis"]: b["projected_captures"].split()[:1] for b in paths})
    result["preceding_captures"] = [c["address"] + ":" + c["byte"] for c in captures[:-1]]
    if len(captures) >= 2 and result["flag"] == "W1":
        previous = captures[-2]
        sample = previous.get("p3_projection")
        if previous["byte"] == "21" and sample and "write" in previous:
            # Raw OR. Only zero bits in M2 can depend on the old accumulator.
            result["unknown_accumulator_bits"] = [
                bit for bit in range(8)
                if not ((int(sample["known"], 16) | int(sample["m2"], 16)) >> bit & 1)]
            if len(captures) >= 3 and captures[-3]["byte"] == "24":
                result["preceding_read_candidate"] = captures[-3]
    return result


def main(root):
    strict = json.loads((root / "strict-map.json").read_text())
    projected = json.loads((root / "rom-map.json").read_text())
    with (root / "branch-report.csv").open() as stream:
        branches = list(csv.DictReader(stream))
    with (root / "sequence.csv").open() as stream:
        sequence = list(csv.DictReader(stream))
    for power, reset in zip(sequence[::2], sequence[1::2]):
        if int(power["edges"]) != int(reset["start"]) or power["inputs"] != reset["inputs"]:
            raise ValueError("discontinuous power and Reset stages")
    report = dict(strict=strict, sequence=sequence,
                  projections=[dependencies(run, branches) for run in projected])
    (root / "boot-dependencies.json").write_text(json.dumps(report, indent=2) + "\n")
    lines = ["Strict execution. Reset applied at the power stop on the same machine."]
    for row in sequence:
        lines.append("{inputs} X1:30={x1_30} {stage} +{edges} AP={ap} RgM={rgm} "
                     "calls/answers/releases={calls}/{answers}/{releases} {stop}".format(**row))
    lines.append("Projected branches only. No flag hypothesis feeds strict execution.")
    for item in report["projections"]:
        if "flag" in item:
            lines.append("{conditional} requires {flag} after ".format(**item)
                         + " ".join(item["preceding_captures"]))
            if "unknown_accumulator_bits" in item:
                lines.append(f"Unresolved accumulator bits entering OR {item['unknown_accumulator_bits']}")
    text = "\n".join(lines)
    print(text)
    (root / "boot-summary.txt").write_text(text + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
