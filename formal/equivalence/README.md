# Does the emulator implement the verified instruction rules?

Run `make equivalence` from the Iskra root. It builds the existing
[seven-instruction pilot](../rattle/README.md) with its local compiler,
checks the references against the pilot and the production emulator,
runs both solvers and tests deliberately faulty implementations.

For example, XORI $FC with ACC=$04 gives $F8 and a sum of exactly 256.
Under the [settled carry hypothesis](../../docs/w2.md), W2 must be high.
The threshold mutation changes `>=` to `>`. CBMC finds such a boundary
case without a firmware workload.

## Reproduce

On the project workstation use `source ../.iskra-tools/env.sh` in Bash.
Elsewhere initialize the pinned dac-emulation submodule, install the
[prebuilt Rattle package](https://github.com/ddanila/rattle/releases/tag/toolchain-3237c1496)
in the sibling checkout with `make rattle-restore` and follow the
[pilot instructions](../rattle/README.md) for Bazelisk. Install GCC,
Icarus Verilog, Yosys and Z3. The [workflow](../../.github/workflows/equivalence.yml)
gives the CBMC 6.6.0 package URL, SHA-256 and extraction command. Put
the extracted usr/bin on PATH. The solver needs Z3 on PATH as well.

| Command | Checks |
| --- | --- |
| `make equivalence-reference` | AnTT, generated references, native and Rattle replay |
| `make equivalence-c` | Reference checks and symbolic C execution |
| `make equivalence-rtl` | Reference checks, four-state simulation and SAT |
| `make equivalence-negative` | Reference checks and deliberately broken copies |
| `make equivalence-report` | Same as `make equivalence` |
| `make equivalence-ci` | Both positive solver suites with standalone AnTT and native replay |

Run one target at a time. Each run replaces the previous evidence under
`build/equivalence/evidence/`. Read report.md for the outcome and
report.json for revisions, hashes, tools, per-property timings and witnesses.
The path-filtered workflow restores only prebuilt tools, verifies archive
digests even on cache hits, and skips Bazel. Manual dispatch adds the
negative controls. Ordinary trainer verification is independent.

## Proof boundaries

[Bridge.antt](Bridge.antt) is checked together with the original pilot
module. The expression evaluator uses natural arithmetic. The lemmas
`logicLaw`, `jumpLaw` and `stepLaw` connect the exported rows to the
pilot's pins, literal, branch, transfer and decoded step rules. AnTT
normalizes the rows. The renderer rejects unknown operators, unexpected
opcode/selector layouts, overflowing intermediate values and oversized
outputs. It uses unsigned arithmetic and saturating natural subtraction.

* **C** — CBMC runs the actual pinned `iskra_alu` and
  `iskra_functional_step` sources. Each proof fixes one raw opcode.
  The two instruction bytes are placed in symbolic ROM using independent
  page-local addressing. All 14-bit starting PCs, operand and accumulator
  bytes and prior flag pairs are possible. The ROM is readable and optional
  observers and peripherals are disconnected. The machine has 4 KiB
  configured RAM, a bank consistent with PC, arbitrary stack pointer in
  range and a zero retirement count. The harness checks retirement, PC,
  ACC, flags, selected control and I/O registers, and arbitrary RAM and
  stack cells. CBMC checks bounds, pointers, signed overflow and loop
  unwinding. These paths need no loop iterations. A separate run must
  reach the terminal sentinel for each case.
* **RTL** — Yosys checks the real П6 strobes, П4/П5 decode, П3 data path
  and cascaded IP3 slices, D10 capture and П4 transfer/skip decisions.
  The pin proofs allow both Cn levels. Literal capture fixes Cn low and
  samples once from unconstrained initial flags. The flag cell's simultaneous
  preset/clear conflict prevents direct DFF inference. With both controls
  held high, the temporary sampled copy removes their two inactive event
  triggers while preserving every assignment. Icarus runs the original
  modules for conflicts, unknowns, hold and the ideal clock sequence.
  SAT checks satisfiability separately before each proof.
* **Trainer** — C executes XORI $80 at $3A9B and BW2 $AE at $3A9D.
  RTL feeds the captured flags into the BW2 decoder. Both must branch
  exactly when bit 7 of the original accumulator is high.

The pilot's sequence theorem covers the same decoded list on both sides.
Equality of the observed transitions can be composed while the inputs
remain in the stated domain. The RTL proof ends at the branch decision.
It does not establish full-machine sequencing, timing, physical wiring,
ROM correctness or equivalence of compiled WebAssembly. Trust includes
the AnTT checker and native arithmetic, export/renderer, test harnesses,
solver front ends and solvers. There is no single kernel proof of that chain.

## Inspect a disagreement

Each counterexample uses the pilot's hexadecimal input record in order
of opcode, operand, page, low PC, ACC, W1, W2 and Cn. Unobserved inputs
default to zero. The trainer case also needs its fixed following BW2.
For example, after a run, replay the threshold case in both executables.

```sh
printf '20 fc 00 fa 04 00 00 00' | xxd -r -p >build/equivalence/case.bin
build/rattle/native build/equivalence/case.bin 1 | od -An -tx1
formal/rattle/bazel-bin/iskra build/equivalence/case.bin 1 | od -An -tx1
```

Both correct binaries should agree. The mutated sources stay under
build/equivalence/. Inspect the corresponding solver log or WaveJSON for
the failure. A compile error, timeout, unsatisfied reachability condition
or failure of an unrelated property does not pass a negative control.
