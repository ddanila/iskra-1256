"""Reconstruct ROM references from settled states, excluding transient addresses."""
import csv
import json
from pathlib import Path
import sys


def runs(rows):
    prev = None
    for row in rows:
        edge = int(row["edge"])
        if prev is None:
            run = {"reset": int(row["reset"]), "x1_30": int(row["x1_30"]),
                   "captures": [], "transfers": []}
            expected = current = None
        if edge != (int(prev["edge"]) + 1 if prev else 0):
            raise ValueError("missing trace edge")
        flags = int(row["events"], 16)
        if flags & 5:
            sample = {"edge": edge, "address": prev["address"], "byte": prev["data"]}
            addr = int(sample["address"], 16)
            if flags & 1:
                if sample["byte"] != row["rgm"]:
                    raise ValueError("capture disagrees with bus")
                if expected is not None and addr != expected:
                    run["transfers"].append({"from": current["address"], "to": sample["address"],
                                             "edge": edge})
                current = sample
                run["captures"].append(current)
            else:
                current["operand"] = sample
            expected = (addr & 0x7f00) | ((addr + 1) & 255)
        if row.get("sample") == "1":
            current["p3_projection"] = {key: row[key] for key in ("m2", "mode", "f", "known")}
        if flags & 262144:
            current["k_bus"] = {"edge": edge, "raw": row["k_m4"], "known": row["k_mask"]}
        if flags & 32768:
            current["rso_load"] = {"edge": edge, "raw": row["rso"], "mask": row["rso_mask"]}
        if flags & 2048:
            current["access_set_edge"] = edge
            if "drive" in row:
                current["access_pins"] = {key: row[key] for key in
                    ("drive", "active_n", "active_mask", "write_pin", "wide_n", "rso_enable",
                     "resolved_n", "resolved_mask")}
            if "direct_amp_n" in row:
                current["direct_candidate"] = dict(raw=row["direct_amp_n"], known=row["direct_amp_mask"],
                                                   upper_n={"0": "?", "1": 0, "2": 1}[row["direct_upper_n"]])
        if flags & 1024:
            current["ao_load"] = {"edge": edge, "raw": row["ao_n"], "known": row["ao_mask"]}
        if flags & 512:
            current["write"] = dict(edge=edge, **{key: {"0": "?", "1": 0, "2": 1}[row[key]]
                                                   for key in ("w0", "w1", "w2")})
        if flags & 32:
            current.setdefault("writes", []).append(
                {"edge": edge, "sp": row["sp"], "value": row["top"]})
        if row["status"] != "step":
            run["stop"] = {k: row[k] for k in ("status", "address", "rgm", "phase", "period", "request")}
            run["stop"]["edge"] = edge
            yield run
            prev = None
        else:
            prev = row
    if prev:
        raise ValueError("truncated trace")


if __name__ == "__main__":
    path = Path(sys.argv[1])
    with path.open() as stream:
        result = list(runs(csv.DictReader(stream)))
    name = "rom-map.json" if path.stem == "trace" else path.stem + "-map.json"
    path.with_name(name).write_text(json.dumps(result, indent=2) + "\n")
    for run in result:
        print("reset", run["reset"], "X1:30", run["x1_30"],
              " ".join(c["address"] + ":" + c["byte"] for c in run["captures"]),
              run["stop"]["status"])
