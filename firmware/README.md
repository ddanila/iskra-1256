# Reading the Iskra firmware

Start with [standard.asm](standard.asm) for П7 or [trainer.asm](trainer.asm)
for the combined П10 + П9 trainer. Both use the [same assembler](../docs/assembly.md).
Each file includes an address-ordered set of modules. Edit these sources directly.
The analysis never overwrites them. Module boundaries group nearby pages for
navigation. A page may serve several subsystems.

## Provenance

These are modern reverse-engineered works containing historical machine code.
Names, module divisions and comments are contemporary interpretations. No
original symbol table has been found. Historical content remains subject to
its own rights. See the [pinned reader and ROM sources](https://github.com/radioegor146/iskra-1256)
and the gitlinks in this checkout. See [the reconstruction](../docs/functional.md)
for the damaged A6 address line. Both П7 reads are suspect. “Retained” describes
the baseline selection policy and does not guarantee an original bit.

* [П7](p7/00_startup.asm) uses retained bytes plus [63 reconstruction fragments](p7.asm).
  The include owns 455 experimental bytes. Its two checked operands at 2080 and
  2280 remain retained. Explicit holes cover 57 bytes. No gap is executable padding.
* [Trainer](trainer/16_startup.asm) has 16,384 retained bytes. ALGOL and FORTRAN
  share this single image and its runtime. No П7 reconstruction is applied.

## How to read an entry

The right column gives the physical hexadecimal address and Soviet operation.
A question mark marks static decoding without a retirement in this corpus.
The assembler inserts no bank switches. BANK changes the latch. A CALL encodes
13 bits, and conditional branches remain within the current page. Indexed
dispatch reads a page byte and a low byte from a table in the caller's page.
Observed table offsets use `lo(label)`. An unclassified byte may still be code.

[The catalog](symbols.json) lists 109 named landmarks with evidence.
An observed name means we saw the path. Its purpose may still be provisional.
Structural names describe the first operation, a lookup, a branch destination
or an unresolved subroutine at a given address. A loop label can be a backward
target even if iteration is unproven. Static entries can share traced tails.
Inline RAM summaries cover the union of observations at reachable sites,
including shared blocks and memory-mapped registers. They exclude nested calls.
They are neither an argument list nor a guarantee that a given invocation
touches every address. The generated reference includes masks and return sites.

## Follow one calculation

1. In [translation](p7/2a_translation.asm) start at 2B1F and follow the slots
   for slash, asterisk, minus and plus to 2BC5, 2BC8, 2BCB and 2BCE.
2. In [operators](p7/38_operators.asm) those paths enter an increment ladder in
   reverse order. The four instructions 3865–3868 execute once each in the
   literal control program. Adding 9+3 adds one visit to all four. With 9-3,
   9*3 and 9/3 the extra visits start at 3866, 3867 and 3868 respectively.
   The final store uses cell 06, which also serves the editor.
3. [Interpreter](p7/14_interpreter.asm) entry 15A6 calls
   [division](p7/10_decimal.asm) at 100E. 16BD is a shared arithmetic tail.
   The 9/0 probe instead reaches 13D8 and displays ОШИБКА 25.
4. Compare [trainer expressions](trainer/32_expressions.asm). Under both
   languages 32F4 distinguishes multiplication and 38FA distinguishes division
   in these probes. 32F8 also runs for multiplication. Watch 00D5 and П7 1C00
   for the matching sign isolation on B3.

## More starting points

|Operation|П7|Trainer|
|---|---|---|
|Power and Reset|0000, 0100|0000 → 1640, 0100|
|Keyboard wait and input|183A → 184B|0F10 → 0F25 → 0C00|
|CRT|1A00 → 125C → 1E49, 1E6B|0C12 → 0C1D, 0C38|
|BCD subtraction|1120|079C|
|Pointer access|0914 decrements BD:A7|2130 reads, 223B writes via 2127|
|Program storage|35–36 position, 4E–4F counter, 50 limit|66–6D form pointer pairs|
|Output and media|7F selector, 1550 dispatch, 3144 transfer|0C25 status|

Direct offsets are hexadecimal. Check the current page and register usage
before treating an offset as a variable. For example, 20A2 in the trainer
calls 206E to convert two nibbles into offsets from 66, then transfers two
bytes between pointers. Look for its callers when following a moving cursor.

## Reproduce the review

Use the [repository build prerequisites](../README.md) with the pinned
submodules, Node and the WASI compiler. Run `make firmware-report RESTORED=1`.
Set `WASI_CC` as for the museum build. Outputs stay under `build/semantic/`.

|Target|Result|
|---|---|
|firmware-assemble|Native assembly and byte ownership check including every explicit hole|
|firmware-verify|Also rebuild both projects and load them as isolated overlays in WebAssembly|
|firmware-trace|81 restored catalog runs and 39 differential probes including one save then load|
|firmware-inventory|Combine retirement, operand and lookup evidence with static control flow|
|firmware-compare|Rank cross-image prefix candidates in pairs.json|
|firmware-analyze, firmware-docs|Validate probes, build p7.json, trainer.json and each image's reference.md|

The 120 runs reach 7,494 П7 and 4,996 trainer instruction addresses. There
are 563 and 295 observed call destinations, plus 94 and 46 static candidates.
Including dispatch and vectors gives 942 and 691 entries. Every entry gets
a mechanical review of incoming edges, reachable instructions, outgoing calls,
tail exits, paired returns, masks, devices and session counts. Some entries
share code. Only the catalog has individual semantic annotations. The remainder
still need interpretation. In particular 23CD in П7 and 0808 in the trainer
are potential calls into operands. Preserve the bytes until a trace resolves
them. The trace corpus does not exercise every hardware configuration.

The recorder counts only retired instructions. Each per-session row has
tag, PC, address, selector or mask, count, first, last, minimum and maximum.
P records input phase, B incoming bank and W flags, E next PC, T slot and
index, D device and command, R/W physical RAM and r/w absent memory. I/O
pair entry and return states by the 16 hardware stack slots. State bits
0–7 hold ACC, 8–9 W1/W2, 10 bank and 11 onward page. Phase markers track
the last host event (cold, contact, run or trainer display), without assuming
an interpreter state. Observations come from the fast engine.

The comparison requires at least five matching instructions with three
distinct tokens. It preserves repeated targets, tries register renaming and
caps prefixes at 24 instructions. Very common prefixes are skipped. The 565
candidates overlap. A match suggests where to read next. It cannot identify
missing П7 bytes on its own. No reconstruction changed. Require independent
evidence, a separate overlay trial, the complete regression and circuit suite
and an explicit review of the pinned digest before updating a fragment.
