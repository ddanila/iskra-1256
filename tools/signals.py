"""Check the modeled subset of 5.282.351, without inferring missing wires."""
import csv
from pathlib import Path
import re


def endpoint(value):
    match = re.fullmatch(r"X(\d+):(\d+)/(\d+)", value)
    if not match:
        raise ValueError(f"bad connector/net {value}")
    x, pin, net = map(int, match.groups())
    board = (x + 1) // 2
    if not (2 <= board <= 6 and 1 <= pin <= 48):
        raise ValueError(f"outside processor connectors {value}")
    if board != 6 and net != (1 if x % 2 else 2) * 100 + pin:
        raise ValueError(f"net disagrees with connector numbering {value}")
    return (x, pin), (board, net)


def check(rows):
    used = {}
    signals = {}
    for row in rows:
        name = row["signal"]
        pins = row["receivers"].split()
        if not name or name in signals or not pins or row["status"] not in {
                "external", "hypothesis", "modeled"}:
            raise ValueError(f"incomplete or duplicate signal {name}")
        nets = {}
        for value in [row["driver"], *pins]:
            connector, (board, net) = endpoint(value)
            for key in [("pin", connector), ("net", board, net)]:
                if key in used:
                    raise ValueError(f"{value} reused by {name} and {used[key]}")
                used[key] = name
            if board in nets:
                raise ValueError(f"{name} loops back to P{board}")
            nets[board] = net
        signals[name] = nets
    # Decoder order from the ID3 input pins on each drawing, low bit first.
    timing = ["phase0", "phase1", "period0", "period1", "inhibit"]
    if any(next(iter(signals.get(n, {})), None) != 3 for n in timing):
        raise ValueError("timing drivers must be on P3")
    for board, expected in [(3, [209, 210, 211, 215, 218]),
                            (4, [209, 210, 211, 216, 217]),
                            (5, [209, 210, 212, 216, 218])]:
        if [signals.get(n, {}).get(board) for n in timing] != expected:
            raise ValueError(f"timing bus mismatch on P{board}")
    for name, net in {"ap_up": 33, "i_t1_n": 42, "i_t1_f0_n": 38,
                      "rom_clear_n": 21, "rom_set_n": 20}.items():
        if signals.get(name, {}).get(6) != net:
            raise ValueError(f"missing P6 input {name}")
    # P5 D14.1 combines two P4 D3 outputs. Both must reach P5.
    for name, route in {"p4_123": {4: 123, 5: 124}, "p4_130": {4: 130, 5: 129},
                        "arithmetic": {5: 231, 3: 231, 2: 237}}.items():
        if list(signals.get(name, {}).items()) != list(route.items()):
            raise ValueError(f"arithmetic route mismatch for {name}")
    for name, route in {"ao_load_n": {5: 132, 2: 131},
                        "group_a": {5: 140, 4: 137, 6: 23},
                        "write_rso_n": {4: 141, 2: 139},
                        "rso_enable_n": {4: 240, 2: 241},
                        "tgr_n": {4: 148, 2: 209},
                        "memory_write": {3: 238, 2: 239},
                        "memory_access": {3: 229, 2: 229},
                        "memory_call_n": {3: 220, 2: 228},
                        "memory_answer_n": {2: 210, 3: 212},
                        "tg_ml": {5: 227, 2: 218},
                        "tg_st": {5: 217, 2: 219},
                        "rgcm_to_m_n": {4: 139, 3: 140},
                        "rio_to_m_n": {5: 137, 3: 137},
                        "avdc_ii_t1": {5: 107, 3: 106}}.items():
        if list(signals.get(name, {}).items()) != list(route.items()):
            raise ValueError(f"data route mismatch for {name}")
    return len(signals)


if __name__ == "__main__":
    with (Path(__file__).resolve().parents[1] / "docs/signals.csv").open() as f:
        print(f"PASS {check(csv.DictReader(f))} processor signal routes")
