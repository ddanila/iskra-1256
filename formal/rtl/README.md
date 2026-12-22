# What can the circuit do while a memory request waits?

It must hold the latched address, data and direction stable, and only a
service edge may change the selected storage. No proof assumes that memory
eventually responds. The suite also checks decimal, timing and synthesis
properties under the assumptions below.

Run `make rtl-formal` and open `build/rtl-formal/report.md` for the
property names and methods. A new suite replaces that report, so run one
target at a time. The suite needs Python 3.11+, Yosys with ABC and
yosys-smtbmc, Z3 4.13.3 and Icarus. `make sources` installs that Z3,
since package managers often carry another version. It needs no firmware, C core checkout, Rattle executable or
compiler. Narrower targets are in [media.mk](../../mk/media.mk).

After a full or CI run, `make quorum-report` and
`make equivalence-coverage` include matching evidence if their respective
reports are current. Assertions and logic equivalence checking (LEC)
provide separate evidence. They add no opcode votes.

## How to read the claims

SystemVerilog Assertions (SVA) here use immediate assertions in clocked
processes, explicit history, `$past`, `$stable`, assumptions and covers.
The runner inserts monitors into build-only views where they need
internal signals. Review the generated view.sv alongside the original
RTL when changing a projection. Named assertions must survive lowering.
Sequential safety checks require both a reachable base and successful
temporal induction. Covers show possible traces.

* **П2 and П1.** Clear cancels a transaction without erasing storage.
  The latched address, data and direction must stay stable even when
  live pins change. A service edge needs a pending, unanswered request
  with call and ready high. Only selected nibbles of the addressed word
  may change. The packed monitor watches an arbitrary physical word.
  A separate projection checks resolved call selection in machine_core
  for a 4 KiB board and the optional second board outside decimal service.
  Icarus checks both storage implementations including unresolved pins.
* **RAM LEC.** Yosys translates the real chip lanes and packed array
  into SMT arrays. Starting with corresponding storage, clear must
  establish matching idle control from arbitrary latch contents.
  Idle and pending cases exhaust the induction step. Equality of request
  latches is necessary only while pending. A defined read answer must
  match for the selected byte or full word. Check wiring, preservation
  at an arbitrary word and reachability of service separately.
* **Decimal.** TIMED=1, trial 0, a single outstanding request and valid
  acknowledged packed reads. Safety allows arbitrary stalls, strobes and
  restarts after clear. The monitor independently computes digit correction
  and checks group-16 subtraction's W2 selection. Boolean views disable the
  control and response X detectors. Icarus exercises the original circuit.
  Keep the 16-sample base and the 32-sample zero-response regression.
  Only the long cover search uses a fixed schedule, zero data and a delayed
  answer. It retains assumptions and covers after the unrestricted safety
  job proves the assertions. Completion of one and eight stores must be
  reachable. Invalid canonical arithmetic remains a separate experiment.
* **Timing.** For 3.093.356, the sampled view advances one ideal half-edge
  at a time. Q1 toggles on rising edges and Q2 follows on falling edges.
  Entry into 00 advances D7. Falling QC samples both period bits together.
  Icarus compares that view against the original derived clocks across
  every period and connector value. Check the JK equations exhaustively,
  the writeback enables by induction and the literal aperture in the
  original four-state bench. Physical delays and IV.t2 routing remain open.
* **Synthesis.** Yosys compares process-lowered RTL with a separately
  synthesized and flattened implementation. Each combinational miter
  checks every output over unrestricted Boolean inputs, including both
  carry pins on the cascaded ALU. This establishes preservation by the
  selected synthesis flow. Four-state behavior and historical wiring
  need independent checks. Require a correspondence check against the
  structural model before adopting another optimized implementation.

## Investigate a failure

Each check directory contains commands.sh with the exact invocations
for replay from the repository root. Read the log and inspect the VCD
for the failing assertion or output pair. RAM queries have paired
check-*.smt2 and *.result files. For example, run
`z3 build/rtl-formal/ram/check-packed.smt2` to repeat the pending case.
An unsatisfiable violation query means the stated invariant holds.
Reset first requires a satisfiable environment. The service query must
be satisfiable.

Negative controls require the designated assertion failure or a
satisfiable output mismatch with a trace. RAM mutations require the
expected solver answers and watched address. Compilation errors,
timeouts, missing witnesses and incomplete proofs fail the suite.

## П6 return addresses

Run `python3 -m tools.rtl_formal flow` for the sequencer subset. The
projection samples one settled strobe at a time with arbitrary AP at
a write. It reuses the sequencer assignments, the machine's written
bitmap update and unwritten guard. Induction checks slot isolation,
pointer direction, page and УСП capture, storage and reset. Witnesses
include an overwrite, wrap, restoration and post-reset guard. The
combinational miter checks defined mux lanes and the reader connector.
The separate ring calculation tracks an arbitrary slot over a full
window and the first overwrite. Reapplying that window gives the newest
sixteen frames after further wraps. Matched pushes and pops preserve
older live frames only when new pushes avoid those slots.

These checks assume the control strobes. Use `make stack-diff` and
`make quorum-stack` to exercise their timing on the original RTL.

The indexed miter extracts the actual П3 offset adder, lookup strobes
and preset bus from `machine_core`. With INDEXED_ROM enabled, one decoded
operation and a one-hot timing phase, it checks the complemented sum
against a byte addition. The saved AP already points one byte past the
opcode, so the sum adds one more byte and ACC. `make quorum-lookup`
checks the address at each reader strobe and the TABLE continuation on
the original multi-edge circuit.
