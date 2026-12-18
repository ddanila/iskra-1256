"""Separate П3 flag data qualification from the timing of the RAM read clock."""

import csv
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from undocumented import PAIRS
from cpu_diff import OUT, circuit, compare, functional, sample
from logic_manual import ROWS, encodings


def rule(op):
    if op < 32 or op in (37, 44, 45, 46, 47, 49, 59) or op >= 192:
        return "hold", "hold"
    if 32 <= op <= 34:
        return "zero", "unspecified"
    special = {
        38: ("unspecified", "unspecified"),
        39: ("unverified", "unverified"),
        40: ("unverified", "request"),
        41: ("answer", "unverified"),
        48: ("unspecified", "unspecified"),
        53: ("internal", "decimal carry"),
        54: ("internal", "РгО2 copies W1, РгО1 retains W2"),
        63: ("unspecified", "unspecified"),
    }
    if op in special:
        return special[op]
    if 64 <= op < 128 and not (92 <= op <= 95 or 108 <= op <= 111):
        return "C4 no borrow", "C8 no borrow"
    return "C4", "C8"


def decode():
    listed = encodings()
    pins = {}
    for line in Path("build/vectors.txt").read_text().splitlines():
        fields = line.split()
        pins[int(fields[4], 16)] = fields[8:]
    assert len(pins) == 256 and pins[49] == pins[57]
    unlisted = {}
    for op, signals in pins.items():
        if op not in listed:
            unlisted[f"{op:02x}"] = {
                "pins": signals,
                "sameLines": [f"{k:02x}" for k in listed if pins[k] == signals],
                "handling": "experimental alias" if op in PAIRS else "trap",
            }
    assert len(unlisted) == 12
    trials = Counter()
    states = {}
    for line in subprocess.check_output([OUT / "boundary"]).decode().splitlines():
        b, end, result, _, events = sample(line)
        op = events[0].value
        states.setdefault(op, []).append((end,result,events[1:]))
        if op not in listed:
            trials[op] += 1
            if op == 57:
                assert result == 0 and end == b._replace(pc=0x1200, bank=8192)
            elif op not in PAIRS:
                assert result == 4 and end == b and len(events) == 1
    for alias, mate in PAIRS.items():
        assert states[alias] == states[mate], hex(alias)
    assert len(trials) == 12 and min(trials.values()) == 32
    with (OUT / "flag-matrix.tsv").open("w") as f:
        print("base", "count", "manual", "W1", "W2", sep="\t", file=f)
        for base, bits, label in ROWS:
            assert all(rule(op) == rule(base) for op in range(base, base + (1 << bits)))
            print(f"{base:02x}", 1 << bits, label, *rule(base), sep="\t", file=f)
    (OUT / "decode.json").write_text(json.dumps(unlisted, indent=2))
    print("Decoder comparison", {k: r["sameLines"] for k, r in unlisted.items()})


def trial(name, flags):
    folder = Path("build/trainer" if name == "trainer" else "build/functional")
    rom = (
        folder / ("rom.bin" if name == "trainer" else "p7.bin")
    ).read_bytes() + bytes(16384)
    valid = (folder / "valid.bin").read_bytes()
    if name == "sparse":
        valid = bytes(x == 1 for x in valid)
    log = OUT / f"{name}-{flags or 'baseline'}.csv"
    runs = circuit(rom, "manual", valid, flags, log)
    traces = functional(rom, valid, runs)
    data = {}
    for key, rows in runs.items():
        seed, stage = key
        if name == "sparse" and stage == "reset_after_stop":
            continue
        r = compare(rows, traces[key])
        data[" ".join(key)] = r
        if name == "p7" and stage == "immediate_reset":
            at = [
                (i, x)
                for i, x in enumerate(rows)
                if x["event"] == "capture" and x["pc"] == "1806"
            ]
            if at:
                i, row = at[0]
                r["branch"] = {
                    "w2": int(row["w2"]) - 1,
                    "nextPC": next(
                        x["pc"] for x in rows[i + 1 :] if x["event"] == "capture"
                    ),
                }
                if "8" in flags:
                    assert r["branch"] == {"w2": 1, "nextPC": "18f7"}
                    assert (
                        r["pc"] == "0168" and r["reason"] == "unverified_bus_controls"
                    )
                else:
                    assert r["reason"] == "branch flag" and r["pc"] == "1806"
            elif seed == "unknown":
                assert r["reason"] == "P4_D5_condition" and r["pc"] == "02cb"
            else:
                assert r["pc"] == "2170" and r["reason"] == "unverified_bus_controls"
        elif name == "p7":
            assert r["pc"] == "2170" and r["reason"] == "unverified_bus_controls"
            if flags == "48":
                assert not r["flags"], r
        elif name == "trainer":
            assert r["reason"] == "P4_D27_M2" and not r["flags"]
        else:
            assert r["reason"] in ("firmware hole", "P4_D5_condition")
        if flags == "48" and r["flags"]:
            # Reject any discrepancy after a defined write, even if an earlier
            # unspecified result already set the "first difference" field.
            source = None
            captures = (row for row in rows if row["event"] == "capture")
            for row, (before, _, _, _, events) in zip(captures, traces[key]):
                if int(row["w2"]) and int(row["w2"]) - 1 != before.w2:
                    assert source == "unspecified", (key, row, source)
                effect = rule(events[0].value)[1]
                if effect != "hold":
                    source = effect
            # 21 is the AND literal at 02C9. W2 is unspecified (§1.6).
            assert set(r["flags"]) == {"w2"} and r["flags"]["w2"]["first"] == "02cb"
    with log.open() as f:
        for record in csv.DictReader(f):
            if record["read"] == "1" and "8" not in flags:
                assert (record["old1"], record["old2"]) == (record["w1"], record["w2"])
            elif int(record["op"], 16) not in (32, 33, 34):
                assert record["w2"] == record["c8"]
                if "4" in flags:
                    assert record["w1"] == record["c4"]
            if record["stage"] == "immediate_reset" and record["pc"] == "1804":
                result = data[record["seed"] + " immediate_reset"]
                result["branch"].update(
                    before=int(record["old2"]) - 1, c8=int(record["c8"]) - 1
                )
                assert result["branch"]["before"] == 0 and result["branch"]["c8"] == 1
    return data


def main():
    report = {}
    for name in ("p7", "trainer", "sparse"):
        trials = {
            flags or "baseline": trial(name, flags) for flags in ("", "4", "8", "48")
        }
        (OUT / f"{name}-flags.json").write_text(json.dumps(trials, indent=2))
        if name == "p7":
            for flags, rows in trials.items():
                affected = {k: r["branch"] for k, r in rows.items() if "branch" in r}
                assert len(affected) == 7
                power = rows["unknown power"]
                report[flags] = {
                    "disagreements": {k: v["count"] for k, v in power["flags"].items()},
                    "resets": affected,
                    "resetStops": Counter(
                        r["pc"]
                        for k, r in rows.items()
                        if k.endswith(" immediate_reset")
                    ),
                    "powerRuns": sum(
                        k.endswith(" power") and not r["flags"] for k, r in rows.items()
                    ),
                }
                print(
                    flags,
                    report[flags]["disagreements"],
                    Counter(b["nextPC"] for b in affected.values()),
                )
    (OUT / "flag-report.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] == ["decode"]:
        decode()
    else:
        main()
