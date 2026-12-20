"""quorum-v1. Compare observations from three separately executed machines."""

import argparse
import json
import random
import re
import shutil
import subprocess
import time
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from tools import equivalence_decimal as decimal
from tools import equivalence_memory as memory
from tools import quorum_flow, rattle
from tools.equivalence_flow import OPS as FLOW
from tools.equivalence_reference import SELECTORS

OUT = Path("build/quorum")
CORE = Path("third_party/dac-emulation/machines/iskra1256")
PIN = Path("formal/quorum/model.json")
REGISTER = Path("formal/quorum/disagreements.json")
RTL = [
    Path("rtl", name + ".sv")
    for name in ["alu", "control", "datapath", "decimal", "flags", "memory", "p6", "ram"]
]
PROTOCOL = "quorum-v1"
FAMILY = {8: "logic", 13: "memory", 31: "decimal"}
NAMES = ("c", "rattle", "rtl")
SEED = 1256
MEMORY_OPS = tuple(memory.opcodes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fingerprint():
    root = Path("formal/rattle")
    paths = [root / n for n in (".bazelversion", "BUILD.bazel", "MODULE.bazel")]
    for d in ("src", "specs", "proofs"):
        paths.extend(p for p in (root / d).rglob("*") if p.is_file())
    manifest = {str(p): digest(p) for p in paths}
    return sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()


def verify(path):
    pin = json.loads(PIN.read_text())
    if (
        pin["protocol"] != PROTOCOL
        or pin["rattle"] != rattle.PIN
        or pin["sources"] != fingerprint()
        or pin["sha256"] != digest(path)
    ):
        raise ValueError("stale or corrupt Iskra model, reverify and publish a new pin")
    return pin


def inputs():
    files = [
        Path("tools/quorum.py"),
        Path("tools/quorum_flow.py"),
        Path("cosim/quorum_flow.sv"),
        Path("cosim/equivalence_flow.c"),
        *Path("rtl").glob("*.sv"),
        Path("tools/rattle.py"),
        PIN,
        REGISTER,
        Path("cosim/quorum.sv"),
        Path("cosim/quorum.c"),
        Path("cosim/rattle.c"),
        *RTL,
        *CORE.glob("*.h"),
        *(CORE / name for name in ("alu.c", "functional.c", "keyboard.c")),
        *Path("tools").glob("equivalence*.py"),
        Path("tools/cpu_diff.py"),
    ]
    return {str(p): digest(p) for p in files}


def build(dest, functional=CORE / "functional.c", flags=Path("rtl/flags.sv")):
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("rattle", "quorum"):
        subprocess.run(
            [
                "cc",
                "-O2",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                f"-I{CORE}",
                f"cosim/{name}.c",
                functional,
                CORE / "keyboard.c",
                CORE / "alu.c",
                "-o",
                dest / name,
            ],
            check=True,
            timeout=60,
        )
    subprocess.run(
        [
            "iverilog",
            "-g2012",
            "-DISKRA_PACKED",
            "-s",
            "quorum",
            "-o",
            dest / "rtl",
            *(flags if p.name == "flags.sv" else p for p in RTL),
            "cosim/quorum.sv",
        ],
        check=True,
        timeout=60,
    )


def unpack(blob, size, count):
    if len(blob) != size * count:
        raise ValueError(f"incomplete adapter output ({len(blob)} bytes, expected {size * count})")
    return [blob[i : i + size] for i in range(0, len(blob), size)]


def execute(rows, model, dest=OUT, peers=None):
    """peers allows a chain to feed each adapter only its own previous state."""
    width = len(rows[0])
    count = len(rows)
    family = FAMILY[width]
    streams = peers or [rows] * 3
    files = [dest / f"{name}.bin" for name in NAMES]
    for path, stream in zip(files, streams, strict=True):
        if len(stream) != count or any(len(r) != width for r in stream):
            raise ValueError("bad input framing")
        path.write_bytes(b"".join(stream))

    def run(*cmd, data=None):
        return subprocess.check_output(cmd, input=data, timeout=120)

    native = (
        run(dest / "rattle", files[0], "1")
        if width == 8
        else run(dest / "quorum", family, data=files[0].read_bytes())
    )
    pilot = run(model, files[1], "1", *([] if width == 8 else [family + "-v1"]))
    # The strict RTL cannot preflight invalid aliases. These are separate
    # batches, and canonical invalid data stays in decimal-invalid.
    if width == 31 and any(valid(r) != valid(rows[0]) for r in rows):
        raise ValueError("mixed invalid domain")
    if width == 31 and not valid(rows[0]):
        if any(r[1] < 61 for r in rows):
            raise ValueError("mixed invalid domain")
        rtl = [None] * count
    else:
        raw = run("vvp", dest / "rtl", f"+file={files[2]}", f"+kind={width}").splitlines()
        size = {8: 6, 13: 7, 31: 10}[width]
        if len(raw) != count or any(
            len(line) != 2 * size or not re.fullmatch(rb"[0-9a-fA-FxXzZ]+", line) for line in raw
        ):
            raise ValueError("incomplete or malformed RTL output")
        rtl = [
            tuple(
                None if b"x" in pair.lower() or b"z" in pair.lower() else int(pair, 16)
                for pair in (line[i : i + 2] for i in range(0, len(line), 2))
            )
            for line in raw
        ]
    return zip(
        unpack(native, {8: 8, 13: 12, 31: 14}[width], count),
        unpack(pilot, {8: 8, 13: 12, 31: 22}[width], count),
        rtl,
        strict=True,
    )


def valid(row):
    ctrl = row[2]
    n = 8 - (ctrl & 7)
    end = 23 if ctrl & 8 else 31
    return all(b < 160 and b % 16 < 10 for b in row[7 : 7 + n] + row[end - n : end])


def opcode(row):
    return row[0 if len(row) == 8 else 1]


def observations(row, c, r, h):
    """Field tuples have fixed participants. Never drop an unknown signal."""
    op = opcode(row)
    if len(row) == 8:
        yield "pc", (c[:2], r[:2])
        if op < 35:
            for i, key in enumerate(("acc", "w1", "w2", "f", "c4_n", "c8_n")):
                yield key, (c[i + 2], r[i + 2], h[i])
        else:
            for i, key in enumerate(("acc", "w1", "w2")):
                yield key, (c[i + 2], r[i + 2])
            if row[1] != (row[3] + 2) % 256:
                yield "taken", (int(c[1] == row[1]), int(r[1] == row[1]), h[5])
        return
    if len(row) == 31:
        yield "status", (c[0], r[0])
        yield "pc", (c[1:3], r[1:3])
        yield "acc", (c[3], r[3])
        for i, key in enumerate(["w1", "w2"] + [f"ram{j}" for j in range(8)]):
            pair = (c[4 + i], r[4 + i])
            yield key, pair if h is None else (*pair, h[i])
        return
    yield "pc_low", (c[0], r[0])
    yield "page", (c[4], r[4], h[0]) if op == 63 else (c[4], r[4])
    write = op == 37 or op >= 192 or 88 <= op < 96
    access = op not in (35, 63) and not 104 <= op < 112
    arithmetic = op != 63 and (not write or 88 <= op < 96)
    local = not access or (h[0] is not None and h[0] < 16)
    if access:
        yield "address_high", (c[6], r[6], h[0])
        yield "address_low", (c[5], r[5], h[1])
        yield "present", (c[7], r[9])
        yield "write", (int(c[10] == 4), int(r[8] == 2 or r[7] == 5))
        yield "mask", (c[8], r[10], h[5]) if local and write else (c[8], r[10])
        if write:
            yield "write_data", (c[9], r[11], h[6]) if local else (c[9], r[11])
            if c[7]:
                yield "stored", (c[11], r[11], h[6]) if local else (c[11], r[11])
    for i, key in enumerate(("acc", "w1", "w2"), 1):
        pair = (c[i], r[i])
        yield key, (*pair, h[i + 1]) if arithmetic and local and (i != 1 or not write) else pair


def verdict(values):
    if None in values:
        return "unknown"
    if len(values) == 2:
        return "two_way" if values[0] == values[1] else "pair_mismatch"
    a, b, d = values
    if a == b == d:
        return "unanimous"
    if a == b:
        return "rtl_outlier"
    if a == d:
        return "rattle_outlier"
    return "c_outlier" if b == d else "all_different"


def mutate(path, out, old, new):
    source = path.read_text()
    if source.count(old) != 1:
        raise ValueError(f"review mutation of {path}")
    out.write_text(source.replace(old, new))


def negative(model, local):
    faults = OUT / "faults"
    faults.mkdir(exist_ok=True)
    mutate(CORE / "functional.c", faults / "functional.c", "a + operand >= 256", "a + operand > 256")
    mutate(Path("rtl/flags.sv"), faults / "flags.sv", "clear_n[1],d2,w2", "clear_n[1],~d2,w2")
    # Keep one mutated adapter per run.
    trials = []
    for side in ("c", "rtl"):
        root = faults / side
        build(
            root,
            **({"functional": faults / "functional.c"} if side == "c" else {"flags": faults / "flags.sv"}),
        )
        trials.append((side, bytes([32, 252, 58, 155, 4, 0, 0, 0]), model, root, "w2"))
    if local:
        # Change only the driver in an isolated copy. The verified branch
        # function still has to meet its contract when fed the wrong W1.
        work = faults / "pilot"
        for folder in ("src", "specs", "proofs"):
            shutil.copytree(rattle.PILOT / folder, work / folder, dirs_exist_ok=True)
        for file in ("BUILD.bazel", ".bazelversion"):
            shutil.copy(rattle.PILOT / file, work)
        mutate(
            rattle.PILOT / "MODULE.bazel",
            work / "MODULE.bazel",
            "../../../rattle/rattle",
            str(rattle.FORK / "rattle"),
        )
        main = work / "src/main.rt"
        mutate(main, main, "cpu::branch(op, b, p, i, a, z, c)", "cpu::branch(op, b, p, i, a, !z, c)")
        subprocess.run(["bazel", "build", "//:iskra"], cwd=work, check=True, timeout=600)
        trials.append(("rattle", bytes([45, 99, 0, 0, 0, 1, 0, 0]), work / "bazel-bin/iskra", OUT, "taken"))
    detected = []
    for side, row, binary, root, key in trials:
        values = dict(observations(row, *next(execute([row], binary, root))))[key]
        if verdict(values) != side + "_outlier":
            raise ValueError(f"missed {side} {key} fault {values}")
        detected.append(side)
    if not local:
        row = bytes([45, 99, 0, 0, 0, 1, 0, 0])
        c, r, h = next(execute([row], model))
        altered = r[:1] + bytes([2]) + r[2:]
        if verdict(dict(observations(row, c, altered, h))["taken"]) != "rattle_outlier":
            raise ValueError("missed injected Rattle output")
        detected.append("rattle-output")
    print("Detected faults", detected)
    return detected


def corpus(family, small):
    rng = random.Random(SEED)
    if family == "logic":
        if not small:
            yield from rattle.vectors()
        else:
            for op in SELECTORS:
                for flags in range(4):
                    for i in range(256):
                        yield bytes([op, (-i) % 256, i % 64, 254 + i % 2, i, flags & 1, flags >> 1, i % 2])
    elif family == "decimal":
        for i, row in enumerate(decimal.vectors()):
            selected = not small or i % 10000 < 96 or row[2] not in (7, 15, 135, 143) or 255 in row[7:]
            if selected and (valid(row) or row[1] >= 61):
                yield row
    elif family == "memory":
        for i, row in enumerate(memory.vectors()):
            if not small or i >= 131072 or i % 129 < 2:
                yield row
    for _ in range(512 if small else 8192):
        a, b, pc, z, c = [rng.randrange(n) for n in (256, 256, 256, 2, 2)]
        if family == "logic":
            yield bytes([rng.choice(tuple(SELECTORS)), b, a % 64, pc, a, z, c, rng.randrange(2)])
        elif family == "decimal":
            cells = bytes(rng.randrange(10) * 16 + rng.randrange(10) for _ in range(24))
            yield bytes([1, rng.choice(decimal.OPS), b, pc, a % 64, z, c]) + cells
        else:
            op = rng.choice(MEMORY_OPS)
            ptr = rng.randrange(256)
            page = rng.randrange(16)
            cell = ptr if not page and ptr == 24 + op % 8 else rng.randrange(256)
            yield bytes([1, op, b, pc, a, z, c, page, *rng.randbytes(2), ptr, cell, 4])


def firmware():
    from tools.cpu_diff import sample
    from tools.equivalence_coverage import firmware as profile

    if profile(rattle.revision(CORE))[0] is None:
        raise ValueError("refresh firmware profile with make cpu-decimal")
    folder = Path("build/isa-profile")
    wanted = {tuple(x) for x in json.loads(Path("build/accuracy/decimal.json").read_text())}
    seen = set()
    sessions = json.loads((folder / "sessions.json").read_text())
    for name in [*sessions, "trainer boot", "p7 boot"]:
        lines = (folder / (name + ".samples")).read_text().splitlines()[:-1]
        for chunk in (folder / (name + ".loops")).read_text().split("@\n")[1:]:
            trace = chunk.splitlines()
            if any((name, line) in wanted for line in trace):
                lines.extend(trace)
        for line in lines:
            s, _, _, _, events = sample(line)
            op = events[0].value
            arg = events[1].value if len(events) > 1 and events[1].kind == 1 else 0
            if op in SELECTORS:
                yield bytes([op, arg, s.pc >> 8, s.pc & 255, s.a, s.w1, s.w2, 0])
            elif op in decimal.OPS:
                cells = bytearray(24)
                for e in events:
                    if e.kind == 3:
                        cells[e.addr] = e.value
                row = bytes([1, op, s.a, s.pc & 255, s.pc >> 8, s.w1, s.w2]) + cells
                if valid(row):
                    if (name, line) in wanted:
                        seen.add((name, line))
                    yield row
            elif op in MEMORY_OPS:
                reads = [e.value for e in events if e.kind == 3]
                ptr = reads[0] if reads else 0
                # A store trace lacks the overwritten byte. Use a synthetic
                # prior byte, preserving an aliased pointer if applicable.
                cell = reads[-1] if reads else 0xA5
                yield bytes(
                    [
                        1,
                        op,
                        arg,
                        s.pc & 255,
                        s.a,
                        s.w1,
                        s.w2,
                        s.page,
                        s.addr & 255,
                        s.addr >> 8,
                        ptr,
                        cell,
                        s.size // 1024,
                    ]
                )
    if not wanted or wanted != seen or {sample(line)[0].pc for _, line in seen} != {0x1125, 0x7A1}:
        raise ValueError("incomplete W2 firmware evidence")


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def firmware_hashes():
    root = Path("build/isa-profile")
    paths = [root / "sessions.json", root / "provenance.json", Path("build/accuracy/decimal.json")]
    for name in [*json.loads((root / "sessions.json").read_text()), "trainer boot", "p7 boot"]:
        paths.extend(root / (name + suffix) for suffix in (".samples", ".loops"))
    return {str(p): digest(p) for p in paths}


def identity():
    return {
        "iskra": rattle.revision(Path.cwd()),
        "core": rattle.revision(CORE),
        "protocol": PROTOCOL,
        "model": json.loads(PIN.read_text()),
        "sources": fingerprint(),
        "hashes": inputs(),
    }


def required_fields(op):
    """Minimum independently observable fields across the mandatory fixtures."""
    if op in FLOW:
        return quorum_flow.FIELDS
    if op in SELECTORS:
        return {"acc", "w1", "w2", "f", "c4_n", "c8_n"} if op < 35 else {"taken"}
    if op in decimal.OPS:
        return {"w1", "w2", *(f"ram{i}" for i in range(8))}
    if op == 63:
        return {"page"}
    address = {"address_low", "address_high"}
    write = address | {"mask", "stored", "write_data"}
    if op == 37 or op >= 192:
        return write
    if 88 <= op < 96:
        return write | {"w1", "w2"}
    return {"acc", "w1", "w2"} | (set() if op == 35 or 104 <= op < 112 else address)


class Runner:
    def __init__(self, model, task):
        self.model = model
        self.report = dict(
            identity(), task=task, seed=SEED, status="incomplete", counts=Counter(), opcodes={}, mismatches=0
        )
        self.exceptions = json.loads(REGISTER.read_text())
        self.used = set()
        self.corpus_hash = sha256()

    def compare(self, row, result, history=()):
        op = f"{opcode(row):02x}"
        item = self.report["opcodes"].setdefault(op, {"cases": 0, "three": Counter(), "pair": Counter()})
        item["cases"] += 1
        self.corpus_hash.update(bytes([len(row)]) + row)
        differences = {}
        for key, values in observations(row, *result):
            decision = verdict(values)
            self.report["counts"][decision] += 1
            if decision in ("two_way", "unanimous"):
                item["three" if len(values) == 3 else "pair"][key] += 1
                continue
            entry = {
                "row": row.hex(),
                "field": key,
                "verdict": decision,
                "values": [v.hex() if isinstance(v, bytes) else v for v in values],
            }
            for i, known in enumerate(self.exceptions):
                if known.get("reason") and known.get("question") and known["case"] == entry:
                    self.used.add(i)
                    break
            else:
                differences[key] = entry
        if differences:
            self.report["mismatches"] += 1
            path = OUT / ("case-" + sha256(row).hexdigest() + ".json")
            save(
                path,
                {
                    "protocol": PROTOCOL,
                    "row": row.hex(),
                    "history": history,
                    "outputs": {n: list(v) if v is not None else None for n, v in zip(NAMES, result)},
                    "differences": differences,
                    "iskra": self.report["iskra"],
                    "core": self.report["core"],
                    "model": self.report["model"],
                    "replay": f"make quorum-replay CASE={path}",
                },
            )
            raise ValueError(f"unexpected disagreement, make quorum-replay CASE={path}")

    def batches(self, rows):
        groups = defaultdict(list)

        def flush(group):
            for row, result in zip(group, execute(group, self.model), strict=True):
                self.compare(row, result)
            group.clear()

        for row in rows:
            group = groups[len(row), len(row) == 31 and not valid(row)]
            group.append(row)
            if len(group) == 8192:
                flush(group)
        for group in groups.values():
            if group:
                flush(group)

    def chains(self, count):
        rng = random.Random(SEED)
        for depth in (1, 6):
            # The sequencer supplies a fixed instruction stream. Only ACC
            # and flags propagate from each individual implementation.
            initial = [bytes([a % 256, 0, 0]) for a in range(count)]
            states = [initial] * 3
            history = [[] for _ in initial]
            for i in range(depth + 1):
                codes = [
                    (46, 174)
                    if i == depth
                    else (32, 128)
                    if depth == 1
                    else (rng.randrange(32, 35), rng.randrange(256))
                    for _ in initial
                ]
                streams = [
                    [
                        bytes([op, arg, 58, 155 + 2 * i]) + state + b"\0"
                        for (op, arg), state in zip(codes, peer)
                    ]
                    for peer in states
                ]
                states = [[], [], []]
                for j, result in enumerate(execute(streams[0], self.model, peers=streams)):
                    row = streams[0][j]
                    self.compare(row, result, history[j])
                    history[j].append(row.hex())
                    if i < depth:
                        a, b, h = result
                        for seq, value in zip(states, (a[2:5], b[2:5], bytes(h[:3]))):
                            seq.append(value)

    def finish(self):
        if self.report["task"] in ("all", "ci"):
            expected = set(FLOW) | set(SELECTORS) | set(memory.opcodes()) | set(decimal.OPS)
            got = {int(op, 16) for op, item in self.report["opcodes"].items() if item["three"]}
            if got != expected or self.used != set(range(len(self.exceptions))):
                raise ValueError("missing three-way cases or stale exceptions")
            for op in expected:
                fields = self.report["opcodes"][f"{op:02x}"]["three"]
                if not required_fields(op).issubset(fields):
                    raise ValueError(f"missing required component for {op:02x}")
        if not self.report["counts"]:
            raise ValueError("empty corpus")
        self.report.update(status="passed", corpus=self.corpus_hash.hexdigest(), reviewed=sorted(self.used))


def current(report):
    return (
        report["status"] == "passed"
        and all(report.get(k) == v for k, v in identity().items())
        and all(
            Path(p).is_file() and digest(Path(p)) == value
            for p, value in report.get("firmware_hashes", {}).items()
        )
    )


def summarize(report):
    from tools import rtl_formal

    formal = rtl_formal.index(report["iskra"])
    if formal:
        report["rtl_formal"] = formal
    else:
        report.pop("rtl_formal", None)
    save(OUT / "report.json", report)
    lines = [
        "# Iskra three-way verification",
        "",
        f"{report['task']} — {report['status']}",
        "",
        "Three-way fields compare independent component outputs. Other fields compare C and Rattle.",
        "No row establishes full RTL retirement. Memory data uses the local 4 KiB board.",
        "Canonical invalid digits are outside the domain. Invalid aliases use two implementations.",
        "",
    ]
    if formal:
        lines += ["[Separate RTL assertions and equivalence](../rtl-formal/report.md) "
                  "do not add votes.", ""]
    if "stack" in report:
        lines += [f"Stack sequences: {report['stack']['sequences']}. "
                  f"Stale returns characterized separately: {len(report['stack']['stale_returns'])}.", ""]
    if "lookup" in report:
        lines += [f"Lookup sequences: {report['lookup']['sequences']}. "
                  "Invalid page pairs are separate from valid three-way steps.", ""]
    lines += ["| Opcode | Cases | Three-way fields | Two-way fields |", "|---|---:|---|---|"]
    for op, item in sorted(report["opcodes"].items()):
        fields = [", ".join(sorted(item[k])) or "—" for k in ("three", "pair")]
        lines.append(f"| {op} | {item['cases']} | {fields[0]} | {fields[1]} |")
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print(report["status"], len(report["opcodes"]), "encodings", dict(report["counts"]))


def restore():
    pin = json.loads(PIN.read_text())
    path = OUT / "iskra-x86_64-linux"
    if not path.exists() or digest(path) != pin["sha256"]:
        url = f"https://github.com/ddanila/iskra-1256/releases/download/{pin['tag']}/{pin['asset']}"
        tmp = path.with_suffix(".download")
        subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", tmp, url], check=True, timeout=100)
        verify(tmp)
        tmp.replace(path)
    verify(path)
    path.chmod(0o755)
    return path


def replay(row, model):
    if (
        len(row) not in FAMILY
        or len(row) == 8
        and (opcode(row) not in SELECTORS or row[2] >= 64)
        or len(row) != 8
        and row[0] != 1
        or len(row) == 31
        and (opcode(row) not in decimal.OPS or row[4] >= 64)
        or len(row) == 13
        and opcode(row) not in memory.opcodes()
    ):
        raise ValueError("invalid replay record")
    result = next(execute([row], model))
    print("input", row.hex())
    for name, output in zip(NAMES, result):
        print(name, output)
    for field, values in observations(row, *result):
        print(field, verdict(values), values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "task", choices=["all", "ci", "stack", "lookup", "report", "restore", "negative", "replay", "firmware", *FAMILY.values()]
    )
    parser.add_argument("--case", type=Path)
    args = parser.parse_args()
    task = args.task
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "report.json"
    if task == "report":
        report = json.loads(path.read_text())
        if not current(report):
            raise ValueError("incomplete or stale evidence, rerun quorum")
        summarize(report)
        return
    if task == "restore":
        restore()
        return
    model = OUT / "iskra-x86_64-linux"
    if task != "ci" and not model.exists():
        model = rattle.BINARY
    if task in ("negative", "replay"):
        verify(model)
        build(OUT)
        if task == "negative":
            negative(model, True)
        else:
            case = json.loads(args.case.read_text())
            if case["protocol"] in ("stack-v1", "lookup-v1"):
                initial = case["initial"]
                initial[4] = {int(k): v for k, v in initial[4].items()}
                quorum_flow.run(Runner(model, task), OUT, CORE, case["protocol"].split("-")[0], [initial])
                return
            if case["protocol"] != PROTOCOL:
                raise ValueError("unsupported case")
            for step in [*case.get("history", []), case["row"]]:
                replay(bytes.fromhex(step), model)
        return

    start = time.monotonic()
    q = Runner(model, task)
    try:
        verify(model)
        build(OUT)
        if task in ("ci", "all"):
            q.report["mutations"] = negative(model, False)
        if task in ("ci", "all", "stack"):
            quorum_flow.run(q, OUT, CORE, "stack")
        if task in ("ci", "all", "lookup"):
            quorum_flow.run(q, OUT, CORE, "lookup")
        for family in FAMILY.values():
            if task in ("ci", "all", family):
                q.batches(corpus(family, task == "ci"))
                print(family, "complete", flush=True)
        if task in ("logic", "ci", "all"):
            q.chains(256 if task == "ci" else 1024)
        if task in ("firmware", "all"):
            prior = sum(item["cases"] for item in q.report["opcodes"].values())
            q.report["firmware_hashes"] = firmware_hashes()
            q.batches(firmware())
            q.report["firmware"] = sum(item["cases"] for item in q.report["opcodes"].values()) - prior
        if identity() != {
            k: q.report[k] for k in ("iskra", "core", "protocol", "model", "sources", "hashes")
        }:
            raise ValueError("inputs changed during quorum run")
        q.finish()
    except Exception as error:
        q.report["error"] = str(error)
        if q.report["mismatches"]:
            q.report["status"] = "failed"
        raise
    finally:
        q.report["seconds"] = round(time.monotonic() - start, 3)
        summarize(q.report)


if __name__ == "__main__":
    main()
