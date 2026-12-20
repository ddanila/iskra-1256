"""Optional, independent projections of Lean results onto existing peer interfaces."""

import json
import subprocess
from collections import Counter
from pathlib import Path

from tools import quorum as q
from tools import quorum_flow as flow
from tools.isa_diff import OUT, fixture, lean, require


def component(row):
    op, arg, acc, lo, hi, z, c = row[:7]
    if op in q.SELECTORS:
        return bytes([op, arg, hi, lo, acc, z, c, 0])
    if op in q.decimal.OPS:
        return bytes([1, op, acc, lo, hi, z, c]) + row[21:45]
    return bytes([1, op, arg, lo, acc, z, c, row[8], row[9], row[10], row[20], row[20], row[46]])


def projections(rows, dest, model, checks):
    vectors = list(map(component, rows))
    for row, vector, v, peers in zip(
        rows, vectors, lean(rows), q.execute(vectors, model, dest), strict=True
    ):
        op = row[0]
        observed = dict(q.observations(vector, *peers))
        fields = {
            "acc": v[3],
            "w1": v[4],
            "w2": v[5],
            "page": v[7],
            "address_low": v[8],
            "address_high": v[9],
            "pc_low": v[1],
            "stored": v[19],
            "taken": int(v[1] == row[1]),
        }
        fields.update({f"ram{i}": v[20 + i] for i in range(8)})
        if len(vector) == 8:
            fields["pc"] = bytes([v[2], v[1]])
        elif len(vector) == 31:
            fields["pc"] = v[1:3]
        count = 0
        for key in fields.keys() & observed.keys():
            values = observed[key]
            require(all(x == fields[key] for x in values), row, (key, fields[key], values))
            if len(values) == 3:
                count += 1
                checks[f"{op:02x}"][key] += 1
        require(count > 0, row, "no common hardware field")


def controls(dest, model, checks):
    subprocess.run(
        [
            "iverilog",
            "-g2012",
            "-s",
            "quorum_flow",
            "-o",
            dest / "flow-rtl",
            *sorted(Path("rtl").glob("*.sv")),
            "cosim/quorum_flow.sv",
        ],
        check=True,
    )
    cases, rows, requests = [], [], []
    for op in sorted(q.FLOW):
        ret = op in flow.RET
        pc = 0x104 if ret else 0x1FFF
        arg = 3
        rom = {pc: op, flow.advance(pc, 1): arg, flow.advance(pc, 20): 42, 0x1F12: 42}
        if ret:
            rom.update({0x1232: 1, 0x1233: 4})
        case = (0x1232 if ret else pc, 0, 18, 0, rom, 2 if ret else 1, False)
        cases.append(case)
        row = fixture(op, arg, pc=pc, sp=int(ret), mask=2 if ret else 0)
        rows.append(row)
        state = row[3:7]
        packed = state[:2] + bytes([0, 18, 0, 1]) + row[11:14] + bytes([0x34, 0x12]) * 16
        requests.append(flow.request(packed, rom))
    path = dest / "lookup.bin"
    path.write_bytes(b"".join(requests))
    spec = q.unpack(subprocess.check_output([model, path, "1", "lookup-v1"]), 54, len(rows))
    traces = flow.simulate(dest, cases, "lookup-v1")
    for row, v, r, trace in zip(rows, lean(rows), spec, traces, strict=True):
        history, live = {}, 0
        for line in trace:
            op, h, live = flow.rtl(line, history, live)
        a = flow.fields(r)
        fields = {
            "pc": v[1] + 256 * v[2],
            "acc": v[3],
            "w1": v[4],
            "w2": v[5],
            "bank": v[6],
            "sp": v[10],
            "status": v[0],
            "reads": [v[29 + 2 * i] + 256 * v[30 + 2 * i] for i in range(v[28])],
        }
        if op < 32:
            fields["stack"] = {1: v[13] + 256 * v[14]}
        for key, value in fields.items():
            require(value == a[key] == h[key], row, (key, value, a, h))
            checks[f"{op:02x}"][key] += 1


def main():
    dest = OUT / "peers"
    model = q.OUT / "iskra-x86_64-linux"
    pin = q.verify(model)
    q.build(dest)
    ops = set(q.SELECTORS) | set(q.decimal.OPS) | set(q.MEMORY_OPS) | set(q.FLOW)
    checks = {f"{op:02x}": Counter() for op in sorted(ops)}
    for family in (q.SELECTORS, q.MEMORY_OPS, q.decimal.OPS):
        rows = [fixture(op, 67, a, pc=255, fill=1) for op in family for a in (0, 15, 128, 255)]
        projections(rows, dest, model, checks)
    controls(dest, model, checks)
    assert all(checks.values())
    (OUT / "peers.json").write_text(json.dumps({"model": pin, "fields": checks}, indent=2) + "\n")
    print("Lean / Rattle / RTL projections", len(checks), "opcodes")


if __name__ == "__main__":
    main()
