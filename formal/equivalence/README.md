# Does the emulator implement the verified instruction rules?

Run `make equivalence` from the Iskra root. It builds the
[Rattle model](../rattle/README.md) with the cached local compiler,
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
Icarus Verilog, Yosys and Z3 4.13.3. The [workflow](../../.github/workflows/equivalence.yml)
pins CBMC 6.6.0 and the Z3 executable with SHA-256 checks. Put
the extracted usr/bin on PATH. The solver needs Z3 on PATH as well.

| Command | Checks |
| --- | --- |
| `make equivalence-arithmetic` | ADDI and K register steps, binary datapath and flag capture |
| `make equivalence-memory` | Arithmetic and RAM families including K writeback, address and board checks |
| `make equivalence-decimal` | All packed decimal checks including local comparisons and mutations |
| `make equivalence-decimal-digit` | Decimal laws, byte replay and combinational gate proof |
| `make equivalence-decimal-step` | Production C step for each encoding and offset |
| `make equivalence-decimal-rtl` | Gates, controller safety, witnesses and four-state simulation |
| `make equivalence-decimal-invalid` | Local exhaustive comparison with Verilator |
| `make equivalence-decimal-firmware` | Local П7 and trainer replay with ROMs |
| `make equivalence-coverage` | Re-index current evidence without invoking a compiler or solver |
| `make equivalence-reference` | AnTT, generated references, native and Rattle replay |
| `make equivalence-c` | Reference checks and symbolic C execution |
| `make equivalence-rtl` | Reference checks, four-state simulation and SAT |
| `make equivalence-negative` | Reference checks and deliberately broken copies |
| `make equivalence-report` | Same as `make equivalence` |
| `make equivalence-ci` | Both positive solver suites with standalone AnTT and native replay |

Run one target at a time. Each proof run replaces the previous evidence under
`build/equivalence/evidence/`. Read report.md for the outcome and
report.json for revisions, hashes, tools, per-property timings and witnesses.
The path-filtered workflow restores only prebuilt tools, verifies archive
digests even on cache hits, and skips Bazel. Manual dispatch adds the
negative controls. Ordinary trainer verification is independent.

## Logic and branch proof boundaries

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

## Arithmetic and memory

The binary [specification](../rattle/specs/Lib.antt) covers $23–25, $3F
and $40–FF. The K groups $58–5F and $68–6F take precedence over the
subtraction fields. K uses a constant from one through four. The first
group writes the result at the previous low address on page zero and
clears ACC. The other group keeps the result in ACC.

For addition, W1 and W2 are carries out of bits 3 and 7. Subtraction
uses no-borrow flags, so equality sets both. The result uses
`(256 + a - b) % 256` to avoid saturating natural subtraction. For
example, $10 minus $01 gives $0F, clears W1 and sets W2.

The checked Rattle function `memory_step` implements `memoryStep`.
AnTT normalizes the underlying terms in `memoryRows`. The
[renderer](../../tools/equivalence_memory.py) bounds unsigned 32-bit
intermediates and emits C and SystemVerilog functions. Their composition
and the driver are trusted glue checked by differential replay. The
replay exhausts byte pairs for both arithmetic directions and exercises
each encoding at representative addresses, including pointer aliases.

The [C harness](../../cosim/equivalence_memory.c) executes one real
production step on a readable ROM. A constant prefix and unconstrained
low bits range over each aligned family. The sole input restriction
selects 4, 8, 16, 32, 48 or 64 KiB. It leaves the original RAM symbolic.
CBMC's built-in SAT solver checks the instruction and operand fetches,
optional pointer read, target access, presence, value and mask in order.
An arbitrary index checks the entire backing array, including uninstalled
bytes. Nonlocal reads return zero and writes have no storage effect under
this functional model. The selected RAM page is independent of the ROM PC.
A separate end-of-step witness checks reachability in each family.

The [RTL harness](../../cosim/equivalence_memory.sv) checks component
properties under the following assumptions.

* П3 uses settled complemented operands, the binary plus/minus selectors,
  `ARITHMETIC_C4=1` and inactive asynchronous controls at flag capture.
* П2 checks the address mux, register loads and output pins given selected
  ports. Instruction sequencing and the decoder driving these ports remain
  outside this proof.
* A six-sample transaction starts idle, latches a request, services it
  immediately or after one wait, holds the answer and drops the call.
  The packed П1 view projects one arbitrary word and checks the physical
  address permutation and each write enable independently. It preserves
  the original data polarity and compares the full word before and after
  service. The resolved selection equations come from `machine_core`.
  The main proof uses 4 KiB. The separate expansion trial checks the
  second board select and isolation of the base board. The wiring and
  contents of additional boards remain outside the claim.

### Read the coverage map

Run `make isa-profile RESTORED=1` for the
[firmware sessions](../../docs/isa-profile.md), then `make equivalence`.
After refreshing a profile alone, run `make equivalence-coverage`.
Open `build/equivalence/evidence/coverage.md` or read `coverage.json`
for raw encodings, aliases, property names, hashes and per-layer totals.
The index rejects changed proof inputs and ignores missing or stale
firmware profiles. Zero counts indicate no retirements in the measured
sessions. A missing profile leaves them unknown. CI leaves local Rattle
verification unreported and needs no ROMs. RTL results remain partial
even with all component properties passing.

### Replay a memory case

The optional final argument `memory-v1` selects 13-byte input records.
Bytes are version 1, raw opcode, operand, low PC, ACC, W1, W2, RAM page,
previous address low then high, original pointer byte, original target
byte and installed KiB. Use the same byte for pointer and target when
they alias. The reply contains low PC, ACC, W1, W2, RAM page, address
low then high, mode, action, presence, mask and write data. Write data
is meaningful for action 2 or mode 5. The original eight-byte protocol
is unchanged.

```sh
formal/rattle/bazel-bin/iskra build/equivalence/memory-v1.bin 1 memory-v1 >build/equivalence/replay.bin
cmp build/equivalence/replay.bin build/equivalence/memory-out.bin
```

### Packed decimal arithmetic

Use `make equivalence-decimal RESTORED=1` on a workstation with restored
firmware. The two local comparison targets save separate JSON files.
Rebuild coverage after running them separately. Only matching revisions
and input hashes qualify. The ordinary full suite and CI can run without
either dataset.

For $35/$3D add and $36/$3E subtract, ACC bits 0–2 give the offset.
Bit 3 selects source base 8 when set and 16 otherwise. Read from base
plus offset and write from address zero for 8 minus offset bytes.
Bit 7 supplies the initial carry or borrow. Only participating nibbles
must be decimal. AnTT checks digit correction, packed pairs and the
whole field by induction, including the terminal weight for overflow
or borrow modulo 100^n. W1 records the last units carry or no-borrow.
W2 uses the tens result except for subtraction from group 16, where
it follows W1. Rattle checks the fixed eight-lane implementation.
The driver handles indexing and serialization. Native replay compares
the generated reference with unmodified C and, locally, Rattle.

CBMC splits on opcode and offset. Each case checks fetch, source read,
destination read, store order, flags, ACC clearing, low-PC wrap and
preservation of unrelated state. A separate signed division lemma
justifies replacing the carry quotient in a build-only copy. Each use
asserts the lemma's range of −10 through 19. Z3 simplifies the CBMC
assertions before solving. Reachability queries cover valid retirement
and invalid alias rejection. A bad digit anywhere in an alias must
leave only a fetch, with no writes or retirement.

The combinational SAT check connects П6/П4 decode and both П3
correction trials to the generated functions. The timed controller
check covers 16 samples with arbitrary valid responses, strobes and
stalls, plus a 32-sample zero-data check. Delayed one- and eight-byte
completions are witnesses. Icarus checks the original X handling
and exercises every control byte with stalled reads and stores.
Two-state SAT disables only the two X detectors. These component
checks leave physical IV.t2 sampling and lines 225/234 open.
The negative suite changes correction, rounding, propagation, source
alignment, termination, W2 selection, alias preflight and write timing.

Invalid canonical inputs have **comparison-only** coverage. The local
sweep crosses all byte pairs, both operations, both incoming bits and
both groups. At $03EA, $20 minus $0C gives $08 in C, $1E with local
correction and $0E with byte-wide correction. Hardware behavior
remains unresolved. Firmware replay checks valid decimal samples and
the W2-sensitive loop traces at $1125 and $07A1 alongside the existing
branch and restoration checks.

The `decimal-v1` pilot reads 31 bytes per record. Supply version 1,
opcode, ACC, PC low then high, W1, W2 and RAM bytes 0–23. The 22-byte
reply contains status (0 retired, 1 alias rejected, 2 canonical input
excluded), PC low then high, ACC, W1, W2, eight destination bytes and
eight carry/borrow pairs (units bit 0, tens bit 1).

### Further verification

Extend the same evidence index in this order.

1. Check CALL and RET across bank changes, stack wrap and unwritten entries.
2. Reconcile decoder aliases and unresolved bytes with the manual and
   circuit trials before assigning semantics.
3. Compose verified transitions for bounded firmware routines, starting
   with the Д15 memory test and arithmetic diagnostics.

## Inspect a logic or branch disagreement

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

## Control flow

The CALL proof quantifies over five opcode bits. Each RET and BANK
encoding has a separate proof. CBMC checks the production instruction
step, including a symbolic RAM byte and stack slot, ordered reads,
failure before retirement and live-mask changes. The companion cover
runs require successful execution at FF, witnesses for every raw CALL
and each applicable failure. The [sequencer checks](../rtl/README.md)
and [executable chains](../quorum/README.md) report separate evidence.

The TABLE and DISPATCH proofs share a symbolic image and availability
map. Each covers overlap with the opcode and following byte. A missing
lookup has priority over the alias page check. For canonical 30 the proof
describes the C result even when the new PC exceeds 3FFF. Three-way
execution is restricted to destination pages 00–3F.
