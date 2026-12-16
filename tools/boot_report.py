"""Summarize actual latch events. No speculative sequential decoding."""
from collections import Counter
import json
from pathlib import Path
import sys


def report(runs):
    lines = []
    coverage = []
    for run in runs:
        entry = "reset" if run["reset"] else "power"
        lines.append(f"{entry} X1:30={run['x1_30']}")
        visits = Counter()
        values = set()
        for c in run["captures"]:
            visits[c["address"]] += 1
            values.add(c["byte"])
            operand = c.get("operand")
            line = f"  {c['edge']:8}  {c['address']}  {c['byte']}"
            if operand:
                line += f"  bus[{operand['address']}]={operand['byte']}"
            if "p3_projection" in c:
                d = c["p3_projection"]
                f, known = int(d["f"], 16), int(d["known"], 16)
                bits = "".join(str((f >> b) & 1) if known >> b & 1 else "?"
                               for b in reversed(range(8)))
                line += f"  projected M2={d['m2']} MS={d['mode']} F={bits}"
            if "ao_load" in c:
                line += f"  AO_n={c['ao_load']['raw']}/{c['ao_load']['known']}"
            if "access_set_edge" in c:
                line += f"  access@{c['access_set_edge']}"
            if "write" in c:
                w = c["write"]
                line += f"  write@{w['edge']} W1={w['w1']} W2={w['w2']}"
            lines.append(line)
        lines.append(f"  stop edge {run['stop']['edge']}  {run['stop']['status']}")
        coverage.append(dict(entry=entry, x1_30=run["x1_30"], visits=dict(visits),
                             latch_values=sorted(values), transfers=run["transfers"],
                             stop=run["stop"]))
    return lines, coverage


if __name__ == "__main__":
    path = Path(sys.argv[1])
    lines, coverage = report(json.loads(path.read_text()))
    listing = "\n".join(lines) + "\n"
    path.with_name("capture-listing.txt").write_text(listing)
    path.with_name("cpu-coverage.json").write_text(json.dumps(coverage, indent=2) + "\n")
    print(listing, end="")
