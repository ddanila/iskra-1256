"""Directed observations. Circuit predictions are separate from physical measurements."""

import json
import subprocess
import sys
from pathlib import Path

from tools import quorum_flow as flow
from tools.isa_diff import CORE, OUT, compile_peer, fixture

DEST = OUT / "audit"


def check(ok, context):
    if not ok:
        raise ValueError(f"ISA audit mismatch {context}")


def bank_after(pc, old, strobe=True):
    # П6 (1), normal operation, no reset or РгСП write. D15:12 and
    # D23:10 are opposite rails. D16.1 has active-low S and R.
    n76 = not (pc & 0x2000)
    n106 = not n76
    set_n = not (strobe and n76)
    reset_n = not (strobe and n106)
    return int(not set_n or (old and reset_n))


def physical_page(page, offset):
    return sum(((page >> bit) & 1) << (bit + 8) for bit in range(6)) | offset


def simulate(kind, cases):
    d = DEST / kind
    d.mkdir(exist_ok=True, parents=True)
    subprocess.run(
        [
            "iverilog",
            "-g2012",
            "-s",
            "quorum_flow",
            "-o",
            d / "flow-rtl",
            *sorted(Path("rtl").glob("*.sv")),
            "cosim/quorum_flow.sv",
        ],
        check=True,
    )
    return flow.simulate(d, cases, "stack-v1" if kind == "stack" else "lookup-v1")


def control():
    cases = []
    for pc in (0x1200, 0x3200):
        for old in (0, 1):
            for x in (0, 1):
                cases.append((pc, old, 1, x, {pc: 49, pc + 1: 49, pc + 2: 0, pc + 3: 42}, 3, False))
    pages = (0x3F, 0x40, 0x7F, 0x80, 0xFF)
    for page in pages:
        cases.append((0, 0, 1, 0, {0: 48, 1: page, 3: 42}, 1, False))
    streams = simulate("control", cases)
    banks = []
    for (pc, old, _, x, *_), trace in zip(cases[:8], streams[:8], strict=True):
        expected = bank_after(pc, old)
        results = [flow.rtl(line, {}, 0)[1] for line in trace]
        check(
            bank_after(pc, old, False) == old
            and [v["bank"] for v in results] == [expected] * 3
            and [v["pc"] for v in results] == [pc + 1, pc + 2, 8192 * expected + 42],
            (pc, old, trace),
        )
        banks.append({"pc": pc, "initial": old, "image": x, "bank": expected, "call": results[-1]["pc"]})
    compile_peer(CORE / "functional.c", DEST / "functional")
    data = subprocess.check_output(
        [DEST / "functional"], input=b"".join(fixture(48, p, a=1, bank=0) for p in pages)
    )
    dispatch = []
    for i, (p, trace) in enumerate(zip(pages, streams[8:], strict=True)):
        r = flow.rtl(trace[0], {}, 0)[1]
        c = data[35 * i : 35 * i + 35]
        cp = int.from_bytes(c[1:3], "little")
        check(
            (r["pc"], r["bank"], r["reads"], r["status"])
            == (physical_page(p, 42), p >> 5 & 1, [0, 1, 3], 0)
            and cp == p * 256 + 42
            and c[0] == 0
            and c[6] == r["bank"],
            (p, trace, c),
        )
        dispatch.append(
            {"page": p, "rtl_pc": r["pc"], "c_pc": cp, "bank": r["bank"], "reads": r["reads"]}
        )
    # Physical slots survive a pop. Replay the independent sparse ROM generator.
    stacks = [case for case in flow.stack_cases() if case[-1]]
    frames = []
    for case, trace in zip(stacks, simulate("stack", stacks), strict=True):
        history = {}
        live = 0
        depth = 0
        for line in trace:
            op, r, live = flow.rtl(line, history, live)
            depth += op < 32
        check(
            depth in (1, 2, 15, 16, 17) and not live and r["status"] == (0 if depth >= 16 else 5),
            (depth, line),
        )
        if depth >= 16:
            check(r["pc"] == flow.advance(history[(r["sp"] + 1) % 16], 1), line)
        frames.append({"depth": depth, "image": case[3], "extra_return": r})
    check(sorted(f["depth"] for f in frames) == sorted([1, 2, 15, 16, 17] * 2), frames)
    # Apply rival policies to identical inputs. There must be a witness
    # distinguishing each of them from the observed RTL projections.
    witnesses = {
        "toggle_twice": [i for i, b in enumerate(banks) if b["initial"] != b["bank"]],
        "eight_bit_page": [i for i, d in enumerate(dispatch) if d["rtl_pc"] != d["c_pc"]],
        "clear_on_pop": [i for i, f in enumerate(frames) if f["extra_return"]["status"] == 0],
    }
    check(all(witnesses.values()), witnesses)
    return {"bank": banks, "dispatch": dispatch, "stack": frames, "discriminating_indices": witnesses}


def decimal():
    exe = DEST / "sequence"
    subprocess.run(
        [
            "cc",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            f"-I{CORE}",
            "cosim/isa_audit.c",
            CORE / "functional.c",
            CORE / "keyboard.c",
            CORE / "alu.c",
            "-o",
            exe,
        ],
        check=True,
    )
    rows = [list(map(int, s.split())) for s in subprocess.check_output([exe], text=True).splitlines()]
    expected = []
    for op, result in [(53, 51), (54, 17)]:
        for control in range(16):
            # Step the raw П2 D21/D22 counters until D27.3 sees bits 5-7 low.
            high, low = 15 - control, 15
            while high & 7:
                high, low = high - 1, low - 1
            ea = 255 - (16 * high + low)
            source = control if control & 8 else 0
            expected.append([op, control, ea, result if source == 15 else 34, control, 1])
    check(rows == expected, rows)
    return {"columns": ["opcode", "control", "EA", "D0", "cell43", "stored"], "sequence": rows}


def sweep():
    from tools.equivalence_decimal import invalid

    report = {}
    invalid(report)
    return report


def flags():
    cases = [(0, 0, 1, x, {0: op, 1: 2, 3: 42}, 1, False) for op in (38, 48, 63) for x in (0, 1)]
    observed = []
    for case, trace in zip(cases, simulate("flags", cases), strict=True):
        op, r, _ = flow.rtl(trace[0], {}, 0)
        x = case[3]
        check((op, r["w1"], r["w2"], r["status"]) == (case[4][0], x, 1 - x, 0), trace)
        observed.append({"op": op, "incoming": [x, 1 - x], "outgoing": [r["w1"], r["w2"]]})
    return {"service_flags": observed}


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True, parents=True)
    kind = sys.argv[1]
    result = {"control": control, "decimal": decimal, "flags": flags, "sweep": sweep}[kind]()
    (DEST / (kind + ".json")).write_text(json.dumps(result, indent=2) + "\n")
    print("ISA circuit checks passed", kind)
