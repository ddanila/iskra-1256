"""Check decimal, arithmetic, RAM, logic and branch projections against pinned C and settled RTL."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import threading
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

from tools import equivalence_flow as flow, rattle, equivalence_memory as memory, equivalence_decimal as decimal
from tools.equivalence_reference import BRIDGE, OUT, SELECTORS, SPEC, generate, replay

CORE = Path("third_party/dac-emulation/machines/iskra1256")
EVIDENCE = OUT / "evidence"
RTL = ["p6.sv", "control.sv", "alu.sv", "datapath.sv", "flags.sv"]
HARNESS = Path("cosim/equivalence.c")
MITER = Path("cosim/equivalence.sv")
CBMC = os.environ.get("CBMC", "cbmc")
# Only the stable pins at the D10 sampling edge are in the SAT domain.
EVENTS = "posedge clk or negedge set_n or negedge clear_n"


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"expected exactly one occurrence of {old!r}")
    return text.replace(old, new)


def record(op, values):
    """Match the eight-byte Rattle driver protocol. Sliced-out inputs default to zero."""
    return bytes([op] + [values.get(k, 0) for k in ("arg", "page", "offset", "acc", "z", "c", "cn")]).hex(" ")


def c_input(op, trace):
    inputs = {}
    for step in trace:
        if (step.get("assignmentType") == "variable" and
                step.get("sourceLocation", {}).get("function") == "main" and
                step.get("lhs") in {"page", "offset", "arg", "acc", "z", "c", "cn"}):
            inputs[step["lhs"]] = int(step["value"]["binary"], 2)
    return record(op, inputs)


def c_proof(case, op, kind, core=CORE, fault=None, evidence=EVIDENCE):
    """A second call with a sentinel at the end witnesses non-vacuity."""
    label = case["name"]
    defines = [f"-DOP={op}"]
    required = {"retire", "state", "registers", "io", "storage"}
    sources = [core / "functional.c", core / "keyboard.c"]
    if kind == "pins":
        defines.append(f"-DSELECTOR={SELECTORS[op]}")
        sources = [core / "alu.c"]
        required = {"pins"}
    if kind == "trainer":
        defines.append("-DTRAINER")
        required.add("trainer")
    harness = HARNESS
    backend = "--z3"
    if kind in memory.FAMILIES:
        # Keep the byte array symbolic. Splitting observation entries into
        # fields makes the built-in array solver expand the trace.
        backend = "--no-array-field-sensitivity"
        harness = Path("cosim/equivalence_memory.c")
        defines.append(f"-DCOUNT={memory.FAMILIES[kind][1]}")
        required.add("transactions")
    cmd = [CBMC, harness, *sources, f"-I{core}", f"-I{OUT}", *defines,
           backend, "--bounds-check", "--pointer-check", "--signed-overflow-check",
           "--unwind", "1", "--unwinding-assertions", "--arrays-uf-always",
           "--slice-formula", "--trace", "--json-ui"]
    case["solver"] = "Z3" if backend == "--z3" else "CBMC SAT"
    if fault and kind in memory.FAMILIES:
        names = ["retire", "state", "registers", "io", "storage", "transactions"]
        cmd += ["--property", f"main.assertion.{1 + names.index(fault)}"]
        required = {fault}
    for reach in ([False] if fault else [False, True]):
        attempt = cmd + (["-DREACH"] if reach else [])
        sentinel = reach and kind in memory.FAMILIES
        if sentinel:
            attempt += ["--property", "main.assertion.7"]
        run = subprocess.run(attempt, capture_output=True, timeout=90, check=False)
        log = evidence / (label + (".reach.json" if reach else ".json"))
        log.write_bytes(run.stdout)
        if run.stderr:
            log.with_suffix(".stderr").write_bytes(run.stderr)
        messages = json.loads(run.stdout)
        props = [p for msg in messages for p in msg.get("result", [])]
        failed = [p for p in props if p["status"] != "SUCCESS"]
        main = {p["description"] for p in props if p["property"].startswith("main.assertion.")}
        wanted = "reachable" if reach else fault
        status = "failure" if wanted else "success"
        for p in failed:
            if p.get("trace"):
                key = "witness" if reach else "counterexample"
                if kind in memory.FAMILIES:
                    values = {s["lhs"]: int(s["value"]["binary"], 2) for s in p["trace"]
                              if s.get("sourceLocation", {}).get("function") == "main" and
                              s.get("lhs") in {"op", "arg", "offset", "acc", "page", "ptr", "cell",
                                               "latch", "z", "c", "kib", "index", "bank_page"}
                              and s.get("value", {}).get("binary")}
                    case[key] = values
                else:
                    case[key] = c_input(op, p["trace"])
        if (run.returncode != (10 if wanted else 0) or (not sentinel and not required <= main) or
                not any(msg.get("cProverStatus") == status for msg in messages) or
                [p["description"] for p in failed] != ([wanted] if wanted else []) or
                any(p["status"] != "FAILURE" or not p.get("trace") for p in failed)):
            raise ValueError(f"unexpected CBMC result in {log}: {[p['property'] for p in failed]}")
        # Retain property verdicts and the compact witness. Large raw traces
        # are useful only when an unexpected failure needs investigation.
        log.write_text(json.dumps({p["property"]: p["status"] for p in props}, indent=2))
        if not reach:
            case["assertions"] = sorted(required)


def rtl_input(op, path, capture):
    signals = json.loads(path.read_text())["signal"]
    values = {}
    for s in signals:
        if s["name"] in ("arg", "acc", "z", "c", "cn"):
            bits = s["data"][1] if "data" in s else s["wave"][1]
            values[s["name"]] = int(bits, 2)
        elif capture and s["name"] in ("flags.d10a.q", "flags.d10b.q"):
            values["c" if "d10a" in s["name"] else "z"] = int(s["wave"][0], 2)
    return record(op, values)


def rtl_proof(case, op, kind, rtl=Path("rtl"), fault=False):
    label = case["name"]
    # Yosys cannot infer the two asynchronous controls with their X conflict.
    # Preserve the entire decision tree, specializing just the event list.
    flags = (rtl / "flags.sv").read_text()
    sampled = OUT / "sampled.sv"
    sampled.write_text(replace_once(flags, EVENTS, "posedge clk"))
    paths = [OUT / "reference.sv", *(rtl / f for f in RTL[:-1]), sampled, MITER]
    seq = kind in ("capture", "trainer")
    options = f"-seq {2 if seq else 1} -set op {op} -show-inputs"
    if seq:
        options += " -set cn 0"
    if kind == "trainer":
        options += " -set arg 128"
    log = EVIDENCE / f"{label}.log"
    model = EVIDENCE / f"{label}.json"
    model.unlink(missing_ok=True)
    prove = f"-prove {kind}_bad 0 -verify -dump_json {model}"
    script = (f"read_verilog -sv {' '.join(map(str, paths))}; prep -top equivalence -flatten; "
              f"opt; check -assert; sat {options}; sat {options} {prove}" +
              (" -prove-skip 1" if seq else ""))
    run = subprocess.run(["yosys", "-ql", log, "-p", script], capture_output=True, timeout=60, check=False)
    content = log.read_text()
    case["property"] = kind + "_bad == 0"
    if model.exists():
        case["counterexample"] = rtl_input(op, model, seq)
    if ("SAT solving finished - model found:" not in content or
            (fault and (run.returncode != 1 or not model.exists() or
                        "SAT proof finished - model found: FAIL!" not in content)) or
            (not fault and (run.returncode or "SAT proof finished - no model found: SUCCESS!" not in content))):
        raise ValueError(f"unexpected SAT result in {log}: {run.stderr.decode()[-300:]}")


def positive(check, c, rtl):
    for op, selector in SELECTORS.items():
        if c:
            check(f"c-step-{op:02x}", c_proof, op, "state")
            if selector:
                check(f"c-pins-{op:02x}", c_proof, op, "pins")
        if rtl:
            if selector:
                check(f"rtl-logic-{op:02x}", rtl_proof, op, "logic")
                check(f"rtl-capture-{op:02x}", rtl_proof, op, "capture")
            else:
                check(f"rtl-branch-{op:02x}", rtl_proof, op, "branch")
    if c:
        check("c-trainer", c_proof, 32, "trainer")
    if rtl:
        check("rtl-trainer", rtl_proof, 32, "trainer")


def memory_checks(check, task, c, rtl):
    if c:
        for name, (op, _) in memory.FAMILIES.items():
            if task == "arithmetic" and name not in ("addi", "k"):
                continue
            check("c-memory-" + name, c_proof, op, name)
    if rtl:
        check("rtl-arithmetic", memory.rtl_proof, "binary_proof")
        if task != "arithmetic":
            check("rtl-address", memory.rtl_proof, "address_proof")
            check("rtl-memory", memory.rtl_proof, "memory_proof")
            for boards in (2, 4, 8, 16):
                check(f"rtl-boards-{boards}", memory.rtl_proof, "memory_proof", boards)


# Edits of functional.c that a proof must reject, with the failing property.
MEMORY_FAULTS = [
    ("carry", "addi", "a + b >= 256", "a + b > 256", "state"),
    ("borrow", "sub-b", "a >= b : a + b", "a > b : a + b", "state"),
    ("address", "direct-add", "m->address = operand;", "m->address = operand ^ 1;", "registers"),
    ("page", "add-byte", "(m->page << 8)", "(m->page << 7)", "registers"),
    ("mask", "store-low", "15u << shift : 255", "255u : 255", "transactions"),
    ("isolation", "store-byte", "if (local) m->ram", "if (true) m->ram", "storage"),
    ("preserve", "store-high", "value & ~(15u << shift)", "0", "storage"),
]


def memory_negative(check):
    for name, family, old, new, fault in MEMORY_FAULTS:
        root = OUT / ("fault-" + name)
        root.mkdir(exist_ok=True)
        for src in [*CORE.glob("*.h"), CORE / "keyboard.c"]:
            shutil.copyfile(src, root / src.name)
        (root / "functional.c").write_text(replace_once((CORE / "functional.c").read_text(), old, new))
        check("reject-memory-" + name, c_proof, memory.FAMILIES[family][0], family, root, fault)


# The same for the instruction proofs. The name tells C from Verilog.
FAULTS = [
    ("c-carry", 32, "pins", "alu.c", "full < 256", "full >= 256"),
    ("c-stale", 32, "state", "functional.c", "m->w2 = op == I_XOR", "if (0) m->w2 = op == I_XOR"),
    ("c-threshold", 32, "state", "functional.c", "a + operand >= 256", "a + operand > 256"),
    ("c-bw2", 46, "state", "functional.c", "I_BW2 ? m->w2", "I_BW2 ? !m->w2"),
    ("c-wrap", 45, "state", "functional.c", "next = iskra_next(pc, 2);", "next = pc + 2;"),
    ("c-acc", 44, "state", "functional.c", "if (op != I_JMP) m->acc", "if (op == I_JMP) m->acc"),
    ("rtl-carry", 32, "logic", "alu.sv", "cout_n = ~c[4]", "cout_n = c[4]"),
    ("rtl-stale", 32, "capture", "flags.sv", "clear_n[1],d2,w2", "clear_n[1],w2,w2"),
    ("rtl-bw2", 46, "branch", "datapath.sv", "~d1[14] & w2", "~d1[14] & ~w2"),
    ("rtl-select", 32, "logic", "datapath.sv", "assign s[3]=minus_n", "assign s[3]=~minus_n"),
]


def negative(check):
    # Mutations live in isolated copies, including the header used by functional.c.
    for name, op, kind, filename, old, new in FAULTS:
        root = OUT / name
        root.mkdir(exist_ok=True)
        is_c = name.startswith("c-")
        files = [*CORE.glob("*.h"), *(CORE / f for f in ("alu.c", "functional.c", "keyboard.c"))] if is_c else [
            Path("rtl") / f for f in RTL]
        for path in files:
            shutil.copyfile(path, root / path.name)
        path = root / filename
        path.write_text(replace_once(path.read_text(), old, new))
        check("reject-" + name, c_proof if is_c else rtl_proof, op, kind, root, kind)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_report(report):
    (EVIDENCE / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    lines = ["# Iskra instruction equivalence", "", report["status"], "",
             report["domain"], "", f'Iskra `{report["iskra"]}`, core `{report["core"]}`, '
             f'Rattle `{rattle.PIN}`', "", f'Executable replay requested: {report["pilot"]}', "",
             "| Check | Result | Seconds | Counterexample |", "|---|---|---:|---|"]
    for row in report["checks"]:
        lines.append(f'| {row["name"]} | {row["status"]} | {row["seconds"]:.2f} | '
                     f'{row.get("counterexample", "")} |')
        if "error" in row:
            lines.extend(["", row["error"]])
    lines.extend(["", "Tool versions, input hashes and reachability results are in report.json."])
    (EVIDENCE / "report.md").write_text("\n".join(lines) + "\n")


def timeout_evidence(item, error, folder):
    item.update(failure="timeout", command=list(map(str, error.cmd)), limit=error.timeout)
    for stream in ("stdout", "stderr"):
        data = getattr(error, stream)
        if data:
            raw = data.encode() if isinstance(data, str) else data
            # A single failed array trace can be several gigabytes.
            item[stream + "Bytes"] = len(raw)
            (folder / f"{item['name']}.partial.{stream}").write_bytes(raw[:2**20])


def benchmark(label):
    cases = {f"c-step-{op:02x}": (op, "state") for op in SELECTORS}
    cases.update({f"c-pins-{op:02x}": (op, "pins") for op in SELECTORS if SELECTORS[op]})
    cases.update({f"c-memory-{name}": (op, name) for name, (op, _) in memory.FAMILIES.items()})
    cases["c-trainer"] = (32, "trainer")
    if label not in cases:
        raise ValueError(f"Unknown proof {label}. Choose from {', '.join(cases)}")
    generate()
    if label.startswith("c-memory-"):
        memory.generate()
    folder = OUT / "benchmark"
    folder.mkdir(exist_ok=True)
    item = dict(name=label, versions=[subprocess.check_output([tool, "--version"], text=True).strip()
                                      for tool in (CBMC, "z3")])
    start = time.monotonic()
    try:
        c_proof(item, *cases[label], evidence=folder)
        item["status"] = "passed"
    except subprocess.TimeoutExpired as error:
        timeout_evidence(item, error, folder)
        raise
    finally:
        item["seconds"] = time.monotonic() - start
        print(json.dumps(item, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["reference", "c", "rtl", "negative", "report", "ci",
                                         "arithmetic", "memory", "coverage", "decimal", "decimal-digit",
                                         "decimal-step", "decimal-rtl", "decimal-invalid", "decimal-firmware"])
    parser.add_argument("--standalone", action="store_true", help="use AnTT and native vectors without Bazel")
    parser.add_argument("--case", help="time one named C proof and reachability witness")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    args = parser.parse_args()
    if args.case:
        if args.task != "c" or not args.standalone:
            parser.error("--case requires c --standalone")
        return benchmark(args.case)
    task = args.task
    if task in ("decimal-invalid", "decimal-firmware"):
        decimal.local(task, CORE)
        return
    if task == "coverage":
        from tools.equivalence_coverage import coverage
        coverage()
        return
    pilot = not args.standalone
    if task == "ci" and pilot:
        parser.error("CI must use --standalone")
    c = task not in ("reference", "rtl", "decimal-rtl", "decimal-digit")
    rtl = task not in ("reference", "c", "decimal-step")
    focused = task.startswith("decimal")
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    for file in EVIDENCE.iterdir():
        if file.is_file() and file.name.startswith(("report.", "coverage.", "c-", "rtl-", "reject-")):
            file.unlink()
    report = dict(iskra=rattle.revision(Path.cwd()), core=rattle.revision(CORE),
                  rattle=rattle.PIN, task=task, pilot=pilot, checks=[], versions={}, hashes={},
                  status="FAILED", domain="Valid one- or two-byte fetch, six-bit page, byte PC and ACC, arbitrary W1/W2. "
                  "Settled binary pins, literal Cn low, /232 sampling outside IV.t2 with overrides inactive. "
                  "C capacities 4/8/16/32/48/64 KiB. RTL covers datapath, ARITHMETIC_C4=1, capture, "
                  "branch decisions, address ports and six-edge packed byte transactions. "
                  "4 KiB local, selection only for up to 16 boards. Decimal arithmetic requires valid "
                  "participating BCD digits. Invalid aliases are rejected before writes by C. "
                  "RTL TIMED=1 trial=0, 16 samples arbitrary valid data, 32 with zero data.")

    lock = threading.Lock()
    stopped = threading.Event()

    def check(name, fn, *params):
        # One cause tends to fail every proof, slowly and with huge traces.
        if stopped.is_set():
            return
        item = {"name": name, "status": "FAILED"}
        start = time.monotonic()
        try:
            fn(item, *params)
            item["status"] = "rejected mutation" if name.startswith("reject-") else "passed"
        except Exception as error:
            stopped.set()
            item["error"] = str(error)
            if isinstance(error, subprocess.TimeoutExpired):
                timeout_evidence(item, error, EVIDENCE)
            elif "counterexample" in item:
                item["failure"] = "counterexample"
            elif isinstance(error, (OSError, subprocess.CalledProcessError)):
                item["failure"] = "tool error"
            else:
                item["failure"] = "verification error"
            raise
        finally:
            item["seconds"] = time.monotonic() - start
            print(f'{name}: {item["status"]} ({item["seconds"]:.2f}s)', flush=True)
            with lock:
                report["checks"].append(item)
                write_report(report)
                if item["status"] == "FAILED" and report["hashes"]:
                    from tools.equivalence_coverage import coverage
                    coverage()

    def prepare(item):
        tools = [["cc", "--version"], ["iverilog", "-V"]]
        if c:
            tools.extend([[CBMC, "--version"], ["z3", "--version"]])
        if rtl:
            tools.append(["yosys", "-V"])
        for cmd in tools:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            report["versions"][cmd[0]] = result.stdout.splitlines()[0]
        if c and report["versions"][CBMC].split()[0] != "6.6.0":
            raise ValueError("use CBMC 6.6.0")
        generate()
        memory.generate()
        decimal.generate()
        sources = [Path("formal/rtl/lookup.sv"), Path("formal/rtl/flow.sv"), Path("tools/rtl_formal.py"), SPEC, BRIDGE, Path("tools/logic_manual.py"), Path("tools/isa_profile.py"),
                   Path("formal/rattle/MODULE.bazel"), Path("formal/rattle/.bazelversion"),
                   *Path("tools").glob("equivalence*.py"), Path("tools/rattle.py"),
                   *Path("cosim").glob("equivalence*"), *Path("formal/rattle/src").glob("*.rt"),
                   Path("formal/rattle/proofs/Lib.antt"), Path("formal/rattle/BUILD.bazel"),
                   *(Path("rtl") / name for name in ("machine.sv", "memory.sv", "ram.sv")),
                   OUT / "memory.txt", OUT / "memory_ref.h", OUT / "memory_ref.svh",
                   Path("cosim/rattle.c"), Path("cosim/flag_timing.sv"),
                   Path("rtl/decimal.sv"), Path("cosim/decimal_physical.sv"),
                   Path("cosim/decimal_timing_sat.sv"), Path("cosim/decimal_check.sv"),
                   OUT / "decimal.txt", OUT / "decimal_ref.h", OUT / "decimal_ref.svh",
                   OUT / "rows.txt", OUT / "reference.h", OUT / "reference.sv",
                   *(Path("rtl") / name for name in RTL), *CORE.glob("*.h"),
                   *(CORE / name for name in ("alu.c", "functional.c", "keyboard.c"))]
        report["hashes"] = {str(p.relative_to(Path.cwd()) if p.is_absolute() else p): digest(p)
                            for p in sorted(sources)}
        report["hashes"]["antt"] = digest(rattle.FORK / rattle.TOOLS[1])
        if pilot:
            subprocess.run(["make", "rattle-prove"], check=True)
            report["hashes"]["pilot"] = digest(rattle.BINARY)
        item["verified"] = pilot
        if not focused:
            item["vectors"] = replay(pilot)
            item["memory_vectors"] = memory.replay(pilot, CORE)

    check("reference", prepare)
    if rtl and not focused:
        check("four-state", lambda item: subprocess.run(["make", "flag-timing"], check=True))
    # Only independent C jobs have disjoint output paths. Keep generators,
    # mutation setup and HDL work serial. Decimal has its own bounded pool.
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        pending = []

        def dispatch(name, fn, *params):
            if args.jobs > 1 and fn in (c_proof, flow.prove) and name.startswith("c-"):
                pending.append(pool.submit(check, name, fn, *params))
            else:
                check(name, fn, *params)

        if not focused and task != "negative":
            if task not in ("arithmetic", "memory"):
                positive(dispatch, c, rtl)
            memory_checks(dispatch, task, c, rtl)
        flow.checks(dispatch, task, CORE, CBMC, EVIDENCE)
        for future in pending:
            future.result()
    if task in ("negative", "report"):
        negative(check)
        memory_negative(check)
    if task not in ("arithmetic", "memory"):
        check("decimal-reference", decimal.replay, pilot, CORE)
        decimal.checks(check, task, CORE, c, rtl)
    report["status"] = "PASSED"
    write_report(report)
    from tools.equivalence_coverage import coverage
    coverage()


if __name__ == "__main__":
    main()
