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
    with (root / "experiments.csv").open() as stream:
        trials = list(csv.DictReader(stream))
    report = dict(strict=strict, sequence=sequence, experiments=trials,
                  projections=[dependencies(run, branches) for run in projected])
    (root / "boot-dependencies.json").write_text(json.dumps(report, indent=2) + "\n")
    lines = ["Strict execution. Reset applied at the power stop on the same machine."]
    for row in sequence:
        lines.append("{inputs} X1:30={x1_30} {stage} +{edges} AP={ap} RgM={rgm} "
                     "calls/answers/drops/releases={calls}/{answers}/{drops}/{releases} {first} {second} {stop}".format(**row))
    for run in strict:
        if not run["captures"]:
            continue
        last = run["captures"][-1]
        pins = last.get("direct_candidate")
        if pins and run["stop"]["status"] in ("P2_short_access", "P2_address_and_call"):
            port = last["access_pins"]
            levels = {"0": "?", "1": "0", "2": "1"}
            lines.append(f'{last["address"]} drive={port["drive"]} known={port["active_mask"]} '
                         f'resolved_n={port["resolved_n"]}/{port["resolved_mask"]} '
                         f'RSO enable={levels[port["rso_enable"]]} write={levels[port["write_pin"]]} '
                         f'wide_n={levels[port["wide_n"]]}')
            unknown = 0x7fff ^ int(pins["known"], 16)
            lines.append(f'{last["address"]} direct-port candidate AMP_n={pins["raw"]} '
                         f'unknown_mask={unknown:04x} upper_n={pins["upper_n"]}')
            if run["stop"]["status"] == "P2_short_access":
                lines.append("Check P6 D5..8 pin 14, P2 AMP8/13/14 bias, width and P3 D5 direction")
            else:
                lines.append("Check released AMP8/13/14 bias and transfer width on direct stores")
    lines.append("Experimental local CPU byte path, X1:30 high. Assumptions only.")
    for mode in ("0", "1", "2"):
        cases = [r for r in trials if r["scenario"] == "original_power"
                 and r["full_pulls"] == "1" and r["consumer"] == mode]
        stops = sorted({f'{r["capture"]}:{r["rgm"]} {r["stop"]}' for r in cases})
        transfers = sorted({r["transactions"] for r in cases if r["transactions"]})
        lines.append(f'Full pulls, consumer {("stop", "idle", "plus")[int(mode)]}, '
                     f'{len(transfers)} distinct transaction histories, stops {", ".join(stops)}')
        if mode == "0":
            lines.append("Pin 14 all high gives " + next(r["transactions"] or "no call"
                         for r in cases if r["pin14"] == "f0"))
        probes = [r for r in trials if r["scenario"] == "synthetic_entry_02c7" and r["consumer"] == mode]
        if probes:
            count = sum(r["ap"] == "02fd" for r in probes)
            lines.append(f'Synthetic entry to 02C7, {count}/{len(probes)} branches to 02FD')
    warm = [r for r in trials if r["scenario"] == "synthetic_power_original_reset"]
    if warm:
        stops = sorted({f'{r["capture"]}:{r["rgm"]} {r["stop"]}' for r in warm})
        lines.append(f'Synthetic power, original Reset, {len(warm)} RSO seeds, '
                     f'first history {warm[0]["transactions"]}, stops {", ".join(stops)}')
    for run in projected:
        for capture in run["captures"]:
            if "k_bus" in capture:
                lines.append(f'Projection {capture["address"]}:{capture["byte"]} select 4 '
                             'M4={raw}/{known} at edge {edge}, destination open'.format(**capture["k_bus"]))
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
