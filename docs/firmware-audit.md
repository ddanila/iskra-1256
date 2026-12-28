# Which Iskra ROM bytes actually ran?

This audit records, for every byte of both ROMs, whether a session executed it
as an instruction, consumed it as an operand or read it as table data, and
which session did so first. [Open the DAC map](https://ddanila.github.io/dac/iskra-1256.html#rom-audit)
to inspect a byte and replay its witness, or [run the investigation](#run-the-investigation)
for the totals in `build/firmware-audit/<image>/report.md`.

[Source decisions](#source-decisions) explains how evidence turns into
assembly boundaries. The [firmware chapters](../firmware/README.md) follow
individual discoveries, and the [trainer ROM investigation](trainer-rom.md)
covers bytes that never ran.

## Observations

Count the union of the three roles to measure byte coverage. A new role for a
byte already seen leaves that total unchanged, as at П7 $37C9 and trainer $0808
and $0950. At trainer $0B01 the TABLE instruction can even read its own opcode
as a character.

A retirement proves that this emulator completed the instruction. We infer
the second byte from the instruction width, wrapping within its 256-byte
page. A table observation records the actual slot read. These roles can
overlap. Static targets, failed polls and bytes merely decoded by the
assembler do not count as executed instructions.

The emulator guards missing П7 bytes even when nearby reconstructed
instructions run. The two CPU models share the image, so agreement
cannot recover the historical values of missing bits.

## Source decisions

The [boundary manifest](../firmware/audit-boundaries.json) records newly
decoded starts. The assembler verifies the remaining boundaries against the
prior hashes, and both images and their validity masks must be unchanged.
Unseen regions also contain plausible static instructions, tables and text.

**A table read alone cannot establish an instruction boundary.** An observed
start needs a retirement, and every such start has an instruction in the
sources. The audit rejects executed data directives and stale uncertainty
markers on witnessed bytes.

One byte can hold several roles. The listing in
`build/firmware-audit/<image>/listing.asm` marks these `executed + table`. The
stock listing and DAC say `audit + table` when only the audit manifest supplies
the width.

| Byte | Roles |
|---|---|
| П7 $37C9 | Operand of the branch at $37C8 in catalog-manual-delimiter, dispatch slot at $37BA in p7-318. Intent unknown |
| Trainer $0808 | Operand of the branch at $0807, and SUB B2 when a [negative ENTIER](../firmware/alternate-paths.md) enters it by the call from $0949 |
| Trainer $0950 | Operand of the jump at $094F, and an instruction entered from $0902 in the [integer-real replay](../firmware/alternate-paths.md#integer-assignment) |
| Trainer $0B01, $0B02, $0BB2, $0BB4, $0BFC, $0BFD | Instructions that also supply [dictionary bytes](../firmware/messages.md#how-the-trainer-prints-pr) |
| Trainer $1680…$1684 | Grammar records, and instructions after a [changed COMMON cursor](../firmware/trainer-grammar-faults.md) |
| Trainer $3935 | A CALL with [both bytes also read as priorities](../firmware/trainer-operands.md#a-call-made-of-priorities) |

Sessions that extended the map elsewhere:

- П7 p7-942 reads two additional slots at $3810–3811 and runs the save and
  shift paths at $382F and $384E. p7-593 reaches the statement setting at $19BE
  and p7-1236 the bank change at $2DFD.
- The [Iskra 1251 card searches](iskra1251.md) reach the П7 jump at $0E60.
  The backward scan at $0E51 finds program byte $2F, and the jump retreats
  the cursor by two bytes before saving the line position.
  They also read the dispatch slot at $0ED3, which the source had listed as
  a possible offset for $0ECD.
- In the trainer, WRITE(7,1) with 1FORMAT(5HHELLO) exposes the counted field
  loop at $3480. 1FORMAT(2(5HHELLO)) additionally visits the repeat paths at
  $3436 and $3444.
- **array-io** and **format-reversion** reach $31F6 and $0DF6 via the nonzero
  count at $3D6A. **boolean-literal** reaches $2DB1 through an
  [unnamed output field](../firmware/trainer-fields.md).
- **power-within** reaches [$07AA](../firmware/trainer-scales.md),
  **pass-label** $1F6E and **short-argument** [$33D3](../firmware/trainer-arguments.md)
  before RUN restarts.
- [The short read](../firmware/alternate-paths.md#when-the-cassette-runs-out-of-fields)
  explains the zero reply slot at $328A. The cassette runs also read $1552 and
  $1F1F. The grammar ranges have observed readers, but individual field
  meanings remain open.

An input may contribute coverage even if it ends in a diagnostic. Bounded runs
and directed register checks stay outside the totals, including the computed
jump and capacity checks and **repeat-below**, which reaches the decimal guard
after 153,461 matching instructions.

### Bounded circuit recordings

Some programs enter a repeatable loop, and others reach a new table slot just
before a long scan. Neither returns to a keyboard wait, so the completed-session
audit cannot count them. A bounded recording keeps the evidence anyway:

- [The case generator](../tools/trainer_prefixes.py) holds the exact contacts,
  the read step, reader, slot, next PC, final step and, for TABLE, the loaded
  byte including zero.
- The native recorder stops at that boundary from the same power-on state and
  4 KiB as the circuit. A missing key, early wait, unexpected dispatch or
  mismatched state rejects the case.
- The native recording includes every instruction. The detailed circuit
  comparison begins before the selected operation.
- For a repeated state the boundary includes two complete passes and the first
  retirement of the next.
- For a guard, both models also attempt the next fetch. Its opcode and address
  identify where the evidence ends.

DAC shows these under the **Bounded recordings** filter, apart from the audit
edges, counts and flags. Branch exits seen only here are in `prefixOutcomes`.
For example, [RETURN in an open DO](../firmware/trainer-return.md) reaches $2DAA
from a branch that also occurs in completed sessions. Every bounded retirement
must still match a source width in
[bounded-boundaries.json](../firmware/bounded-boundaries.json).

A selected destination can be unlisted even when the dispatch itself retired
correctly. At [$3501](../firmware/trainer-tags.md) the listing contains PAGE
under the CALL operand although no completed session enters it.

## Run the investigation

Prepare the [restored inputs](../README.md#native-firmware-research). The
commands need native C and Node, but no DAC checkout or WASI SDK.

```sh
make firmware-audit          # baseline
make firmware-search FIRMWARE_SEED=1256 FIRMWARE_COUNT=2048
cmp firmware/audit-runs.json build/firmware-audit/audit-runs.json
make firmware-audit-report   # verified union, keeps the baseline per byte
make test firmware-expanded RESTORED=1
```

The search mutates the catalog and trainer programs on the fast C core and
writes a candidate corpus under `build/` without changing the reviewed sessions.
It keeps new retirements, transfers and indexed reads, prefers shorter inputs
and tries bounded chunk deletion. It does not guarantee a global minimum.

The first search excluded 117 П7 inputs that did not finish at a keyboard wait.
The circuit runner supports 4 and 8 KiB, so searches at larger RAM sizes must
reproduce a gain at 8 KiB to qualify. No promoted input forces a PC, patches
memory or bypasses startup. Verification replays the retained contacts on the
functional and circuit models and compares the digest and retirement count.
After a mismatch, inspect the first divergent trace in `build/circuit/library`.

In `bytes.csv` the role bits are 1 for a start, 2 for an operand and 4 for a
table read. The address column is hexadecimal, but reference arrays contain
decimal ROM offsets. Edges exclude ordinary sequential execution. Witnesses use
corpus order.

## From audit events to the instruction reader

`make firmware-reader RESTORED=1` joins the semantic recordings, listings and
native audit. Each image's `effects.json` under `build/firmware-audit/` retains
read and write masks, device commands and an entry per conditional PC, flag
writer and tested bit. The last two fields of each flag row are a hit count and
a zero-based witness index in the audit run list. A store, call or return can
separate a writer from its test.

A byte map by itself carries no machine state. The
[reader guide](../firmware/reading-paths.md) describes the instruction replay.

## Publish to DAC

From a committed checkout with the [browser toolchain](../README.md#museum-browser-build),
run `make firmware-export WASI_CC=/path/to/wasi-sdk/bin/clang`. It replays the
retained contacts in WebAssembly and checks the catalog, revision and module
digest before writing DAC copies of the maps.

Copy these to DAC’s `public/iskra-1256/`:

- `roles-p7.json` and `roles-trainer.json` from `build/browser/`. Both must
  identify the same WebAssembly binary.
- `iskra.wasm` from the same directory, renamed `audit.wasm`. Keep the
  historical exhibit and its measured module intact.
- The two enriched semantic JSON files with their matching audit maps, and the
  path and RAM files whose hashes those reports reference.
- `research.json` and `literature.json` from the research and
  [literature](literature.md) exports of the same revision. The second goes to
  `src/iskra-literature.json`, beside `iskra-flow.json` from the listings.
- The [trainer ROM supplement](trainer-rom.md#dac-supplement), after
  `make trainer-rom-verify trainer-rom-export`. The DAC build accepts a stale
  one and hides its filters, so run DAC’s `tests/iskra-rom.spec.js`.

## Regenerating keyboard traces in DAC

`make browser-trace WASI_CC=/path/to/wasi-sdk/bin/clang` produces
`build/browser/trace.wasm` and [compares it](../tools/check-browser-trace.mjs)
with the native terminal, row by row, on both ROM sets. Copy it to DAC's
`public/iskra-1256/` when refreshing the recorder. The exhibit and the audit
retain their own modules.

The [adapter](../cosim/browser_trace.c) starts a fresh functional CPU and stops
at keyboard waits. It shares its [instruction row](../cosim/journey_row.h) with
the terminal. The shadow RAM also tracks successive writes during one decimal
instruction.

DAC's Pages build replays candidate keyboard inputs against the original
exported paths, and only an exact match can replace the rows with a recipe. A
browser replay reproduces a recorded functional run. Circuit agreement still
comes from the independent audit.
