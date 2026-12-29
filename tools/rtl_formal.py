"""Reproducible assertion and implementation-equivalence checks for Iskra."""

import argparse
import hashlib
import json
import re
import shlex
import shutil
import subprocess
import time
from pathlib import Path

OUT = Path("build/rtl-formal")
SPEC = Path("formal/rtl")
Z3 = "4.13.3"


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"review RTL projection: {old}")
    return text.replace(old, new)


def source(name):
    return Path("rtl", name + ".sv").read_text()


def instrument(text, module, monitor):
    start = text.index("module " + module)
    end = text.index("endmodule", start)
    return text[:end] + (SPEC / (monitor + ".svh")).read_text() + text[end:]


def memory_view():
    ram = instrument(source("ram"), "p1_ram", "storage")
    p2 = replace(source("memory"), "pending=0,answered=0", "pending,answered")
    p2 = replace(
        p2,
        "p1_ram array(clk,cs_n,service ? wr_n : 4'hf,",
        "wire [3:0] physical_wr_n=service ? wr_n : 4'hf;\n    p1_ram array(clk,cs_n,physical_wr_n,",
    )
    return ram + instrument(p2, "p2_transaction", "memory")


def decimal_view():
    text = source("decimal")
    for signal in ("control", "response"):
        text = replace(text, f"(^{signal}===1'bx)", "1'b0")
    return instrument(text, "decimal_transfer", "decimal")


def run(path, cmd, expected=0, timeout=90):
    cmd = list(map(str, cmd))
    with (path.parent / "commands.sh").open("a") as out:
        print(shlex.join(cmd), file=out)
    with path.open("w") as log:
        proc = subprocess.run(cmd, check=False, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
    text = path.read_text()
    if proc.returncode != expected:
        raise ValueError(f"{path}: exit {proc.returncode}\n{text[-640:]}")
    return text


def smt(root, top, text, cover_only=False):
    root.mkdir(exist_ok=True, parents=True)
    view = root / "view.sv"
    view.write_text(text)
    # Only the dedicated witness job drops assertions already proved
    # under the more general peer. Keep every cover and assumption.
    projection = "chformal -assert -remove; opt_clean;" if cover_only else ""
    script = (
        f"read_verilog -formal -sv -DISKRA_PACKED -DISKRA_RESOLVED {view}; "
        f"prep -top {top} -flatten; {projection} async2sync; dffunmap; check -assert; "
        f"write_smt2 -wires {root}/design.smt2"
    )
    run(root / "compile.log", ["yosys", "-p", script])


def prove(root, method, depth, fault=None):
    cmd = [
        "yosys-smtbmc",
        "-s",
        "z3",
        "--presat",
        "--noprogress",
        "-t",
        depth,
        "--dump-vcd",
        root / (method + ("%.vcd" if method == "cover" else ".vcd")),
    ]
    if method == "induction":
        cmd.append("-i")
    if method == "cover":
        cmd.append("-c")
    cmd.append(root / "design.smt2")
    out = run(root / (method + ".log"), cmd, 1 if fault else 0)
    if fault:
        if "Status: FAILED" not in out or not re.search(r"Assert failed.*\b" + fault + r"\b", out):
            raise ValueError(f"expected assertion {fault} in {root}")
    elif "Status: PASSED" not in out or (
        method == "induction" and "Temporal induction successful" not in out
    ):
        raise ValueError(f"incomplete {method} in {root}")


def decimal_model():
    return (
        source("alu")
        + source("datapath")
        + source("flags")
        + decimal_view()
        + (SPEC / "decimal.sv").read_text()
    )


def timing_view():
    # The independent simulation checks every rewrite against the unmodified
    # multi-clock module. clk is the level after the next ideal half-edge.
    text = source("timing").split("endmodule", 1)[0] + "endmodule\n"
    text = replace(text, "module timing(input clk", "module sampled_timing(input tick,clk")
    for event, enable in [
        ("posedge clk", "clk"),
        ("negedge clk", "!clk"),
        ("negedge c2", "!clk && !q1 && q2"),
        ("negedge d7[1]", "!clk && !q1 && q2 && d7[1]"),
    ]:
        text = replace(
            text, f"always @({event} or posedge clear)", f"always @(posedge tick) if(clear || ({enable}))"
        )
    return text


def timing_model():
    return source("control") + source("timing") + instrument(timing_view(), "sampled_timing", "timing")


TOPS = {
    "ip3": "alu",
    "p3_alu": "alu",
    "control": "control",
    "period_step": "timing",
    "p4_condition": "datapath",
}


def lec(root, top, change=None):
    root.mkdir(exist_ok=True, parents=True)
    file = Path("rtl", TOPS[top] + ".sv")
    gate = file
    if change:
        gate = root / "mutant.sv"
        gate.write_text(replace(file.read_text(), *change))
    # Keep the reference at process lowering, independently synthesize a
    # fresh copy through technology mapping before comparing all ports.
    script = (
        f"read_verilog -sv {file}; hierarchy -top {top}; proc; flatten; "
        f"rename {top} gold; design -stash original; "
        f"read_verilog -sv {gate}; synth -top {top} -flatten; rename {top} impl; "
        f"write_verilog -noattr {root}/netlist.v; design -copy-from original gold; "
        "miter -equiv -make_outputs -flatten gold impl compare; hierarchy -top compare; "
        "check -assert; sat -show-inputs; "
        f"sat -prove trigger 0 -verify -show-inputs -show-outputs -dump_vcd {root}/failure.vcd"
    )
    if change:
        script = replace(script, "-verify", "-falsify")
    log = run(root / "lec.log", ["yosys", "-p", script])
    if "SAT solving finished - model found:" not in log:
        raise ValueError(f"unreachable miter {root}")
    if change:
        if "SAT proof finished - model found: FAIL!" not in log or not (root / "failure.vcd").exists():
            raise ValueError(f"missing counterexample in {root}")
    elif "SAT proof finished - no model found: SUCCESS!" not in log:
        raise ValueError(f"incomplete equivalence in {root}")


def monitors():
    return {
        "board": ("board_monitor", board_view()),
        "memory": ("p2_transaction", memory_view()),
        "decimal": ("decimal_monitor", decimal_model()),
        "timing": ("sampled_timing", timing_model()),
        "period": ("period_monitor", source("timing") + (SPEC / "period.sv").read_text()),
        "capture": ("capture_monitor", source("datapath") + (SPEC / "capture.sv").read_text()),
    }


FAULTS = {
    "stall-address": (
        "memory",
        "end else if (pending && call",
        "end else if (pending && !ready && !answered) a<=addr; else if (pending && call",
        "stall_stability",
    ),
    "early-service": ("memory", "pending & ready & call", "pending & call", "authorize"),
    "nibble": ("memory", "{~part[1],~part[0]}", "{~part[0],~part[1]}", "lane_isolation"),
    "early-finish": ("decimal", "finish=write && answered &&", "finish=write &&", "completion"),
    "lost-carry": (
        "decimal",
        "result[3:0]<=digit; carry<=outgoing;",
        "result[3:0]<=digit; carry<=0;",
        "units_result",
    ),
    "wrong-w2": (
        "decimal",
        "high && minus && src[4] ? carry",
        "high && minus && !src[4] ? carry",
        "capture_flag",
    ),
    "overlap": (
        "timing",
        "assign asserted[n] = enable &&",
        "assign asserted[n] = enable && (n==0) || enable &&",
        "exclusive",
    ),
}


def board_view():
    machine = source("machine")
    equations = []
    for key in (
        "wire [3:0] board=",
        "wire eligible =",
        "assign start_call =",
        "wire call =",
        "wire [15:0] board_select=",
    ):
        if machine.count(key) != 1:
            raise ValueError(f"review selection: {key}")
        index = machine.index(key)
        equations.append(machine[index : machine.index(";", index) + 1])
    stock, more = re.findall(r"p2_transaction ram\(commit,clear,([^,]+),ready,", machine)
    equations.append(f"assign request[0]={stock};")
    equations.append(f"for(genvar n=1;n<16;n=n+1) assign request[n]=n<BOARDS && {more};")
    return replace((SPEC / "board.sv").read_text(), "// MACHINE_SELECTION", "\n".join(equations))


def simulation(root, top, files, packed=False):
    exe = root / "test.vvp"
    run(
        root / "compile.log",
        ["iverilog", "-g2012", *(["-DISKRA_PACKED"] if packed else []), "-s", top, "-o", exe, *files],
    )
    log = run(root / "simulation.log", ["vvp", exe])
    if not any(line.startswith("PASS ") for line in log.splitlines()):
        raise ValueError(f"missing simulation completion {root}")


def properties(root, kind):
    text = (root / "design.smt2").read_text()
    names = re.findall(rf"^; yosys-smt2-{kind} \d+ (\S+)", text, re.MULTILINE)
    if not names:
        raise ValueError(f"missing {kind} in {root}")
    return sorted(names)


def check_sva(root, name):
    top, view = monitors()[name]
    smt(root, top, view)
    depth = {"period": 1, "board": 1, "decimal": 16, "memory": 8, "capture": 5, "timing": 12}[name]
    labels = properties(root, "assert")
    declared = re.findall(r"\b(\w+):\s*assert\(", view)
    if sorted(x.rsplit(".", 1)[-1] for x in labels) != sorted(declared):
        raise ValueError(f"missing property in {name}: {labels} / {declared}")
    prove(root, "bmc", depth)
    case = {"properties": labels, "depth": depth}
    if depth == 1:
        return case
    prove(root, "induction", 5)
    case["induction_depth"] = 5
    cover_root = root
    bound = {"memory": 10, "capture": 5, "timing": 48, "decimal": 96}[name]
    if name == "decimal":
        cover_root = root / "scheduled"
        smt(cover_root, "scheduled_decimal", view, cover_only=True)
    covers = properties(cover_root, "cover")
    if len(covers) != len(re.findall(r"\b\w+:\s*cover\(", view)):
        raise ValueError(f"missing covers in {name}")
    prove(cover_root, "cover", bound)
    log = (cover_root / "cover.log").read_text()
    if log.count("Reached cover statement") != len(covers) or not list(cover_root.glob("cover*.vcd")):
        raise ValueError(f"missing witnesses in {name}")
    case.update(witnesses=covers, cover_bound=bound)
    return case


def run_fault(root, key):
    group, old, new, prop = FAULTS[key]
    top, view = monitors()[group]
    smt(root, top, replace(view, old, new))
    prove(root, "bmc", 16, prop)
    if not list(root.glob("bmc*.vcd")):
        raise ValueError("missing fault trace")
    return {"property": prop}


def simulate_timing(root):
    path = root / "sampled.sv"
    path.write_text(timing_view())
    simulation(root, "timing_check", ["rtl/timing.sv", "rtl/control.sv", path, SPEC / "timing_check.sv"])


def zero_baseline(root):
    # Keep the original 32-step zero-response property and second-store witness.
    script = (
        f"read_verilog -sv rtl/decimal.sv rtl/flags.sv rtl/datapath.sv rtl/alu.sv "
        "cosim/decimal_timing_sat.sv; prep -top decimal_timing_sat -flatten; async2sync; opt; "
        f"sat -seq 32 -set-at 1 clear 1 -prove bad 0 -verify -dump_vcd {root}/failure.vcd; "
        f"sat -seq 32 -set-at 1 clear 1 -set-at 32 second 1 -show second -dump_vcd {root}/second.vcd"
    )
    log = run(root / "sat.log", ["yosys", "-p", script])
    if (
        "SAT proof finished - no model found: SUCCESS!" not in log
        or "SAT solving finished - model found:" not in log
        or not (root / "second.vcd").exists()
    ):
        raise ValueError("incomplete zero-data check")
    return {"depth": 32, "properties": ["bad"], "witnesses": ["second"]}


def ram(root, negative):
    cmd = ["python3", "-m", "tools.ram_proof", "--output", root]
    if not negative:
        cmd.append("--positive")
    run(root / "ram.log", cmd, timeout=180)
    return {
        "properties": ["reset", "idle", "pending"],
        "witnesses": ["service"],
        "mutations": ["address", "polarity", "enable"] if negative else [],
    }


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identity():
    files = [
        *SPEC.glob("*.sv*"),
        *Path("rtl").glob("*.sv"),
        Path("tools/ram_proof.py"),
        Path("tools/rtl_formal.py"),
        *(
            Path("cosim", n + ".sv")
            for n in (
                "flag_timing",
                "decimal_check",
                "decimal_projection",
                "decimal_timing_check",
                "decimal_timing_sat",
                "expansion_check",
            )
        ),
    ]
    return {
        "iskra": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "hashes": {str(p): digest(p) for p in files},
    }


def versions():
    result = {}
    for tool, flag in (("yosys", "-V"), ("z3", "--version"), ("iverilog", "-V"), ("vvp", "-V")):
        result[tool] = subprocess.check_output(
            [tool, flag], stderr=subprocess.STDOUT, text=True
        ).splitlines()[0]
    path = shutil.which("yosys-smtbmc")
    if not path or not result["z3"].startswith(f"Z3 version {Z3} "):
        raise ValueError(f"use yosys-smtbmc and Z3 {Z3}. Run make sources for Z3")
    result["yosys-smtbmc"] = digest(Path(path))
    return result


def current(report):
    required = {"toolchain"}
    suite(report["task"], lambda name, *args: required.add(name))
    return (
        report.get("status") == "passed"
        and set(report.get("checks", {})) == required
        and all(report.get(k) == v for k, v in identity().items())
        and all(v.get("status") == "passed" for v in report["checks"].values())
    )


def index(revision):
    path = OUT / "report.json"
    if path.exists():
        report = json.loads(path.read_text())
        if report["iskra"] == revision and report["task"] in ("all", "ci") and current(report):
            return {
                "task": report["task"],
                "sha256": digest(path),
                "checks": {name: item["method"] for name, item in report["checks"].items()},
            }
    return None


def render(report):
    lines = [
        "# Iskra RTL verification",
        "",
        f"{report['task']} — {report['status']} at `{report['iskra']}`",
        "",
        "Settled digital behavior. See [assumptions](../../formal/rtl/README.md) and [input hashes](report.json).",
        "",
        "| Check | Method | Status | Seconds | Properties or witnesses |",
        "|---|---|---|---:|---|",
    ]
    for name, item in report["checks"].items():
        details = []
        for key in ("properties", "witnesses", "mutations"):
            details.extend(item.get(key, []))
        if "property" in item:
            details.append(item["property"])
        method = item["method"]
        if item.get("depth", 0) > 1:
            method += f" ({item['depth']} samples)"
        if "induction_depth" in item:
            method += f", induction up to {item['induction_depth']}, cover bound {item['cover_bound']}"
        lines.append(
            f"| [{name}]({name}/commands.sh) | {method} | {item['status']} | {item['seconds']} | {', '.join(details)} |"
        )
    (OUT / "report.md").write_text("\n".join(lines) + "\n")


def capabilities(root):
    # Exercise the actual frontend and solver, including named assertions.
    smt(
        root,
        "probe",
        """module probe(input clk,x);
        reg seen=0, saved;
        always @(posedge clk) begin
            seen<=1; saved<=x;
            if(seen) begin
                sample: assert(saved==$past(x));
                repeated: cover($stable(x));
            end
        end
    endmodule""",
    )
    if properties(root, "assert") != ["sample"] or properties(root, "cover") != ["repeated"]:
        raise ValueError("the Yosys frontend must preserve named properties")
    prove(root, "bmc", 4)
    prove(root, "cover", 4)


def lookup_lec(root):
    machine = source("machine")
    offset = machine[machine.index("    wire lookup ="):machine.index("    wire [7:0] transfer_input")]
    preset = machine[machine.index("    wire use_preset ="):machine.index("    always @(posedge commit or negedge commit")]
    view = root / "lookup.sv"
    view.write_text(replace((SPEC / "lookup.sv").read_text(), "// INSERT_DATAPATH", offset + preset))
    script = (f"read_verilog -sv rtl/alu.sv rtl/datapath.sv {view}; "
              "prep -top lookup_miter -flatten; check -assert; "
              "sat -verify -prove mismatch 0 -show-inputs")
    run(root / "lookup.log", ["yosys", "-p", script])
    return dict(components=["indexed offset", "lookup strobes", "preset bus"])


def flow_lec(root):
    script = ("read_verilog -formal -sv rtl/p6.sv formal/rtl/flow.sv; "
              "prep -top flow_miter -flatten; check -assert; "
              "sat -verify -prove mismatch 0 -show-inputs")
    run(root / "mux.log", ["yosys", "-p", script])
    run(root / "ring.log", ["yosys", "-p", "read_verilog -formal -sv formal/rtl/flow.sv; "
        "prep -top ring; sat -verify -prove mismatch 0 -show-inputs"])
    return dict(components=["reader", "mux 0/1/2/3/7", "circular slot arithmetic"])


def flow_sva(root):
    # Reuse the production register updates with independent settled enables.
    seq = source("sequencer")
    machine = source("machine").splitlines()
    def extract(pattern):
        line, = [line for line in machine if pattern in line]
        return line

    seq = replace(seq, "input clear,", "input clk,before_f0,ret,input [15:0] t,input clear,")
    seq = replace(seq, "RESET_USP=1'bx", "RESET_USP=1'b0")
    seq = replace(seq, "wire [7:0] ap;", "(* anyseq *) reg [7:0] ap;")
    seq = replace(seq, "    p6_counter counter(up,clear,~load_ap,~mux_y,ap);", "")
    for edge, enable in [
        ("write_stack", "write_stack"),
        ("clear or posedge sp_up or posedge sp_down", "clear || sp_up || sp_down"),
        ("clear or posedge latch", "clear || latch"),
        ("clear or posedge load_page", "clear || load_page"),
        ("clear or posedge load_page or posedge set_usp or posedge clear_usp",
         "clear || load_page || set_usp || clear_usp"),
    ]:
        seq = replace(seq, f"always @(posedge {edge})", f"always @(posedge clk) if ({enable})")
    guard = "\n".join([extract("reg [15:0] written"), extract("wire missing_stack"),
                       "wire n205=!write_stack;", "always @(posedge clk) if(clear) begin",
                       extract("written <= 0"), "end else begin", extract("written[sp] <="), "end"])
    seq = replace(seq, "endmodule", guard + "\nendmodule")
    smt(root, "sequencer", source("p6") + instrument(seq, "sequencer", "flow"))
    for method in ("base", "induction", "cover"):
        prove(root, method, "4")
    return dict(domain="settled sequencer strobes, arbitrary AP, RESET_USP=0")


def suite(task, check):
    full = task in ("all", "ci")
    if full or task in ("sva", "flow"):
        check("flow", "induction with base check", flow_sva)
    if full or task in ("lec", "flow"):
        check("lookup", "indexed address miter", lookup_lec)
        check("flow-mux", "combinational miter", flow_lec)
    negative = task in ("all", "negative")
    rtl = sorted(Path("rtl").glob("*.sv"))
    if full or task in ("sva", "sva-memory", "lec", "lec-ram"):
        for packed in (False, True):
            check(
                "expansion-packed" if packed else "expansion-chip",
                "four-state simulation",
                simulation,
                "expansion_check",
                [*rtl, "cosim/expansion_check.sv"],
                packed,
            )
    if full or task in ("sva", "sva-memory"):
        check("board", "combinational assertions", check_sva, "board")
        check("memory", "induction with base check", check_sva, "memory")
    if full or task in ("sva", "sva-decimal"):
        check("decimal", "induction with base check", check_sva, "decimal")
        check("zero", "bounded SAT", zero_baseline)
        check(
            "decimal-x",
            "four-state simulation",
            simulation,
            "decimal_check",
            [*rtl, "cosim/decimal_check.sv"],
        )
        check(
            "decimal-machine",
            "four-state simulation",
            simulation,
            "decimal_timing_check",
            [*rtl, "cosim/decimal_projection.sv", "cosim/decimal_timing_check.sv"],
        )
    if full or task in ("sva", "sva-timing"):
        check("edges", "four-state simulation", simulate_timing)
        check("period", "combinational assertions", check_sva, "period")
        for group in ("capture", "timing"):
            check(group, "induction with base check", check_sva, group)
        check("literal", "four-state simulation", simulation, "flag_timing", [*rtl, "cosim/flag_timing.sv"])
    if full or task in ("lec", "lec-ram", "negative"):
        check("ram", "reset and inductive correspondence", ram, negative)
    if full or task in ("lec", "lec-alu"):
        for top in TOPS:
            if task != "lec-alu" or top in ("ip3", "p3_alu"):
                check(top, "combinational LEC", lec, top)
    if negative:
        for key in FAULTS:
            check("reject-" + key, "assertion counterexample", run_fault, key)
        check(
            "reject-alu",
            "LEC counterexample",
            lec,
            "p3_alu",
            ("assign cout_n = ~c[4]", "assign cout_n = c[4]"),
        )
        check("reject-branch", "LEC counterexample", lec, "p4_condition", ("~d1[14] & w2", "~d1[14] & ~w2"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "task",
        choices=[
            "all",
            "ci",
            "flow",
            "sva",
            "sva-memory",
            "sva-decimal",
            "sva-timing",
            "lec",
            "lec-ram",
            "lec-alu",
            "negative",
            "report",
        ],
    )
    task = parser.parse_args().task
    OUT.mkdir(exist_ok=True, parents=True)
    path = OUT / "report.json"
    if task == "report":
        report = json.loads(path.read_text())
        if not current(report):
            raise ValueError("incomplete or stale RTL evidence")
        render(report)
        return
    initial = identity()
    report = dict(
        initial,
        task=task,
        status="incomplete",
        checks={},
        assumptions=[
            "Ideal settled edges and Boolean inputs in formal models, asynchronous reset sampled at edges",
            "Single outstanding request, strict valid BCD reads and TIMED=1 trial=0",
            "Resolved 4 KiB boards, one to sixteen of them",
            "RAMs initially agree at every word, arbitrary request latches on reset",
            "Half-cycle timing inputs alternate after clear, IV.t2 overrides inactive for literal capture",
        ],
    )

    def check(name, method, fn, *args):
        root = OUT / name
        root.mkdir(exist_ok=True)
        for previous in [root / "commands.sh", *root.rglob("*.vcd"), root / "scheduled/commands.sh"]:
            previous.unlink(missing_ok=True)
        item = report["checks"][name] = {"method": method, "status": "failed"}
        start = time.monotonic()
        try:
            item.update(fn(root, *args) or {})
            item["status"] = "passed"
        finally:
            item["seconds"] = round(time.monotonic() - start, 3)
            item["traces"] = [str(p.relative_to(OUT)) for p in sorted(root.rglob("*.vcd"))]
            print(name, item["status"], item["seconds"], flush=True)

    try:
        report["versions"] = versions()
        check("toolchain", "capability check", capabilities)
        suite(task, check)
        if identity() != initial or not report["checks"]:
            raise ValueError("changed inputs or empty suite")
        report["status"] = "passed"
    except Exception as error:
        report.update(status="failed", error=str(error))
        raise
    finally:
        path.write_text(json.dumps(report, indent=2) + "\n")
        render(report)


if __name__ == "__main__":
    main()
