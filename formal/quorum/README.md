# Where do C, Rattle and the circuit agree?

Run `make quorum-ci` from the Iskra checkout with GCC, Python 3.11+,
Icarus Verilog and curl on x86-64 Linux. Initialize the pinned
`third_party/dac-emulation` submodule first. CI downloads the
[executable model](model.json) once and checks its SHA-256 and source
fingerprint on every run. No ROMs, Bazel or compiler bootstrap are needed.

Open `build/quorum/report.md` for component coverage by raw opcode.
The JSON beside it gives per-field counts, seed, corpus digest, source
revisions, model identity and failures. Each run replaces the report.
Run one target at a time. Use `make equivalence-coverage` with a current
[formal report](../equivalence/README.md) to include quorum evidence
in the instruction index. Agreement is evidence about tested inputs.
The symbolic checks have their own proof boundaries.

| Command | Purpose |
|---|---|
| `make quorum-restore` | Restore the pinned executable without running tests |
| `make quorum-ci` | Bounded corpus, deterministic chains and fault checks |
| `make quorum RESTORED=1` | Full synthetic corpus and local firmware replay |
| `make quorum-logic` | Literal pairs, pin levels, branches, trainer and longer chains |
| `make quorum-memory` | Arithmetic, K, addressing, lanes and memory boundaries |
| `make quorum-decimal` | Valid packed arithmetic, stalls and invalid alias rejection |
| `make quorum-firmware RESTORED=1` | Refresh local profiles and replay sampled inputs |
| `make quorum-negative` | Build deliberate C, RTL and Rattle driver faults locally |
| `make quorum-report` | Recheck report provenance and regenerate Markdown |
| `make quorum-replay CASE=build/quorum/demo.json` | Inspect an individual transition |

The full and focused runs use the restored model when present, otherwise
the matching local proof-enabled build. Firmware runs require the research
workstation's restored images. Only the explicit local mutation target
requires the [Rattle development environment](../rattle/README.md).
It keeps an isolated model workspace under build/ for Bazel reuse.
CI injects a wrong Rattle reply and compiles faulty copies of the C and
RTL adapters' dependencies.

## What counts as a vote?

The runner sends the same fixture to separate processes. C executes
the pinned functional CPU and ALU. Rattle executes the proof-enabled
Iskra binary. Icarus runs the original modules with a testbench that
selects ports and supplies clocks, memory and service acknowledgements.
The comparator reads outputs from those processes. The AnTT reference
renderers supply no votes.

* Logic compares F, C4_n and C8_n at both carry inputs. ACC and D10
  capture use the literal phase with Cn low. The trainer chain feeds
  each implementation's own XORI result into BW2. Longer seeded chains
  carry ACC and flags through a fixed instruction stream.
* Branches compare П4 transfer with the observed PC choice. When target
  and fallthrough coincide the decision is ambiguous. Only the C and
  Rattle state comparison applies to that case.
* Binary arithmetic uses П3 with qualified C4. The memory experiment
  selects П2 ports and supplies pointer and target fixtures. It observes
  address pins, П1 packed storage and nibble enables after writes. The
  page check observes the high register port. The bench supplies decode
  choices for these components. Above the base 4 KiB only address pins
  have a third observation. Expansion storage has two.
* The timed decimal controller receives stalls on every service. Compare
  destination bytes and terminal flags on valid inputs. Invalid aliases
  have only C and Rattle preflight observations. Use
  `make equivalence-decimal-invalid` for the separate canonical sweep.
  Physical correction timing remains unresolved.
* Firmware cases reconstruct inputs from retained samples and the
  W2-sensitive loop traces at $1125 and $07A1. Sparse stores use a
  synthetic prior byte where the overwritten data is unavailable.
  The memory protocol carries the low PC and the selected RAM page.

No current family claims complete RTL instruction retirement. Report
fields called `three` and `pair` count successful component and paired
observations respectively. The same field may have both depending on
input validity, address or configuration. Add explicit observations and
fault tests for new families before increasing the coverage claim.

## Investigate a difference

For a standalone trainer example, put the following in
`build/quorum/demo.json` and run the replay command above.

```json
{"protocol":"quorum-v1","row":"20803a9b81000000"}
```

Rows use the existing eight-byte pilot, 13-byte memory-v1 or 31-byte
decimal-v1 input. A failure saves the first unexpected row, any preceding
chain inputs, raw replies, field differences and a replay command under
`build/quorum/case-*.json`. A null signal represents an unknown or
high-impedance RTL value. Missing output or a failed process leaves
the run incomplete. Check the retained input batches and job log.

A two-to-one split names the outlier for investigation. It cannot settle
hardware behavior. Review wiring, independent measurements and the manual.
Record new uncertainties in [open questions](../../docs/open-questions.md).
An exception in [the register](disagreements.json) needs a `reason`,
a `question` pointing to that investigation and a `case` copied exactly
from one field of the failure's `differences`. Changed observations fail.
Both full and CI corpora must exercise every exception.

## Updating the model

Use the cached workstation build. Run `make rattle-spec rattle-prove` on
the committed model and record its Git revision, Rattle pin and binary
SHA-256. Obtain the input fingerprint with
`python3 -c 'from tools.quorum import fingerprint; print(fingerprint())'`.
Publish the executable as `iskra-x86_64-linux` beside the updated
manifest on a new immutable release tag in ddanila/iskra-1256. Update
the pin in the same change as the model. Re-run the downloaded asset
through `make quorum-ci` before pushing. Never replace an existing release.

## Subroutines and bank selection

Run `make quorum-stack` for synthetic sequences with both X1:30 settings.
The adapters start from the same sparse ROM and register seeds. Each
advances from its own prior result. The testbench clocks the original
machine through retirement and records the actual reader addresses,
registers and every written stack slot. The logical mask is compared
between C and Rattle. A separate observer tracks live slots for interpreting
the RTL array. The physical array and written-since-reset bitmap must agree
with the history of observed writes, including overwritten and popped cells.

A CALL at 12FE saves 12FF in П6. RET increments the low byte, reaching
1200. C and Rattle store 1200 directly. BANK at 1200 sets УСП to one.
Another BANK on that page leaves it set. A return restores the half of
the saved address. X1:30 selects the external image independently.

For a never-written slot, compare the pre-retirement guard and fetch,
excluding the intermediate RTL PC. On an extra RET after sixteen pops,
the functional pair rejects the slot while RTL can reload its old address.
The JSON records these observations outside the vote totals. A changed
outcome fails the run. See [question 32](../../docs/open-questions.md).
Use `make quorum-replay CASE=build/quorum/case-flow.json` for a failed chain.

The little-endian `stack-v1` request is 46 bytes. Bytes 0–4 are version
1, raw opcode, operand, reserved byte and read-presence bits in access
order. Bytes 5–13 hold PC (two bytes), bank bit, ACC, W1, W2, SP and
live mask (two bytes). Sixteen two-byte return addresses follow. The
54-byte reply updates that state and appends functional status, read
count and three two-byte addresses. The proof covers the scalar transition.
The executable tests also exercise slot indexing, packing and availability.

## Indexed ROM reads

Run `make quorum-lookup` to sweep every accumulator offset with both
reader images. The `lookup-v1` protocol extends `stack-v1` with the
selected data byte at offset 3 and a corresponding presence bit at bit 2
of byte 4. Each driver uses its own PC and ACC. Repeated addresses return
the same physical cell. For example, DISPATCH at 1FFF with ACC=FF reads
1F00 twice, first as the page and then as the low byte. The trace retains
both transactions. Mixed sequences return across a bank change with
a live frame.

For a page byte above 3F, the alias 38 rejects the transfer after the
lookup. Canonical 30 produces a 16-bit PC outside the reader. The runner
records that result separately and stops before another fetch. These
cases and holes have no RTL vote. Hardware treatment remains unresolved.
