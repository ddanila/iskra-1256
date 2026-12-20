# Reading the Iskra firmware

See [reading paths](reading-paths.md) for entry contracts, condition writers,
algorithm comparisons and the checks behind the DAC instruction reader.
Follow [interpreter decisions](decisions.md) for the editor, cursor comparisons,
buffered output and trainer workspace scans.

To see why an extra space can change a jump or why a local call can
repeat, follow [the execution cursor](trainer-cursors.md). For a comparison
of both ROMs, follow [a character to device 12](printer.md).
Compare [both keyboard registers](keyboard.md) in П7 and the trainer.
At power on, [compare ? with ВЫВОД(](trainer-startup.md). One prints
the raw key codes. The other translates and runs an expression list.
Then follow [a letter into a CALL operand](trainer-tags.md) to see why
one byte can be both a destination and part of another instruction.
In [the pointer-three experiment](trainer-position.md), vary the array
bound and the number of literal spaces to select any execution byte.
Step through a CALL built from the preceding JMP and the following ADD.

[Save and reload a trainer program](trainer-block.md) to compare the
cassette controllers, the working registers and recovery after an error.
[Changing a single bit](trainer-record-fields.md) can make DEBUG list
its own end word or make a function overwrite its destination page.
[Save an unfinished assignment or heading](trainer-pause.md) and
predict what happens on the first new key after TAPE.
[Skip a grammar alternative](trainer-skip.md) to compare two reads
of the same byte, before and after a return. Follow [a recorded
slash](trainer-offsets.md) through the FORMAT scanner.
[Follow COMMON to the power vector](trainer-grammar-faults.md) and
read the same bytes as grammar records in an intact program.
[Inspect the recorded program](trainer-program.md) to follow a digit from translation through DISPLAY.
See [the two entries at $0808 and the short cassette read](alternate-paths.md) for controlled examples where results diverge from the documentation.

See [decimal layouts and the scientific library](numerics.md) for variable storage, precision and the live data inspector.
Compare [small SH and TH arguments](trainer-scientific.md) to see how
identical display values can come from different selector streams.
Compare [two ways to print 0114](trainer-bounds.md) and follow a loop
test past the diagnostic.
Follow [the twelfth power of three](trainer-power.md) in both ROMs or
check [which SWITCH entry survives an index error](trainer-switch.md).

Follow [the interpreter guide](interpreters.md) to trace a stored expression, grammar descriptor or stack operation.

Start with [standard.asm](standard.asm) for П7 or [trainer.asm](trainer.asm)
for the combined П10 + П9 trainer. Both use the [same assembler](../docs/assembly.md).
Each file includes an address-ordered set of modules. Edit these sources directly.
The analysis never overwrites them. Module boundaries group nearby pages for
navigation. A page may serve several subsystems.

See the [subsystem guide and review results](reading-guide.md) for entry points,
RAM lifetimes, table formats and the FORTRAN array example.

For future work, see the [firmware readability goal and review checklist](readability-goal.md).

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

[Decode stored programs and read the arithmetic columns](algorithms.md).
[Follow 9+3 through both images](walkthroughs.md) or inspect the
[annotated landmarks](symbols.json). Distinguish an observed dispatch
edge from the operation at its destination. Both can be known while
the corresponding language construct remains open.

П7 $22F1 and $23C5 are holes. $23CD is a potential call into an operand.
Trainer $0808 is both an instruction and the operand of $0807.
Trainer $0950 is both the operand of $094F and [ORI $57](alternate-paths.md#integer-assignment).
Use each image’s `review.csv` for the next experiment, incoming sites and
highest-hit workload. A frequent caller can be a better starting point than
a rarely visited instruction deep inside a handler.

## Follow the message calls

Open [the ЛИСТ path](p7/1a_prompts_math.asm#L36) and
[the shared message builders](p7/03_editor.asm#L521). A label names what
the caller needs. The first instruction alone cannot tell you the length.

|Caller|Length entry|A4|Offset entry|B4|Text starts at|
|---|---|---:|---|---|---|
|ЛИСТ|$052A|17|$0534|$12|$0512|
|ОСТАНОВ|$052E|7|$0532|$23|$0523|
|ОШИБКА|$052E|7|$0539|$00|$0500|

With ACC zero, `set_free_memory_message_length` adds 6, 3 and 1 before
falling into `set_short_message_length`, which adds another 7. Both paths
store through the local role of A4, `message_length`. ОСТАНОВ skips the
17 characters of the free-memory message before adding the shared
18-byte prefix. The call audit checks all six caller and result combinations.
The [byte audit](../docs/firmware-audit.md) adds a separate F01 witness.
It enters $1A3A, copies ВЫПОЛНЕН from $050A and displays it. In start-stop
mode a skipped jump calls $1A45 and reads all eleven characters of
НЕ ВЫПОЛНЕН from $0507. A taken jump calls $1A3A. Reproduce both with
`make firmware-completion`.

In the trainer, follow [the diagnostic formatter](trainer/0d_editor.asm#L81)
and the [power experiments](../docs/w2.md). Diagnostic digits are octal.

See the [typed input and storage walkthrough](trainer-fields.md) for
Boolean tokens, quoted prompts, integer conversion and array offsets.

Follow [the editor](trainer-editor.md) from STOP to the reconstructed
listing, the address map for labels and DELETE on a multi-column token.
[Follow a letter through DEBUG](trainer-debug.md) to compare the
execution listing with EDIT and to locate a diagnostic in the grammar.

## Extended review

Read [the recovered paths](reading-guide.md#follow-the-newly-recovered-paths)
for RECORD, the token directory boundary, RUN and D-RUN, expression
evaluation and decimal output. See [the byte audit](../docs/firmware-audit.md)
for overlapping roles and the distinction between unclassified and unseen.

[Trace a declaration](trainer-declarations.md) through the decimal
count reader, a repeated store and an indexed load. Compare the
statement function return with the other body selectors.

[Compare space checks](capacity.md) before and after a write. Follow a
failed address push on the trainer and trace a П7 quoted string as the
read cursor crosses the first write.

[Trace a jump](trainer-transfers.md) through the grammar, name search,
loop and block checks, and the final address transfer. Compare a
six-letter LABEL parameter with a six-letter actual argument.

[Follow a procedure call](trainer-arguments.md) through its parameter
checks and return value. [Follow the next read](trainer-calls.md)
to see how DISPLAY resumes execution after 0104. Compare a bare function
name with a parenthesized call, and watch two assignments select their
destinations before either write. [Trace the link in a formal](trainer-links.md)
to see why the trainer sometimes reads a block header as a number
and how an empty diagnostic name makes it print PR.

[Compare packed scales](trainer-scales.md)
across both images, including the carry that changes the result of a
power. [Fit a number into a field](trainer-format.md) to see why
`2E9.1` and `2(E9.1)` can print different text and how a wide F
field can make the trainer print its own program bytes as digits.

[Compare COMMON storage](trainer-storage.md) with one and two program
units. The same array index can overwrite a bound or an ordinary variable.
The [device controls](../docs/firmware-audit.md#keyboard-reset-after-a-run)
compare keyboard Reset with power and printer selection with and without
a reply.

## Naming review

The [review manifest](naming-review.json) records addresses relative to
the source at `24b1845`. The initial screen matched a whole underscore-separated
component of a global or local label in the page modules. It covered
`add/addi/addk`, `sub/subk`, `andi/ori/xori`, `load/store/test`, `invoke` and
`case`. A match identifies a candidate for review. A name such as
`test_transfer_count` already tells a reader what is being tested.

The manifest records second-pass addresses under `expanded`. The
[spelling check](../tools/firmware_naming.py) identifies literal labels.
For gaps, name the incoming test. For alternate targets, identify the
enclosing instruction. For dispatch labels, describe the selector or
destination when the language-level meaning is uncertain.

Run `make firmware-assemble` to reject placeholder names and verify both
images. The historical address lists remain in the naming manifest.
Run `make firmware-listings RESTORED=1` to round-trip all three exports
and check their instruction boundaries against the reviewed sources.
The [expression walkthrough](reading-guide.md#trace-an-expression-from-the-keyboard)
uses `make firmware-expanded RESTORED=1`. Its replays contribute
`algorithms` to the two JSON indexes. The fast trace supplies the first
step and count for each selected event. Circuit replay compares the
session observations and final state.

The review requires a contract for each routine record with five or more incoming
sites. The assembly carries the text immediately before each label
or explicit overlapping entry. The reader also checks the addresses
of the contracts originally supplied separately.
Start a note with `; Contract · ` for a routine record or `; Entry · `
for a separate entry. Continue a long note with a semicolon and three
spaces on each following line. The reader joins those lines. A blank
line, another note or an intervening instruction breaks the association.
The effects summary counts net W1, W2 and RAM page changes across one
returning sample per caller, including nested calls. Temporary changes
can disappear by return. In `naming.csv`, `review_flags` marks register
names, instruction sequences, continuations and long names for closer
reading. These are review hints, including some useful low-level names.

Run `make firmware-report` for `build/semantic/{p7,trainer}/naming.csv`.
Each row links the label to its source, incoming edges, workload, hit count,
evidence and contract. Follow the busiest callers in `review.csv` and vary
one input before promoting a hypothesis. In DAC search for
`free memory message length` or use the labels under review button.

## Follow initialization into the prompt

Start at [start_next_numbered_line](p7/00_startup.asm) at $01C1.
Its first call enters [initialize_program_cursor](p7/1e_display_adc.asm)
at $1E90. BANK selects the reconstructed $23E3 helper. The shared entry
at $1E93 accepts direct calls too. It takes A7 from ACC and BD from
`ram_limit`. ST clears ACC, so $1E97 calls [set_line_number](p7/02_keyboard.asm)
with zero. The same setter is also reached by falling through $02F5 with
one. The return through $1E99 allows $01C3 to increment the line number.
The caller saves the page and zero offset, compares the position and falls
through to `enter_prompt`. There is no paired return for $01C1 in these runs.

For a second example, [copy_pointer](trainer/20_pointers.asm) decodes two
nibbles from ACC. A1 addresses the source and A0 the destination. Follow
`copy_pointer_two_to_four` with selector $24, then examine `push_byte` and
`pop_pair` through the descending pointer at $66. The [translation tables](trainer/16_startup.asm)
use the high byte at $68 to select a ROM page and the low byte at $69 as
its index. П7 uses a separate seven-way [grammar lookup](p7/2a_translation.asm).
Its last three table readers appear in a different order in the ROM and
the dispatch table. The index names follow observed slots.

Generated RAM summaries cover the union of observations at reachable sites,
including shared blocks and memory-mapped registers. They exclude nested calls.
A given invocation may touch only a subset. The generated reference includes masks and return sites.

## Recover a name from two runs

In ЛИСТ the call at $1A33 enters [binary_to_packed_decimal](p7/1a_prompts_math.asm).
With no stored line BF:BE contains $0B60 (2912). The returning A2:A0 contains
$2912. Adding one four-byte line changes those values to $0B5C and $2908.
The loop at $1A57 counts down the binary pair, incrementing packed decimal
nibbles and carrying at ten. The same helper also receives the line number at
$1A95. The test checks both conversions against actual call snapshots.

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

Prepare the [restored inputs](../README.md#native-firmware-research) and
install Node for the local assembler driver and reader. Run
`make firmware-expanded RESTORED=1`. Outputs stay under `build/semantic/`.
Only the browser checks and DAC export require the WASI compiler.

|Target|Result|
|---|---|
|firmware-expanded|Baseline reports, trainer workloads, recovery probes and algorithm replays|
|firmware-reader|Checked recordings, listings and the coverage summary in `readability.md`|
|firmware-assemble|Native assembly and byte ownership check including every explicit hole|
|firmware-verify|Check both overlays in WebAssembly for the browser|
|firmware-export|[Check browser replays and package DAC maps](../docs/firmware-audit.md#publish-to-dac)|
|firmware-trace|Restored catalog runs and differential probes including one save then load|
|firmware-inventory|Combine retirement, operand and lookup evidence with static control flow|
|firmware-compare|Rank cross-image prefix candidates in pairs.json|
|firmware-analyze, firmware-docs|Validate probes, build p7.json, trainer.json and each image's reference.md|

Use `recovered.csv` for direct links from the new entries, instructions
and tables to example runs. The per-image `gaps.csv` prioritizes incoming
edges, then nearby table reads and code. This ordering suggests experiments.
It does not classify the gaps.

Use `entries.csv` to compare incoming edges, reachable instructions,
outgoing calls, tail exits, paired returns and device activity. Some
entries share code. A static candidate may have no recorded visit.

Each `.entries` row records PC, one-based
step, predecessor (16384 at power on), successor, packed states before and
after and the incoming stack slot. The compressed recordings generated by
`firmware-report` include all retired steps of their selected sessions.
The DAC viewer fetches them on demand. A selected session can have first-visit
evidence even if there is no returning CALL sample or full recording.

The recorder counts only retired instructions. Each per-session row has
tag, PC, address, selector or mask, count, first, last, minimum and maximum.
A records the incoming ACC range, P records input phase, B incoming bank and W flags, E next PC, T slot and
index, D device and command, R/W physical RAM and r/w absent memory. I/O
pair entry and return states by the 16 hardware stack slots. State bits
0–7 hold ACC, 8–9 W1/W2, 10 bank and 11 onward page. Phase markers track
the last host event (cold, contact, run or trainer display), without assuming
an interpreter state. Observations come from the fast engine.

For each session the terminal also writes a `.calls` file. Each row gives
entry, caller, RET site, packed input and output states, initial and final
device, IO count, last device × 256 plus command, and instruction count
after CALL through RET. Remaining fields give decimal address, old value
and new value separated by colons. These are net changes including nested
calls. The registers occupy $18–$2F. The chronological recordings also show temporary changes that were restored. The recorder samples returning
calls per site and target bank. Set `ISKRA_SEMANTIC` and `ISKRA_INVOCATIONS`
to output paths and `ISKRA_WATCH_ENTRY` to a hex address to record all
returning calls for one entry. DAC shows one example per caller and the
first 32 changed bytes, with the full count.

The comparison requires at least five matching instructions with three
distinct tokens. It preserves repeated targets, tries register renaming and
caps prefixes at 24 instructions. Very common prefixes are skipped. Candidates
can overlap. A match suggests where to read next. It cannot identify
missing П7 bytes on its own. No reconstruction changed. Require independent
evidence, a separate overlay trial, the complete regression and circuit suite
and an explicit review of the pinned digest before updating a fragment.
