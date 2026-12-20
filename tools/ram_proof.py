"""One arbitrary controller edge, with the two real RAMs as SMT arrays."""

import argparse
import shutil
import subprocess
from pathlib import Path

OUT = Path("build/ram-proof")
LATCHES = "a write word_mode hi data part"
INPUTS = "call ready clear addr wr wide upper bus field"


def model(name, replacement=None):
    ram = Path("rtl/ram.sv").read_text()
    if replacement:
        old, new = replacement
        assert ram.count(old) == 1
        ram = ram.replace(old, new)
    # Start at any corresponding state, including consecutive transactions.
    # Yosys rejects initializers in ANSI-style output declarations.
    p2 = Path("rtl/memory.sv").read_text().split("module p2_transaction(", 1)[1].split("endmodule", 1)[0]
    p2 = p2.replace("pending=0,answered=0", "pending,answered")
    source = OUT / f"{name}.sv"
    source.write_text(ram + "\nmodule p2_transaction(" + p2 + "endmodule\n")
    flag = "" if name == "chip" else "-DISKRA_PACKED"
    smt = OUT / f"{name}.smt2"
    subprocess.run(
        [
            "yosys",
            "-ql",
            OUT / f"{name}.log",
            "-p",
            (
                f"read_verilog -sv {flag} {source}; hierarchy -top p2_transaction; proc; flatten; setattr -set keep 1 w:cs_n; "
                f"tribuf -logic; opt; memory -nomap -nordff; async2sync; dffunmap; write_smt2 -wires {smt}"
            ),
        ],
        check=True,
    )
    return smt.read_text().replace("p2_transaction", name)


def wire(state, key):
    return f"(|{state[0]}_n {key}| {state})"


def equal(keys, next_state=""):
    return " ".join(f"(= {wire('c' + next_state, k)} {wire('p' + next_state, k)})" for k in keys.split())


def same_word(at, next_state=""):
    def bank(b):
        bits = [
            f"(select (|c_m array.banks[{b}].lanes[{i}].chip.bits| c{next_state}) ((_ extract 9 0) {at}))"
            for i in reversed(range(16))
        ]
        return "(concat " + " ".join(bits) + ")"

    return f"""(= (select (|p_m array.words| p{next_state}) {at})
        (ite (= ((_ extract 10 10) {at}) #b0) {bank(0)} {bank(1)}))"""


def correspondence(suffix=""):
    # Reset and idle leave request latches unspecified. A capture must
    # establish equality before any of those latches becomes observable.
    pending = wire("c" + suffix, "pending")
    return f"{equal('pending answered', suffix)} (=> {pending} (and {equal(LATCHES, suffix)}))"


def query(phase):
    # The invariant holds for every physical word, hence it also holds at
    # the current read port. No assumption on updated contents or responses.
    common = f"""
(declare-const c |c_s|)
(declare-const p |p_s|)
(declare-const c1 |c_s|)
(declare-const p1 |p_s|)
(declare-const watch (_ BitVec 11))
(define-fun addr () (_ BitVec 11) {wire("c", "a")})
(define-fun active () (_ BitVec 11)
  (concat ((_ extract 10 8) addr) ((_ extract 5 5) addr) ((_ extract 6 6) addr)
          ((_ extract 7 7) addr) ((_ extract 4 0) addr)))
(define-fun wiring () Bool
  (and (= {wire("c", "xy")} ((_ extract 9 0) active))
       (= {wire("c", "cs_n")} (ite (= ((_ extract 10 10) addr) #b0) #b10 #b01))))
(assert (and (|c_t| c c1) (|p_t| p p1) {equal(INPUTS)}
  {same_word("watch")} {same_word("active")}))
; Observe after the edge before another asynchronous clear.
(assert (and (not {wire("c1", "clear")}) (not {wire("p1", "clear")})))
(define-fun read_ok ((left (_ BitVec 16)) (right (_ BitVec 16))) Bool
  (and (= ((_ extract 7 0) left) ((_ extract 7 0) right))
       (=> {wire("c", "word_mode")} (= left right))))
"""
    if phase == "reset":
        return (
            common
            + f"""
; Establish the invariant from unrelated control states on clear.
(assert {wire("c", "clear")})
(check-sat)
(assert (not (and {correspondence("1")} (not {wire("c1", "pending")})
                  (not {wire("c1", "answered")}) {same_word("watch", "1")})))
(check-sat)
"""
        )
    common += f"""
(assert (and {correspondence()}))
; Answer is asserted only while pending, initially both are low.
(assert (=> {wire("c", "answered")} {wire("c", "pending")}))
; While a read answer is held the addressed byte (or word) already agrees.
(assert (=> (and {wire("c", "answered")} (not {wire("c", "write")}))
    (read_ok {wire("c", "response")} {wire("p", "response")})))
"""
    if phase == "service":
        return common + f"(assert {wire('c', 'service')})\n(check-sat)\n"
    # Solve the two exhaustive cases independently. An idle controller
    # need not have matching request latches before the next capture.
    pending = wire("c", "pending")
    return (
        common
        + f"""
(assert {pending if phase == "pending" else f"(not {pending})"})
(assert (not (and wiring (=> {wire("c1", "answered")} {wire("c1", "pending")}) {correspondence("1")} {same_word("watch", "1")}
  (=> (and {wire("c1", "answered")} (not {wire("c1", "write")}))
    (read_ok {wire("c1", "response")} {wire("p1", "response")})))))
(check-sat)
"""
    )


def main(negative=True):
    OUT.mkdir(parents=True, exist_ok=True)
    z3 = shutil.which("z3") or OUT / "usr/bin/z3"
    if not Path(z3).is_file():
        raise SystemExit("Install the Z3 command-line solver for rtl-ram-proof")
    chip = model("chip").replace("|chip", "|c")
    for name, change in [
        ("packed", None),
        ("address", ("{cs_n[0],xy}", "{cs_n[0],~xy}")),
        ("polarity", ("~words[addr]", "words[addr]")),
        ("enable", ("if(!wr_n[i])", "if(wr_n[i])")),
    ]:
        if change and not negative:
            continue
        models = chip + model(name, change).replace("|" + name, "|p")
        for phase in ("reset", "service", "idle", "pending"):
            label = name if phase == "pending" else f"{name}-{phase}"
            path = OUT / f"check-{label}.smt2"
            script = models + query(phase)
            # Inverted enables also corrupt storage on reset and idle.
            fault = bool(change) and (phase == "pending" or (name == "enable" and phase in ("reset", "idle")))
            if fault:
                script += "(get-value (watch active (|c_n wr_n| c) (|c_n service| c)))\n"
            path.write_text(script)
            log = OUT / f"{label}.result"
            with log.open("w") as out:
                subprocess.run([z3, path], stdout=out, check=True, timeout=90)
            answers = log.read_text().splitlines()
            expected = (["sat"] if phase == "reset" else []) + [
                "sat" if fault or phase == "service" else "unsat"
            ]
            print(label, answers[: len(expected)], flush=True)
            if answers[: len(expected)] != expected or (fault and "watch" not in log.read_text()):
                raise ValueError(label)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--positive", action="store_true")
    parser.add_argument("--output", type=Path, default=OUT)
    options = parser.parse_args()
    OUT = options.output
    main(not options.positive)
