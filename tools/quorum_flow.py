"""Independent instruction streams over shared synthetic ROM images."""

import json
import struct
import subprocess
from collections import Counter
from pathlib import Path

from tools.equivalence_flow import LOOKUP, STACK

RET = (51, 59)
FIELDS = {"pc", "bank", "sp", "stack", "acc", "w1", "w2", "reads", "status"}


def advance(pc, n):
    return pc & 0x3F00 | (pc + n) & 255


def stack_cases():
    for x in range(2):
        for op in range(32):
            pc = (0x1FFE, 0x3FFF)[x]
            dest = (op << 8) | (1 - x) << 13 | 42
            rom = {pc: op, advance(pc, 1): 42, dest: RET[op % 2], advance(pc, 2): 49, advance(pc, 3): 57}
            yield pc, 1 - x, op, x, rom, 4, False
        for depth in (1, 2, 15, 16, 17):
            rom = {0x100: 59}
            pc = 0
            for i in range(depth):
                # Switch halves before each call. Every second BANK is an alias.
                target = ((i + 2) << 8) | (8192 ^ (pc & 8192)) | 10
                rom.update({pc: 49 + 8 * (i % 2), pc + 1: i + 2, pc + 2: 10, pc + 3: RET[i % 2]})
                pc = target
            rom[pc] = 59
            yield 0, 0, 171, x, rom, depth * 2 + min(depth, 16) + 1, True
        for op in RET:
            yield 0, 0, 0, x, {0: op}, 1, False


def lookup_cases():
    for op in LOOKUP:
        for acc in range(256):
            for x in range(2):
                pc = (0x1FFE, 0x3FFF)[x]
                addr = pc & 0x3F00 | acc if op == 38 else advance(pc, acc + 2)
                rom = {addr: acc ^ 0xA5, pc: op}
                if op != 38:
                    rom[advance(pc, 1)] = (0, 31, 32, 63)[acc % 4]
                yield pc, 1 - x, acc, x, rom, 1, False
    # BANK, CALL, TABLE, DISPATCH, RET. The dispatch changes bank under a live frame.
    for x in range(2):
        yield (
            0,
            0,
            8,
            x,
            {0: 49, 1: 2, 2: 4, 0x2204: 38, 0x2208: 7, 0x2205: 48 + 8 * x, 0x2206: 3, 0x220E: 9, 0x309: 59},
            5,
            False,
        )


def initial(case):
    pc, bank, acc, x, *_ = case
    return struct.pack("<HBBBBB", pc, bank, acc, x, 1 - x, 0) + bytes(34)


def request(state, rom):
    pc = int.from_bytes(state[:2], "little")
    if pc not in rom:
        raise ValueError(f"unmapped PC {pc:04x}")
    arg = advance(pc, 1)
    op = rom[pc]
    addr = (pc & 0x3F00 | state[3]) if op == 38 else advance(pc, 2 + state[3])
    mask = 1 + 2 * (arg in rom) + 4 * (op in LOOKUP and addr in rom)
    return bytes([1, op, rom.get(arg, 0), rom.get(addr, 0) if op in LOOKUP else 0, mask]) + state


def fields(row):
    pc, bank, acc, w1, w2, sp, mask, *slots = struct.unpack("<HBBBBBH16H", row[5:46])
    return {
        "pc": pc,
        "bank": bank,
        "acc": acc,
        "w1": w1,
        "w2": w2,
        "sp": sp,
        "live": mask,
        "stack": {i: v for i, v in enumerate(slots) if mask >> i & 1},
        "status": row[46],
        "reads": list(struct.unpack("<3H", row[48:]))[: row[47]],
    }


def execute(model, out, rows, protocol):
    blob = b"".join(rows)
    path = out / (protocol + ".bin")
    path.write_bytes(blob)
    data = subprocess.check_output([out / "flow-c"], input=blob, timeout=30)
    spec = subprocess.check_output([model, path, "1", protocol], timeout=30)
    if len(data) != 54 * len(rows) or len(spec) != len(data):
        raise ValueError("short control reply")
    return [(data[i : i + 54], spec[i : i + 54]) for i in range(0, len(data), 54)]


def simulate(out, cases, protocol):
    path = out / "flow.txt"
    with path.open("w") as stream:
        for pc, bank, acc, x, rom, steps, warm in cases:
            values = [pc, bank, acc, x, 1 - x, x, len(rom), steps, int(warm)]
            values.extend(v for pair in rom.items() for v in pair)
            print(*(f"{v:x}" for v in values), file=stream)
    run = subprocess.run(
        ["vvp", out / "flow-rtl", f"+file={path}"], text=True, timeout=90, capture_output=True, check=False
    )
    if run.returncode:
        # A fatal assertion can stop the stream before the comparator sees it.
        completed = len(run.stdout.split("FATAL:", 1)[0].splitlines())
        for case in cases:
            length = case[5] + int(case[6])
            if completed < length:
                break
            completed -= length
        diagnostic = (run.stdout + run.stderr)[-1024:]
        (out / "case-flow.json").write_text(
            json.dumps(
                {"initial": case, "protocol": protocol, "step": completed, "error": diagnostic}, indent=2
            )
        )
        raise ValueError(f"RTL stopped during {protocol}\n{diagnostic}")
    lines = iter(run.stdout.splitlines())
    traces = []
    for *_, steps, warm in cases:
        traces.append([next(lines) for _ in range(steps)])
        if warm and not next(lines).startswith("1 3b "):
            raise ValueError("missing warm guard")
    if next(lines, None) is not None:
        raise ValueError("unexpected RTL output")
    return traces


def rtl(line, history, before):
    stop, op, pc, bank, acc, w1, w2, sp, written, n, *rest = (int(s, 16) for s in line.split())
    reads = rest[:n]
    if op < 32:
        history[sp] = advance(reads[0], 1)
    if written != sum(1 << i for i in history) or rest[n:] != [history[i] for i in sorted(history)]:
        raise ValueError(f"physical stack {line} vs {history}")
    live = before
    if op < 32:
        live |= 1 << sp
    elif op in RET and not stop:
        live &= ~(1 << ((sp + 1) % 16))
    stack = {i: advance(v, 1) for i, v in history.items() if live >> i & 1}
    return (
        op,
        {
            "pc": pc,
            "bank": bank,
            "acc": acc,
            "w1": w1,
            "w2": w2,
            "sp": sp,
            "stack": stack,
            "status": 5 if stop else 0,
            "reads": reads,
        },
        live,
    )


def record(q, op, a, b, h):
    from tools.quorum import verdict

    item = q.report["opcodes"].setdefault(f"{op:02x}", {"cases": 0, "three": Counter(), "pair": Counter()})
    item["cases"] += 1
    for field in a:
        values = [a[field], b[field]]
        if field in h:
            values.append(h[field])
        decision = verdict(values)
        q.report["counts"][decision] += 1
        if decision not in ("unanimous", "two_way"):
            q.report["mismatches"] += 1
            raise ValueError(f"{op:02x} {decision} {field} {values}")
        item["three" if len(values) == 3 else "pair"][field] += 1


def run(q, out, core, family, replay=None):
    cases = replay or list(stack_cases() if family == "stack" else lookup_cases())
    protocol = family + "-v1"
    subprocess.run(
        [
            "cc",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Werror",
            f"-I{core}",
            "cosim/equivalence_flow.c",
            core / "functional.c",
            core / "keyboard.c",
            core / "alu.c",
            "-o",
            out / "flow-c",
        ],
        check=True,
    )
    subprocess.run(
        [
            "iverilog",
            "-g2012",
            "-s",
            "quorum_flow",
            "-o",
            out / "flow-rtl",
            *sorted(Path("rtl").glob("*.sv")),
            "cosim/quorum_flow.sv",
        ],
        check=True,
    )
    q.corpus_hash.update(json.dumps(cases, sort_keys=True).encode())
    traces = simulate(out, cases, protocol)
    states = [[initial(case)] * 2 for case in cases]
    histories = [{} for _ in cases]
    live = [0] * len(cases)
    stale = []
    for step in range(max(map(len, traces))):
        active = [i for i in range(len(cases)) if step < len(traces[i])]
        rows = [request(state, cases[i][4]) for i in active for state in states[i]]
        results = execute(q.model, out, rows, protocol)
        for j, i in enumerate(active):
            c, r = results[2 * j][0], results[2 * j + 1][1]
            q.corpus_hash.update(rows[2 * j])
            try:
                op, h, live[i] = rtl(traces[i][step], histories[i], live[i])
                a, b = fields(c), fields(r)
                if op != c[1] or c[1:5] != r[1:5] or c[14:46] != r[14:46]:
                    raise ValueError(f"flow disagreement {c.hex()} {r.hex()} {h}")
                if a["status"] == 5:
                    if c != r or step + 1 != len(traces[i]) or op not in RET:
                        raise ValueError("unexpected return fault")
                    slot = a["sp"]
                    if slot in histories[i]:
                        target = advance(histories[i][slot], 1)
                        if (h["status"], h["pc"], h["bank"], h["sp"]) != (
                            0,
                            target,
                            target >> 13,
                            (slot - 1) % 16,
                        ):
                            raise ValueError("stale return behavior changed")
                        stale.append({"case": i, "slot": slot, "rtl": h, "functional": a})
                        continue
                    if h["status"] != 5:
                        raise ValueError("unwritten slot accepted")
                    # Guard stops mid-instruction, with AP already incremented.
                    h.pop("pc")
                elif a["status"]:
                    raise ValueError("unexpected functional stop")
                record(q, op, a, b, h)
                states[i] = [c[5:46], r[5:46]]
            except Exception:
                path = out / "case-flow.json"
                path.write_text(
                    json.dumps(
                        {
                            "protocol": protocol,
                            "initial": cases[i],
                            "step": step,
                            "rtl": traces[i],
                            "c": c.hex(),
                            "rattle": r.hex(),
                        },
                        indent=2,
                    )
                )
                raise
    if not replay and len(stale) != (4 if family == "stack" else 0):
        raise ValueError("missing stale returns")
    q.report[family] = {"sequences": len(cases), "stale_returns": stale}
    if family == "lookup":
        return exceptions(q, out, protocol)
    holes = [
        bytes([1, op, 0, 0, mask]) + initial(cases[0])
        for op in STACK
        for mask in ([0, 1] if op < 32 else [0])
    ]
    q.corpus_hash.update(b"".join(holes))
    for c, r in execute(q.model, out, holes, protocol):
        if c != r or c[46] != 3:
            raise ValueError("ROM hole")
        record(q, c[1], fields(c), fields(r), {})


def exceptions(q, out, protocol):
    # No hardware stop is inferred from the functional alias policy.
    state = struct.pack("<HBBBBB", 0x1FFF, 1, 7, 0, 1, 0) + bytes(34)
    rows = [bytes([1, op, 64, 42, m]) + state for op in LOOKUP for m in ((0, 1) if op == 38 else (0, 1, 3))]
    rows += [bytes([1, op, page, 42, 7]) + state for op in (48, 56) for page in range(64, 256)]
    q.corpus_hash.update(b"".join(rows))
    examples = []
    for row, (c, r) in zip(rows, execute(q.model, out, rows, protocol), strict=True):
        op, page, mask = row[1], row[2], row[4]
        expected = 3 if mask != 7 else 8 if op == 56 else 0
        if c != r or c[46] != expected or (expected and c[5:46] != state):
            raise ValueError(f"lookup failure {row.hex()} {c.hex()} {r.hex()}")
        if expected == 0:
            if c[5:9] != bytes([42, page, (page >> 5) & 1, 0]):
                raise ValueError(f"canonical high page {page}")
            examples.append({"page": page, "result": fields(c)})
            continue
        record(q, op, fields(c), fields(r), {})
    q.report["lookup"].update(canonical_high_pages=examples)
