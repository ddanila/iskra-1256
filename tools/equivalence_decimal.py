"""Cross-check packed decimal transitions, preserving the valid-digit boundary."""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess

from tools import rattle
from tools.equivalence_memory import render
from tools.equivalence_reference import OUT

OPS = (0x35, 0x36, 0x3d, 0x3e)
TERMS = [
    ("dd", 6, [4, 4, 1, 1]), ("dc", 1, [4, 4, 1, 1]),
    ("source", 5, [8]), ("length", 4, [8]), ("valid", 1, [8]), ("dw", 1, [8, 1, 1, 1]),
]


def generate():
    text = subprocess.check_output([rattle.FORK / rattle.TOOLS[1], "nf", "--whole", "--no-cache",
                                    "src/Lib.antt", "decimalRows"], cwd=OUT / "antt", text=True)
    (OUT / "decimal.txt").write_text(text)
    for ext in ("h", "svh"):
        (OUT / f"decimal_ref.{ext}").write_text(render(text, ext == "svh", TERMS))

# CBMC emits its entire violation query. Only select a Z3 tactic, keeping
# all guards, array constraints, safety properties and unwinding checks.
TACTIC = ("(then solve-eqs (using-params simplify :blast-select-store true "
          ":expand-select-ite true :local-ctx true :mul2concat true :push-ite-bv true) "
          "propagate-values solve-eqs simplify qfaufbv)")
QUOTIENT = "value < 0 ? (value - 9) / 10 : value / 10"
REDUCED = "value < 0 ? -1 : value >= 10"
EVIDENCE = OUT / "evidence"
C_FILE = Path("cosim/equivalence_decimal.c")


def reduction(case, core):
    from tools.equivalence import CBMC, replace_once
    original = (core / "functional.c").read_text()
    transformed = replace_once(original, "carry = " + QUOTIENT + ";",
                               '__CPROVER_assert(value >= -10 && value <= 19, "digit domain");\n'
                               '      carry = ' + REDUCED + ';')
    lemma = OUT / "quotient.c"
    lemma.write_text('extern int nondet_int(void);\nint main(void) { int value = nondet_int();\n'
                     '  __CPROVER_assume(value >= -10 && value <= 19);\n'
                     f'  __CPROVER_assert(({QUOTIENT}) == ({REDUCED}), "quotient");\n}}\n')
    proof = subprocess.run([CBMC, lemma, "--signed-overflow-check"], capture_output=True, timeout=30, check=False)
    (EVIDENCE / "c-decimal-quotient.log").write_bytes(proof.stdout + proof.stderr)
    if proof.returncode or b"quotient: SUCCESS" not in proof.stdout:
        raise ValueError("unproved signed carry reduction")
    (OUT / "decimal_step.c").write_text(transformed)
    case["domain"] = "signed value from -10 through 19, checked at each use"


def query(smt):
    before, marker, after = smt.partition("(check-sat)")
    if (not marker or "(assert " not in before or
            any(not line.startswith(("(get-value ", "(exit)", ";"))
                for line in after.splitlines() if line.strip())):
        raise ValueError("unexpected CBMC query framing")
    return before + f"(check-sat-using {TACTIC})\n"


def solve(op, offset, core, source, label, prop=None, reach=False):
    from tools.equivalence import CBMC
    import tempfile
    n = 9 - offset
    loops = f"decimal.0:3,decimal.1:{n},iskra_functional_step.0:{n},main.0:{n},main.1:{n}"
    with tempfile.TemporaryDirectory(dir=OUT) as work:
        path = Path(work) / "step.smt2"
        cmd = [CBMC, C_FILE, source, core / "keyboard.c", f"-I{core}", f"-I{OUT}",
               f"-DSUB={int(op in (54, 62))}", f"-DALIAS={int(op >= 61)}", f"-DOFFSET={offset}",
               "--unwind", "1", "--unwindset", loops, "--unwinding-assertions", "--arrays-uf-always",
               "--no-array-field-sensitivity", "--slice-formula", "--z3", "--outfile", path]
        if prop:
            cmd += ["--property", f"main.assertion.{prop}"]
        if reach:
            cmd += ["-DREACH"]
        run = subprocess.run(cmd, capture_output=True, timeout=30, check=False)
        if run.returncode:
            raise ValueError((run.stdout + run.stderr).decode()[-500:])
        script = query(path.read_text())
        def z3(extra):
            return subprocess.run(["z3", "-in"], input=script + extra, text=True,
                                  capture_output=True, timeout=75, check=False)
        answer = z3("")
        verdict = answer.stdout.strip()
        if verdict == "sat" and not reach:
            model = z3("(get-model)\n")
            if model.returncode or "define-fun" not in model.stdout:
                raise ValueError("missing counterexample")
            (EVIDENCE / f"{label}.model").write_text(model.stdout)
        if answer.returncode or verdict != ("sat" if prop else "unsat"):
            (EVIDENCE / f"{label}.smt2").write_text(script)
            raise ValueError(f"{label} unexpected result: {verdict[:200]} {answer.stderr[:200]}")
        return verdict


def step(case, op, offset, core):
    source = OUT / "decimal_step.c"
    label = case["name"]
    case["proof"] = solve(op, offset, core, source, label)
    case["reachable"] = solve(op, offset, core, source, label + "-valid", 9 if op >= 61 else 8, True)
    if op >= 61:
        case["rejection_reachable"] = solve(op, offset, core, source, label + "-invalid", 10, True)


def rtl(case, top, root=Path("rtl"), fault=False):
    label = case["name"]
    log = EVIDENCE / (label + ".log")
    model = log.with_suffix(".json")
    model.unlink(missing_ok=True)
    from tools.equivalence import replace_once
    # In two-state SAT the two explicit X detectors can never fire.
    # Retain digit validity and test the original X handling with Icarus.
    transfer = (root / "decimal.sv").read_text()
    for signal in ("control", "response"):
        transfer = replace_once(transfer, f"(^{signal}===1'bx)", "1'b0")
    view = OUT / (label + ".sv")
    view.write_text(transfer)
    sources = " ".join(str(root / (name + ".sv")) for name in
                       ("control", "p6", "datapath", "alu", "flags"))
    script = (f"read_verilog -sv -I{OUT} {sources} {view} cosim/decimal_physical.sv "
              f"cosim/equivalence_decimal.sv cosim/decimal_timing_sat.sv; "
              f"prep -top {top} -flatten; async2sync; opt; check -assert; ")
    init = "-set clear 0 -set-at 1 clear 1 -set start 0 -set-at 2 start 1"
    opts = "" if top == "decimal_pair" else f"-seq 32 {init}"
    if top == "decimal_sequence":
        opts = f"-seq 16 {init} -set scheduled 0"
    script += f"sat {opts} -prove bad 0 -verify -show bad -show-inputs -dump_json {model}; "
    witnesses = 0
    if not fault and top == "decimal_sequence":
        for name, depth in (("one", 14), ("eight", 91)):
            script += (f"sat -seq {depth} {init} -set scheduled 1 -set ready 1 -set-at 5 ready 0 "
                       f"-set bad 0 -set-at {depth} {name} 1 -show {name} -show-inputs "
                       f"-dump_json {EVIDENCE}/{label}-{name}.json; ")
            witnesses += 1
    elif not fault:
        script += "sat -show-inputs; " if top == "decimal_pair" else f"sat {opts} -set-at 32 second 1 -show-inputs; "
        witnesses = 1
    run = subprocess.run(["yosys", "-ql", log, "-p", script], capture_output=True, timeout=100, check=False)
    output = log.read_text()
    if fault:
        if run.returncode != 1 or not model.exists() or "SAT proof finished - model found: FAIL!" not in output:
            raise ValueError(f"mutation missed or solver error in {log}")
        case["counterexample"] = model.name
    elif (run.returncode or "SAT proof finished - no model found: SUCCESS!" not in output or
          output.count("SAT solving finished - model found:") != witnesses):
        raise ValueError(f"see {log} {run.stderr.decode()[-300:]}")
    case["property"] = top + " bad == 0"


def vectors():
    # Exhaust both digit directions, both source banks and all valid byte pairs.
    packed = [16*(i//10) + i%10 for i in range(100)]
    for op in OPS:
        for ctrl in (7, 15, 135, 143):
            for a in packed:
                for b in packed:
                    cells = bytearray(24)
                    cells[0] = a
                    cells[15 if ctrl & 8 else 23] = b
                    yield bytes([1, op, ctrl, 255, 63, 1, 0]) + cells
        for ctrl in range(256):
            n = 8 - ctrl % 8
            start = (8 if ctrl & 8 else 16) + ctrl % 8
            cells = bytearray([0xff]*24)
            cells[:n] = bytes([0x99 if op & 1 else 0])*n
            cells[start:start+n] = bytes(n)
            prefix = bytes([1, op, ctrl, ctrl, 0, ctrl & 1, ctrl >> 7])
            yield prefix + cells
            for i in [*range(n), *range(start, start+n)]:
                for invalid in (0x0a, 0xa0):
                    altered = cells.copy()
                    altered[i] = invalid
                    yield prefix + altered


def compare(data, pilot, core):
    if not data or len(data) % 31:
        raise ValueError("incomplete decimal-v1 records")
    path = OUT / "decimal-v1.bin"
    path.write_bytes(data)
    binary = OUT / "decimal-native"
    subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", OUT, "-I", core,
                    "cosim/equivalence_decimal_vectors.c", core / "functional.c", core / "keyboard.c",
                    "-o", binary], check=True)
    reference = subprocess.check_output([binary], input=data)
    result = subprocess.check_output([rattle.BINARY, path, "1", "decimal-v1"]) if pilot else reference
    if len(result) != len(data)//31*22 or len(reference) != len(result):
        raise ValueError("short decimal reply")
    if result != reference:
        i = next(i for i, (x, y) in enumerate(zip(result, reference)) if x != y)//22
        raise ValueError(f"decimal record {i}: {data[i*31:i*31+31].hex(' ')}")
    return result


def replay(case, pilot, core):
    data = b"".join(vectors())
    result = compare(data, pilot, core)
    case["vectors"] = len(data)//31
    case["valid"] = result[::22].count(0)
    case["rejected_alias"] = result[::22].count(1)
    case["outside_domain"] = result[::22].count(2)


def firmware(case, core):
    from tools.cpu_diff import sample
    profile = Path("build/isa-profile")
    accuracy = Path("build/accuracy")
    sessions = json.loads((profile / "sessions.json").read_text())
    records = []
    observed = []
    loops = json.loads((accuracy / "loops.json").read_text())
    wanted = {tuple(row) for row in json.loads((accuracy / "decimal.json").read_text())}
    seen = set()

    def collect(line):
        before, after, _, _, events = sample(line)
        if events[0].value not in OPS:
            return
        cells = bytearray(24)
        for e in events[1:]:
            if e.kind == 3:
                cells[e.addr] = e.value
                if max(e.value >> 4, e.value & 15) > 9:
                    return
        records.append(bytes([1, events[0].value, before.a, before.pc & 255,
                              before.pc >> 8, before.w1, before.w2]) + cells)
        observed.append((after, events))

    for name in [*sessions, "trainer boot", "p7 boot"]:
        for line in (profile / (name + ".samples")).read_text().splitlines()[:-1]:
            collect(line)
        for chunk in (profile / (name + ".loops")).read_text().split("@\n")[1:]:
            lines = chunk.splitlines()
            if not any((name, line) in wanted for line in lines):
                continue
            for line in lines:
                if (name, line) in wanted:
                    seen.add((name, line))
                collect(line)
    if not wanted or seen != wanted or {row["pc"] for row in loops} != {0x1125, 0x7a1}:
        raise ValueError("missing W2 loop replay")
    result = compare(b"".join(records), True, core)
    for i, (after, events) in enumerate(observed):
        reply = result[22*i:22*i+22]
        if reply[:6] != bytes([0, after.pc & 255, after.pc >> 8, after.a, after.w1, after.w2]):
            raise ValueError(f"decimal state at {events[0].addr:04x}")
        carry = records[i][2] >> 7
        sub = events[0].value in (54, 62)
        for j in range(1, len(events), 3):
            src, dst, write = events[j:j+3]
            mid = int((dst.value & 15) < (src.value & 15) + carry if sub else
                      (dst.value & 15) + (src.value & 15) + carry >= 10)
            carry = int((dst.value >> 4) < (src.value >> 4) + mid if sub else
                        (dst.value >> 4) + (src.value >> 4) + mid >= 10)
            if (reply[6+write.addr], reply[14+write.addr]) != (write.value, mid + 2*carry):
                raise ValueError(f"decimal write at {events[0].addr:04x}")
    case.update(records=len(records), loops=len(loops), distinguishing=len(seen))


def invalid(case):
    from collections import Counter
    counts = Counter()
    witness = None
    with Path("build/decimal-invalid/bytes.tsv").open() as stream:
        next(stream)
        for line in stream:
            sub, cin, a, b, base, x, y, w1, w2, fast, f1, f2, valid = line.split()
            if valid == "1":
                counts["valid"] += 1
                continue
            flags = (w1, w2) == (f1, f2)
            matches = (x == fast and flags, y == fast and flags)
            counts[("neither", "byte", "slice", "both")[2*matches[0]+matches[1]]] += 1
            if (sub, cin, a, b, base) == ("1", "0", "20", "0c", "8"):
                witness = dict(functional=fast, digit_local=x, byte_wide=y)
    if (sum(counts.values()) != 524288 or counts["valid"] != 80000 or
            witness != dict(functional="08", digit_local="1e", byte_wide="0e")):
        raise ValueError(f"invalid comparison incomplete: {counts} {witness}")
    case.update(comparison=counts, witness_03ea=witness)


def faulty_step(case, core, op, offset, old, new, prop):
    from tools.equivalence import replace_once
    label = case["name"]
    src = OUT / (label + ".c")
    src.write_text(replace_once((OUT / "decimal_step.c").read_text(), old, new))
    solve(op, offset, core, src, label, prop)
    case.update(counterexample=label + ".model", property=f"main.assertion.{prop}")


def faulty_rtl(case, top, filename, old, new):
    from tools.equivalence import replace_once
    import shutil
    root = OUT / case["name"]
    root.mkdir(exist_ok=True)
    for name in ("control", "p6", "datapath", "alu", "flags", "decimal"):
        shutil.copyfile(Path("rtl") / (name + ".sv"), root / (name + ".sv"))
    src = root / filename
    src.write_text(replace_once(src.read_text(), old, new))
    rtl(case, top, root, True)


# Edits of functional.c that a proof must reject, with the number of the failing property.
FAULTS = [
    ("round", 53, 7, "int carry = (m->acc & 0x80)", "int carry = !(m->acc & 0x80)", 5),
    ("propagate", 53, 6, "result = 0;\n    for (unsigned bit", "result = 0;\n    if (n) carry = 0;\n    for (unsigned bit", 5),
    ("source", 53, 6, "unsigned src = m->ram[base + n + offset]", "unsigned src = m->ram[base + n]", 6),
    ("terminal", 53, 6, "n + offset < 8", "n + offset < 7", 6),
    ("group", 54, 7, "minus && base == 16", "minus && base == 8", 4),
    ("guard", 61, 6, "i + offset < 8", "i + offset < 7", 7),
]
RTL_FAULTS = [
    ("correction", "decimal_pair", "flags.sv",
     "wire [3:0] addend=outgoing ?", "wire [3:0] addend=!outgoing ?"),
    ("early-write", "decimal_sequence", "decimal.sv",
     "assign write=state==STORE;", "assign write=state==STORE || state==HIGH;"),
]


def negative(check, core):
    for name, op, offset, old, new, prop in FAULTS:
        check("reject-decimal-" + name, faulty_step, core, op, offset, old, new, prop)
    for name, *fault in RTL_FAULTS:
        check("reject-decimal-" + name, faulty_rtl, *fault)


def four_state(case):
    binary = OUT / "decimal.vvp"
    subprocess.run(["iverilog", "-g2012", "-s", "decimal_check", "-o", binary, "rtl/alu.sv",
                    "rtl/datapath.sv", "rtl/flags.sv", "rtl/decimal.sv", "cosim/decimal_check.sv"], check=True)
    subprocess.run(["vvp", binary], check=True)
    subprocess.run(["iverilog", "-g2012", "-I", OUT, "-s", "decimal_walk", "-o", binary,
                    "rtl/alu.sv", "rtl/datapath.sv", "rtl/flags.sv", "rtl/decimal.sv",
                    "cosim/equivalence_decimal.sv"], check=True)
    subprocess.run(["vvp", binary], check=True)


def offsets(case, op, core):
    def prove(i):
        start = time.monotonic()
        result = {"name": f"{case['name']}-{i}", "offset": i}
        step(result, op, i, core)
        result["seconds"] = time.monotonic() - start
        return result

    # Limit concurrent solver processes on hosted runners.
    case["offsets"] = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for result in pool.map(prove, range(8)):
            case["offsets"].append(result)


def checks(check, task, core, c, hdl):
    if c:
        check("c-decimal-quotient", reduction, core)
        if task != "negative":
            for op in OPS:
                check(f"c-decimal-{op:02x}", offsets, op, core)
    if hdl and task != "negative":
        check("rtl-decimal-pair", rtl, "decimal_pair")
        if task != "decimal-digit":
            check("rtl-decimal-four-state", four_state)
            check("rtl-decimal-sequence", rtl, "decimal_sequence")
            check("rtl-decimal-timing", rtl, "decimal_timing_sat")
    if task in ("negative", "report", "decimal"):
        negative(check, core)


def local(task, core):
    from tools.equivalence import digest
    case = dict(iskra=rattle.revision(Path.cwd()), core=rattle.revision(core), task=task)
    if task == "decimal-invalid":
        invalid(case)
        sources = [Path("build/decimal-invalid/bytes.tsv"), Path("cosim/invalid_reference.c"),
                   Path("cosim/invalid_check.sv"), Path("rtl/decimal.sv"), Path("rtl/flags.sv")]
    else:
        from tools.equivalence_reference import normalize
        normalize()
        generate()
        firmware(case, core)
        sources = [Path("build/accuracy/loops.json"), Path("build/accuracy/decimal.json"),
                   Path("build/isa-profile/provenance.json"), rattle.BINARY.relative_to(Path.cwd()),
                   *Path("build/isa-profile").glob("*.samples"), *Path("build/isa-profile").glob("*.loops")]
    sources += [core / "functional.c", Path("tools/equivalence_decimal.py")]
    case["hashes"] = {str(p): digest(p) for p in sources}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"{task}.json").write_text(json.dumps(case, indent=2) + "\n")
    print(json.dumps({key: value for key, value in case.items() if key != "hashes"}))
