# What does the carry pin tell the trainer?

At $3A9B the trainer executes XORI $80. At $3A9D it branches to $3AAE
if W2 is high and otherwise continues at $3A9F. The theorem `trainer`
in [the AnTT model](specs/Lib.antt) shows that the branch tests bit 7 of
the **original** accumulator. For example, $81 becomes $01 and the
branch is taken. Testing for equality with $80 would miss this case.

The [carry investigation](../../docs/w2.md) describes the evidence for
sampling C8_n. The manual leaves W2 unspecified after logic. The theorem
assumes a settled two-valued П3, outside IV.t2, with inactive D10 overrides
and an edge on net 232. It establishes a consequence of that reconstruction.
Wiring, propagation delays and physical trainer behavior remain open.

## Reproduce the experiment

Use sibling checkouts of Iskra and [ddanila/rattle](https://github.com/ddanila/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
Start at the Iskra root with its pinned submodules. Use x86-64 Linux with
AVX2, GCC, Icarus Verilog and Bazelisk installed as `bazel` (Bazel 9.3.1).
On the local workstation, keep the same checkout paths and source the
existing environment to reuse the compiler and persistent Bazel action cache.

```bash
source ../.iskra-tools/env.sh  # workstation only
make rattle-check
make rattle-prove              # incremental proof-enabled build
make rattle-report             # includes spec, comparisons and benchmark
```

For work on the fork itself, use the same environment and run
`bazel build //examples/exprc/cli` from its inner `rattle/` directory.
Avoid cleaning the Bazel output root. Neither repository needs a compiler
bootstrap in CI. Keep these targets optional and outside normal Iskra builds.

### Recover a missing compiler or checker

Run `make rattle-restore` against the pinned sibling checkout. This explicit,
offline step reads `../.iskra-tools/packages/rattle-3237c1496-linux-x86_64.tar.gz`.
On another workstation, copy the saved archive and set `RATTLE_PACKAGE`
to its absolute path. The helper checks the revision and the archive SHA-256
in [tools/rattle.py](../../tools/rattle.py), then extracts only missing
executables. It leaves local builds intact. The bundle contains neither
Bazel nor trusted proof caches. A fresh Bazel cache still needs the library
proofs once. No target downloads a compiler or runs the bootstrap.

### First build without a saved package

Only use this route when no compatible build is available. It requires
Rustup, 32 GiB of RAM and several hours. Keep caches private. The research
compiler and its checker have [known limitations](https://github.com/ddanila/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md).

```sh
git clone https://github.com/ddanila/rattle.git ../rattle
git -C ../rattle checkout --detach 3237c1496bb7566637d2bacf51c67d8c984d4e56
(cd ../rattle/antt && rustup target add x86_64-unknown-linux-musl)
(cd ../rattle/rattle && ./bootstrap.sh)
```

The bootstrap compares stages 4 and 5 byte for byte. Its first stage
builds the AnTT checker. As soon as that checker is available,
`make rattle-spec` works independently of Bazel. It checks the source
without a cache using native natural-number arithmetic. It then tests
three altered copies under build/, requiring rejection at the relevant
lemma for inverted carry, stale W2 and an unwrapped BW2 fall-through.

## What is checked?

* `slice` evaluates all four-bit operand pairs at each selector and
  carry input. `alu` joins D12 and D13 using arithmetic lemmas about
  the two nibbles. It covers the result and both carry pins.
* `flags` relates D10 to the instruction rule with Cn low. `jumps`
  covers BNW1, BW1, BW2 and JMP. Conditional branches clear ACC on
  both paths. All four preserve both flags and the page.
* `sequences` proves equality by induction for **the same finite list
  of decoded operations**. The state contains page, low PC, ACC, W1
  and W2. Fetch, decode, time, RAM, unknown pins and ROM repair are
  outside this theorem. The circuit equations are a hand transcription
  of [the RTL](../../rtl/alu.sv).
* `rattle-prove` builds the optimized binary with contracts on the
  [three pure functions](src/cpu.rt). The file driver selects S and
  packs bytes. Differential tests check that glue and the independent
  C and SystemVerilog implementations. No theorem covers their sources.

The binary takes a vector file and a round count. Each eight-byte input
contains opcode, operand, page, low PC, ACC, W1, W2 and Cn. One round
returns eight bytes per record with page, low PC, ACC, W1, W2, logical
result, C4_n and C8_n. Branches zero the last three bytes. Cn varies
only for the pin probe. Literal execution always samples with Cn low.

`rattle-diff` also runs `make flag-timing`. The branch sweep covers every
target byte and flag combination at offsets $FE and $FF on every page.
The trainer test chains the literal output into the expected branch input
for every accumulator value. A mismatch reports the first offending row.

`rattle-report` includes the proof build, comparisons and benchmark.
Read build/rattle/report.json for the raw timings. Five measured trials
follow a warm-up, alternate process order and check a rolling checksum.
Each process reads its input once and runs eight passes in memory.
Elapsed time includes startup and loading. The C executable uses the full
functional decoder plus a separate ALU probe. The pilot has only seven
decoded operations. Throughput measures these two harnesses and cannot
predict a whole-emulator speedup. Build time depends on the Bazel cache.

## Adoption decision, 20 December 2026

Keep the pilot as an optional reference and retain C for execution and
WebAssembly. The useful result is a machine-checked argument spanning
the nibble boundary and any finite sequence of these decoded instructions.
The first candidate for expansion is ADDI. It would test whether the same
circuit description handles arithmetic mode, where W1 changes meaning.
Require an independent C/RTL comparison before extending the model.

Measurements from this pilot used Iskra base `81863d8`, core `1db6d38`,
the fork revision above and 12 logical CPUs. Other jobs shared the host.

| Measurement | Observed |
| --- | ---: |
| Compiler bootstrap | 4 h 21 min 45 s |
| Bootstrap build directory, excluding Bazel and Rust downloads | 7.4 GiB |
| Largest process RSS reported by GNU time, excluding concurrent totals | 7.3 GiB |
| First successful Bazel build, empty action cache | 338.6 s |
| Recheck after a source edit, library proofs cached | 7.6 s |
| Specification and proof lines, including comments | 236 |
| Rattle CPU and driver lines, including comments | 85 |
| C harness, median records/s | 39.5 million |
| Rattle harness, median records/s | 82.3 million |
| C / Rattle executable bytes | 25,296 / 207,416 |

The two harnesses agreed on checksum `14448296200542945280` for
10,487,808 records per trial. These figures are a workload comparison.
Neither the speed difference nor the file sizes isolate the language cost.
The Rust-like driver took little code. Most of the work was in the two
descriptions of the ALU, their correspondence proof and the test harness.
The default tactic discharged the Rattle function contracts. As an
additional negative control, changing the literal result to return
`!carry` failed the `cpu-literal` return obligation.

Use a persistent disk for the Bazel output root. Building both examples
on the same quota-limited temporary filesystem exhausted its allowance.
The pinned compiler targets x86-64 Linux. No production target depends
on it and no C ABI or browser artifact changes.
