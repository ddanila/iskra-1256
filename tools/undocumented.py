"""Audit undocumented encodings against the manual, circuits and firmware."""

import argparse
import collections
import json
import subprocess
from pathlib import Path

from circuit import image
from logic_manual import encodings

OUT = Path("build/undocumented")
PAIRS = {0x33: 0x3B, 0x37: 0x3F, 0x38: 0x30, 0x39: 0x31, 0x3D: 0x35, 0x3E: 0x36}
# The second column for unwired outputs is another negative control.
NEGATIVE = {0x2A: 0x2B, 0x2B: 0x2A, 0x32: 0x3A, 0x3A: 0x32, 0x34: 0x3C, 0x3C: 0x34}
OPS = sorted(PAIRS.keys() | NEGATIVE.keys())
EVENTS = [
    "capture",
    "count",
    "operand",
    "load",
    "page",
    "stack",
    "up",
    "down",
    "BANK",
    "write",
    "AO",
    "access",
    "call",
    "answer",
    "release",
    "PAGE",
    "drop",
    "read",
    "K",
    "timeout",
    "lookup",
    "io",
    "reply",
    "retire",
]


def project():
    pins = {}
    for line in Path("build/vectors.txt").read_text().splitlines():
        row = line.split()
        pins[int(row[4], 16)] = row[8:]
    assert len(pins) == 256 and set(pins) - set(encodings()) == set(OPS)
    with (OUT / "controls.vec").open("w") as f:
        for op in OPS:
            listed = [i for i in encodings() if pins[i] == pins[op]]
            assert listed == ([PAIRS[op]] if op in PAIRS else [])
            peer = PAIRS.get(op) or NEGATIVE[op]
            print(f"{op:02x} {peer:02x}", *pins[op], int(op in NEGATIVE), file=f)
    raw = subprocess.check_output(["vvp", OUT / "controls.vvp"], text=True)
    records = {}
    for line in raw.splitlines():
        tag, code, pins, seen, steps = line.split()
        assert tag == "P"
        row = records.setdefault(
            int(code, 16), {"pins": pins, "effects": seen, "halfCycles": []}
        )
        assert row["effects"] == seen and row["pins"] == pins
        row["halfCycles"].append(int(steps) or None)
    assert sorted(records) == OPS and all(
        len(r["halfCycles"]) == 2 for r in records.values()
    )
    return records


def usage(name):
    data = image(name)
    rom, valid = data[:16384], data[16384:]
    roles = bytearray(16384)
    arcs = collections.defaultdict(set)
    for line in Path(f"build/isa-profile/{name}.flow").read_text().splitlines():
        kind, src, dst = line.split()
        if kind == "R":
            roles[int(src)] |= int(dst)
        else:
            arcs[int(src)].add(int(dst))

    def walk(strict):
        work = collections.deque([(0, 0, (), ()), (256, 0, (), ())])
        if not strict:
            work.extend(
                (pc, b, (), ())
                for pc, r in enumerate(roles)
                if r & 1
                for b in (0, 8192)
            )
        # Summary keys include depth and callee entry. A continuation
        # becomes reachable only after a reachable RET in that callee.
        callers = collections.defaultdict(set)
        returns = set()
        seen = set()
        found = {}
        holes = set()
        cuts = set()
        while work:
            pc, b, stack, trail = work.popleft()
            key = pc, b, stack
            if key in seen or (roles[pc] and not roles[pc] & 1):
                continue
            seen.add(key)
            if not valid[pc]:
                holes.add(pc)
                continue
            op = rom[pc]
            trail = trail[-5:] + (f"{pc:04X}/{b >> 13}={op:02X}",)
            if op in OPS:
                found.setdefault(pc, trail)
                continue
            page = pc & 0x3F00
            arg = page | ((pc + 1) & 255)
            after = page | ((pc + 2) & 255)
            if (op <= 0x25 or 0x2C <= op <= 0x30) and not valid[arg]:
                holes.add(arg)
                continue
            if op < 32:
                if not strict:
                    work.append((after, pc & 8192, (), trail))
                dst = b | (op << 8) | rom[arg]
                if not strict:
                    work.append((dst, b, (), trail))
                elif stack and stack[0] == 16:
                    cuts.add(pc)
                else:
                    callee = ((stack[0] if stack else 0) + 1, dst)
                    callers[callee].add((after, stack))
                    work.append((dst, b, callee, trail))
                    if callee in returns:
                        work.append((after, pc & 8192, stack, trail))
            elif op == 0x3B:
                if stack and stack not in returns:
                    returns.add(stack)
                    for after, parent in sorted(callers[stack]):
                        work.append((after, after & 8192, parent, trail))
            elif op == 0x30:
                for dst in sorted(arcs[pc]):
                    if (dst >> 8) == (rom[arg] & 63):
                        work.append((dst, dst & 8192, stack, trail))
            elif 0x2C <= op <= 0x2F:
                work.append((page | rom[arg], b, stack, trail))
                if op != 0x2F:
                    work.append((after, b, stack, trail))
            else:
                work.append(
                    (
                        after if op <= 0x25 else arg,
                        (pc & 8192) ^ 8192 if op == 0x31 else b,
                        stack,
                        trail,
                    )
                )
        return found, {
            "states": len(seen),
            "depthCuts": len(cuts),
            "holes": [f"{v:04X}" for v in sorted(holes)],
        }

    candidates, _ = walk(False)
    bounded, stats = walk(True)
    print(name, stats, len(bounded), "bounded candidates")

    def witness(pc):
        start = pc & 0x3F00
        tables = [
            f"{i:04X}+{(pc - i - 2) & 255:02X}"
            for i in range(start, start + 256)
            if roles[i] & 1 and rom[i] == 0x30
        ]
        return {
            "pc": f"{pc:04X}",
            "returnedPath": pc in bounded,
            "path": bounded.get(pc) or candidates[pc],
            "dispatch": tables,
            "context": " ".join(
                f"{rom[j]:02X}" if valid[j] else "??"
                for j in (start | ((pc + k) & 255) for k in range(-5, 6))
            ),
            "reconstructed": valid[pc] == 2,
        }

    rows = {}
    full = []
    for op in OPS:
        places = [i for i, b in enumerate(rom) if valid[i] and b == op]
        rows[op] = {
            "known": len(places),
            "reconstructed": sum(valid[i] == 2 for i in places),
            "executed": sum(bool(roles[i] & 1) for i in places),
            "operand": sum(bool(roles[i] & 2) for i in places),
            "lookup": sum(bool(roles[i] & 4) for i in places),
            "unobserved": sum(not roles[i] for i in places),
            "walk": stats,
            "witnesses": [
                witness(i) for i in places if i in candidates and not roles[i] & 1
            ],
            "possible": [
                f"{i:04X}" for i in places if i in candidates and not roles[i] & 1
            ],
        }
        for i in places:
            full.append(
                f"{i:04X}\t{op:02X}\t{valid[i]}\t{roles[i]}\t{int(i in candidates)}"
            )
    (OUT / f"{name}.tsv").write_text(
        "offset\tbyte\tvalid\troles\tpossiblePC\n" + "\n".join(full) + "\n"
    )
    return rows


def probe(op, projection):
    code = f"{op:02x}"
    peer = PAIRS.get(op, 0)
    proc = subprocess.run(
        [OUT / "probe", code, f"{peer:02x}"],
        capture_output=True,
        text=True,
        check=False,
    )
    (OUT / f"{code}.log").write_text(proc.stdout + proc.stderr)
    if proc.returncode:
        raise RuntimeError(f"See {OUT}/{code}.log")
    trace = []
    reasons = collections.Counter()
    for line in proc.stdout.splitlines():
        tag, *parts = line.split()
        if tag == "S":
            reasons[parts[0]] += 1
        if tag == "C":
            cases, retired, stops, self_reads = map(int, parts)
        if tag != "T":
            continue
        (
            edge,
            period,
            phase,
            bus,
            pc,
            events,
            acc,
            flags,
            sp,
            usp,
            page,
            m2,
            f,
            addr,
            data,
            wr,
            bcd,
        ) = parts
        bits = int(events, 16)
        labels = [event for i, event in enumerate(EVENTS) if bits >> i & 1]
        if "answer" in labels:
            labels.append(f"{'W' if int(wr) else 'R'}[{addr}]={data}")
        if labels or int(bcd) in (4, 5):
            trace.append(
                f"{edge:>3} {int(period) + 1}.{int(phase) + 1} {bus}>{pc} {acc} {flags} {sp} {usp} {page} {m2}/{f} "
                + " ".join(labels)
            )
    assert cases == retired + stops and (
        stops == sum(reasons.values())
        if peer
        else stops == 512 and reasons == {"unverified_bus_controls": 1}
    )
    if not peer:
        reasons["unverified_bus_controls"] = stops
    assert retired == (512 if peer else 0)
    assert self_reads == (2 if op == 0x38 else 0)
    if not peer:
        trace.append("  2 stopped before increment — unresolved bus controls")
    if peer:
        if op in (0x3D, 0x3E):
            assert projection["halfCycles"] == [48, None] and int(edge) == 89
        else:
            assert projection["halfCycles"] == [int(edge)] * 2
    else:
        assert projection["effects"] == "8000" and projection["halfCycles"] == [24, 24]
    # Bits 15..0 of the HDL projection are defined at the gate terms.
    # Require the expected downstream terms, even for equal projections.
    assert projection["effects"] == {
        0x33: "b200",
        0x37: "8080",
        0x38: "a010",
        0x39: "8100",
        0x3D: "8020",
        0x3E: "8040",
    }.get(op, "8000")
    description = {
        0x33: "RET · ВВ",
        0x37: "PAGE · УСМ",
        0x38: "DISPATCH · ПК",
        0x39: "BANK · УСП",
        0x3D: "BCDADD · ЦСЛ",
        0x3E: "BCDSUB · ЦВЧ",
    }.get(op, "Unresolved")
    return {
        "description": description,
        "peer": f"{peer:02x}" if peer else None,
        "cases": cases,
        "retired": retired,
        "stops": dict(reasons),
        "selfReads": self_reads,
        "trace": trace,
        "projection": projection,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--opcode", type=lambda s: int(s, 16), choices=OPS)
    parser.add_argument("--hdl", action="store_true")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    projections = project()
    if args.hdl:
        print("PASS 12 HDL control projections, four flag combinations each")
        return
    usage_by_image = (
        {name: usage(name) for name in ("p7", "trainer")} if args.report else {}
    )
    records = {}
    for op in OPS if args.opcode is None else [args.opcode]:
        row = probe(op, projections[op])
        row["rom"] = {name: usage[op] for name, usage in usage_by_image.items()}
        records[f"{op:02x}"] = row
        print(
            f"{op:02X}  peer {row['peer'] or '--'}  {row['retired']}/{row['cases']} retired  {row['stops']}"
        )
    if args.report:
        assert len(records) == 12
        sequences = json.loads((OUT / "sequences.json").read_text())
        aliases = json.loads((OUT / "aliases.json").read_text())
        for code, row in records.items():
            if row["peer"]:
                row["validation"] = aliases[code]
            row["deep"] = sequences[code]
        assert all(
            not row["executed"]
            for rows in usage_by_image.values()
            for row in rows.values()
        )
        markdown = [
            "# Undocumented decoder trials",
            "",
            "| Byte | Candidate | Retired | Guard stops | П7 occurrences | Trainer occurrences |",
            "|---|---|---:|---:|---:|---:|",
        ]
        for code, r in records.items():
            markdown.append(
                f"| {code.upper()} | {r['description']} | {r['retired']} | "
                f"{r['cases'] - r['retired']} | {r['rom']['p7']['known']} | {r['rom']['trainer']['known']} |"
            )
        for code, r in records.items():
            deep = r["deep"]
            markdown.extend(
                [
                    "",
                    "## " + code.upper(),
                    "",
                    f"{deep['count']} sequences per model, {deep['edges']} C edges, {deep['waits']} held ticks.",
                    "",
                    "~~~",
                    *r["trace"],
                    "~~~",
                ]
            )
            for name, rom_usage in r["rom"].items():
                for w in rom_usage["witnesses"]:
                    markdown.append(
                        f"- {name} {' → '.join(w['path'])} · stack walk {w['returnedPath']}"
                    )
        (OUT / "report.md").write_text("\n".join(markdown) + "\n")
        (OUT / "report.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
