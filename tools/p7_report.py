"""Portable per-bit report. Keep observed firmware provenance independent of effects."""

import csv
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from .assembler import decode
from .p7 import DUMPS
from .p7_audit import CASES, OFFSETS, OUT, ROM, VALID, load_base, save
from .p7_crosscheck import fragments
from .p7_evidence import rows


def roles(path):
    data = bytearray(len(ROM))
    for line in Path(path).read_text().splitlines():
        tag, a, r = line.split()
        if tag == "R":
            data[int(a)] |= int(r)
    return data


def windows(code, read, relax=False):
    """Consecutive observed instruction starts, normalized branch/call targets."""
    instructions = list(decode(code))
    for start in range(len(code)):
        i = start
        tokens = []
        targets = {}
        while i < len(code) and read[i] & 1 and len(tokens) < 16:
            op = code[i]
            n = instructions[i][0]
            if (i & 255) + n > 256:
                break
            arg = code[i + 1] if n == 2 else None
            if op < 32 or 0x2C <= op <= 0x30:
                # Match reuse of a target, without assuming matching relocation.
                dest = (
                    (op << 8 | arg)
                    if op < 32
                    else (i & 0x3F00 | arg)
                    if op != 0x30
                    else arg << 8
                )
                arg = targets.setdefault((op < 32, dest), len(targets))
                if op < 32:
                    op = 0
            elif relax:
                # Preserve addressing family and register reuse within a window.
                if op >= 0x40:
                    mask = (
                        3
                        if (op & 0xFC) in (0x58, 0x5C, 0x68, 0x6C)
                        else 15
                        if op & 0x30 == 0
                        else 7
                    )
                    arg = targets.setdefault(
                        ("register", op & mask, mask), len(targets)
                    )
                    op &= ~mask
                elif arg is not None:
                    arg = targets.setdefault(("operand", arg), len(targets))
            tokens.append((op, arg))
            i += n
            if len(tokens) >= 5 and len(set(tokens)) >= 3:
                yield tuple(tokens), start, i
            if op in (0x2F, 0x30, 0x3B) or i % 256 == 0:
                break


def compare_trainer(labels, relax=False):
    other = Path("build/trainer/rom.bin").read_bytes()
    index = defaultdict(list)
    for token, a, _ in windows(other, roles("build/isa-profile/trainer.flow"), relax):
        index[token].append(a)
    best = {}
    for token, a, end in windows(ROM, roles("build/isa-profile/p7.flow"), relax):
        if token not in index:
            continue
        overlap = {labels[p][0] for p in range(a, end) if p in labels}
        for start in overlap:
            for t in index[token]:
                exact = ROM[a:end] == other[t : t + end - a]
                rank = (len(token), exact, -len(index[token]))
                if start in best and rank <= best[start][0]:
                    continue
                best[start] = (
                    rank,
                    {
                        "fragment": start,
                        "p7": a,
                        "trainer": t,
                        "length": end - a,
                        "instructions": len(token),
                        "exact": exact,
                        "matches": len(index[token]),
                        "different": [
                            p for p in range(a, end) if ROM[p] != other[t + p - a]
                        ],
                    },
                )
    if not relax:
        for record in compare_trainer(labels, True):
            record["relaxed"] = True
            best.setdefault(record["fragment"], (None, record))
    return [best[k][1] for k in sorted(best)]


def report():
    def read(name):
        return json.loads((OUT / (name + ".json")).read_text())

    cases = load_base()
    single = read("singles")
    alt = read("replacements")
    pairs = read("pairs")
    checks = read("circuit")
    labels = fragments()
    trainer = compare_trainer(labels)
    assert len(single) == 8 * len(OFFSETS)
    assert len(alt) == 255 * len(
        {r["task"][0] for r in single if r["result"] == "same"}
    )
    good = [r["task"] for r in alt + pairs if r["result"] == "same"]
    assert sorted(good) == sorted(
        r["task"] for r in checks if r["kind"] == "alternative"
    )
    raw = [(DUMPS / name).read_bytes() for name in ("p7-utp.bin", "p7-utp-cut.bin")]
    evidence = list(rows(*raw, ROM, VALID))
    readmap = bytearray(len(ROM))
    for name, row in cases.items():
        if name == "synthetic":
            continue
        for pc, info in row["reads"].items():
            readmap[pc] |= info[0]
    decoded = list(decode(ROM))
    assembly = {}
    for i, r in enumerate(readmap):
        if r & 1 or i == 0x21F8:
            _size, text, manual = decoded[i]
            assembly[f"{i:04X}"] = text + " · " + manual
    trace_changes = {tuple(r["task"]) for r in checks if r.get("unchanged") is False}
    masknames = [
        "trace",
        "visible",
        "guard",
        "changed",
        "timing",
        "budget",
        "same",
        "untested",
        "synthetic",
    ]
    byteset = {}
    for pc, row in enumerate(evidence):
        mask = {name: 0 for name in masknames}
        if VALID[pc] != 2:
            mask["untested"] = 255
        row.update(roles=readmap[pc])
        if VALID[pc] == 2:
            key = f"{pc:04X}"
            byteset[key] = {
                "masks": mask,
                "bits": [],
                "alternatives": [],
                "line": labels[pc][1],
                "fragment": labels[pc][0],
            }
        row.update(mask)
    for item in single:
        pc, value = item["task"]
        b = byteset[f"{pc:04X}"]
        bit = ROM[pc] ^ value
        assert bit == 1 << len(b["bits"])
        for name in masknames:
            if (
                name in item["effects"]
                or (name == "trace" and tuple(item["task"]) in trace_changes)
                or (name == "same" and item["result"] == "same")
                or (name == "synthetic" and item["case"] == "synthetic")
                or (name == "untested" and not readmap[pc])
            ):
                b["masks"][name] |= bit
        b["bits"].append(item)
        evidence[pc].update(b["masks"])
    for task in good:
        if len(task) == 2:
            byteset[f"{task[0]:04X}"]["alternatives"].append(task[1])
    for row in evidence:
        for key in masknames:
            row[key] = f"{row[key]:02X}"
    with (OUT / "map.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=evidence[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(evidence)
    summary = Counter(r["result"] for r in single)
    result = {
        "version": 1,
        "wasm": json.loads(Path("build/browser/machine.json").read_text())["sha256"],
        "research": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "core": subprocess.check_output(
            ["git", "-C", "third_party/dac-emulation", "rev-parse", "HEAD"], text=True
        ).strip(),
        "cut": raw[1].hex(),
        "rom": ROM.hex(),
        "valid": VALID.hex(),
        "roles": readmap.hex(),
        "summary": summary,
        "cold": read("cold"),
        "tested": len(alt),
        "bytes": byteset,
        "assembly": assembly,
        "trainer": trainer,
        "pairs": pairs,
        "checks": checks,
        "workloads": len(cases),
        "contacts": CASES,
    }
    assert all(raw[0][i] == raw[1][i & ~64] for i in range(len(ROM)))
    save("p7-audit.json", result)
    report = [
        "# П7 mutation results",
        "",
        f"{len(cases) - 1} startup and natural workloads plus one synthetic probe.",
        "",
        *(f"- {key} {count}" for key, count in summary.items()),
        "",
        f"{len(alt)} replacements, {len(good)} survivors including pairs, {len(checks)} circuit checks.",
        "",
        "| П7 | Trainer | Instructions | Match |",
        "|---|---|---|---|",
    ]
    for row in trainer:
        report.append(
            f"| {row['p7']:04X} | {row['trainer']:04X} | {row['instructions']} | {'exact' if row['exact'] else 'structural'} |"
        )
    (OUT / "report.md").write_text("\n".join(report) + "\n")
    print(summary, len(trainer), "trainer windows")


if __name__ == "__main__":
    report()
