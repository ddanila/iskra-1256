# Reading the Iskra firmware

Reviewed assembly for both ROM images, and chapters that explain how they behave.
[standard.asm](standard.asm) builds П7. [trainer.asm](trainer.asm) builds the
combined П10 + П9 trainer. Both use the [same assembler](../docs/assembly.md).

Start with [9+3 from key to CRT](walkthroughs.md), then find a routine in the
[subsystem map](reading-guide.md). In DAC, the
[firmware explorer](https://ddanila.github.io/dac/iskra-1256.html#machine-code)
replays the recordings the chapters cite.

## Chapters

**Both images**

|Chapter|Question|
|---|---|
|[walkthroughs](walkthroughs.md)|How does 9+3 get from key to CRT in both ROMs?|
|[reading-guide](reading-guide.md)|Where is each subsystem?|
|[reading-paths](reading-paths.md)|What can a contract, summary or recording predict about an edit?|
|[interpreters](interpreters.md)|How do both ROMs represent and fetch a stored program?|
|[decisions](decisions.md)|What does each busy branch test, and why do some outcomes never occur?|
|[algorithms](algorithms.md)|How is 9+3 stored, and why does π look scrambled in a dump?|
|[messages](messages.md)|Which routine spells a message, and from which bytes?|
|[numerics](numerics.md)|How are decimals stored, and why do some scientific results differ?|
|[keyboard](keyboard.md)|How does a contact become a character or command?|
|[printer](printer.md)|What do device 12's replies mean, and what prints after a fault?|
|[slice-arguments](slice-arguments.md)|Why does the eighth real slice argument in a П7 ПЕЧАТЬ stop with error 34?|
|[capacity](capacity.md)|Which bytes are already written when TOO BIG, RECALL or error 2 appears?|
|[alternate-paths](alternate-paths.md)|What happens when an operand byte runs as an instruction, or a cassette record is short?|

**Trainer: entering, editing and saving**

|Chapter|Question|
|---|---|
|[startup](trainer-startup.md)|What do `?`, direct output and Boolean IF do at the prompt?|
|[program](trainer-program.md)|What does translation store, and which copy runs?|
|[editor](trainer-editor.md)|How does EDIT rebuild source, and how wide is a DELETE?|
|[debug](trainer-debug.md)|When are two names the same, and why does DEBUG use another table?|
|[waits](trainer-waits.md)|Which waiting caller receives the next key?|
|[block](trainer-block.md)|What does RECORD save, and why can a program run after 0145?|
|[short-tape](trainer-short-tape.md)|Why does RECORD fail on the 256-byte cassette adapter?|
|[pause](trainer-pause.md)|What is saved when RECORD interrupts a statement?|

**Trainer: declarations, calls and control flow**

|Chapter|Question|
|---|---|
|[declarations](trainer-declarations.md)|How do repeated initializers, COMMON bounds and statement functions work?|
|[arrays](trainer-arrays.md)|Where are arrays allocated, and how is a subscript resolved?|
|[storage](trainer-storage.md)|Why can a COMMON array change another variable?|
|[arguments](trainer-arguments.md)|How are parameters bound, checked and converted?|
|[delimiters](trainer-delimiters.md)|Why can a parameter pass in the heading but fail at the call?|
|[calls](trainer-calls.md)|Which value reaches the caller, especially after an error?|
|[runtime](trainer-runtime.md)|What storage does a call use and release?|
|[units](trainer-units.md)|How do ALGOL and FORTRAN units call each other?|
|[recursion](trainer-recursion.md)|Why does recursion report 2251?|
|[return](trainer-return.md)|Why does RETURN inside an open DO loop forever?|
|[control-flow](trainer-control-flow.md)|How do loops, lists and conditions move the cursor?|
|[transfers](trainer-transfers.md)|Which jumps, labels and loop entries are accepted?|
|[switch](trainer-switch.md)|What does a SWITCH index select at 0, 256 and after 0013?|
|[bounds](trainer-bounds.md)|Why can a loop limit test report 0114?|

**Trainer: arithmetic and output**

|Chapter|Question|
|---|---|
|[computation](trainer-computation.md)|How do nested calls and decimal groups fit together?|
|[arithmetic](trainer-arithmetic.md)|Why does 99/64 print 1.54687?|
|[quotient](trainer-quotient.md)|Which half of a division is returned?|
|[order](trainer-order.md)|How do three comparisons give six relations?|
|[scales](trainer-scales.md)|How are exponents converted, and where are the power limits?|
|[power](trainer-power.md)|Why does 3.**12 print 531440?|
|[scientific](trainer-scientific.md)|How do SH and TH choose their selectors?|
|[fields](trainer-fields.md)|How does a typed value change from entry to display?|
|[format](trainer-format.md)|How is a number fitted into a FORMAT field?|
|[lists](trainer-lists.md)|In what order do implied DO and Boolean initializers store?|

**Trainer: when bytes change roles**

|Chapter|Question|
|---|---|
|[cursors](trainer-cursors.md)|When does an address byte become the next program token?|
|[links](trainer-links.md)|What happens when a formal still holds a block link?|
|[position](trainer-position.md)|How can program layout choose the byte that executes?|
|[tags](trainer-tags.md)|How does a saved address become an expression tag?|
|[operands](trainer-operands.md)|How does ENTIER rounding lead to tables running as code?|
|[products](trainer-products.md)|How do product returns enter neighbouring code or loop?|
|[skip](trainer-skip.md)|How can a skipped grammar action run later?|
|[grammar-faults](trainer-grammar-faults.md)|How does one changed bit reach the startup vector?|
|[offsets](trainer-offsets.md)|How does one tape bit change keyboard state or FORMAT width?|
|[record-fields](trainer-record-fields.md)|What do changed control bytes on tape do?|

## Provenance

These are modern reverse-engineered works containing historical machine code.
Names, module divisions and comments are contemporary interpretations. No
original symbol table has been found. The ROM developers are not named, and
the machine's documents date from 1982. The first lines of each module
[credit both sides](../docs/attribution.md). Historical content remains subject to
its own rights. The bytes come from the [pinned reader and ROM sources](https://github.com/radioegor146/iskra-1256).

* **П7** uses retained bytes plus [63 reconstruction fragments](p7.asm), 455
  experimental bytes in all. Explicit holes cover 57 bytes. No gap is executable
  padding. Both reads have a [damaged A6 line](../docs/functional.md), so
  “retained” describes the baseline selection policy and does not guarantee an
  original bit. The two checked operands at 2080 and 2280 remain retained.
* **Trainer** has 16,384 retained bytes. ALGOL and FORTRAN share this single
  image and its runtime. No П7 reconstruction is applied.

## How to read the sources

Edit the modules directly. The analysis never overwrites them. They follow
address order, so a page may serve several subsystems.

The right column gives the physical hexadecimal address and Soviet operation.
A question mark marks static decoding without a retirement in this corpus.

- The assembler inserts no bank switches. BANK changes the latch.
- A CALL encodes 13 bits. Conditional branches remain within the current page.
- Indexed dispatch reads a page byte and a low byte from a table in the
  caller's page. Observed table offsets use `lo(label)`.
- An unclassified byte may still be code, and one byte may be both an
  instruction and [another instruction's operand](../docs/firmware-audit.md#source-decisions).
- Check the current page and register usage before treating an offset as a
  variable. Trainer 20A2, for example, calls 206E to convert two nibbles into
  offsets from 66, then transfers two bytes between pointers.

Distinguish an observed dispatch edge from the operation at its destination.
Both can be known while the corresponding language construct remains open.

|Operation|П7|Trainer|
|---|---|---|
|Power and Reset|0000, 0100|0000 → 1640, 0100|
|Keyboard wait and input|183A → 184B|0F10 → 0F25 → 0C00|
|CRT|1A00 → 125C → 1E49, 1E6B|0C12 → 0C1D, 0C38|
|BCD subtraction|1120|079C|
|Pointer access|0914 decrements BD:A7|2130 reads, 223B writes via 2127|
|Program storage|35–36 position, 4E–4F counter, 50 limit|66–6D form pointer pairs|
|Output and media|7F selector, 1550 dispatch, 3144 transfer|0C25 status|

## Naming and contracts

- A label names what the caller needs. For a gap, name the incoming test. For
  an alternate target, identify the enclosing instruction. For a dispatch label,
  describe the selector or destination when the language-level meaning is uncertain.
- Every routine with five or more incoming sites needs a contract. Start the
  note immediately before the label with `; Contract · ` for a routine or
  `; Entry · ` for a separate entry. Continue it with a semicolon and three
  spaces. A blank line, another note or an intervening instruction breaks the
  association.
- The [review manifest](naming-review.json) records addresses relative to the
  source at `24b1845`. A match there identifies a candidate for review, and
  some low-level names are the clearest choice.

`make firmware-assemble` rejects placeholder names and verifies both images.
The [readability goal](readability-goal.md) holds the full checklist.

## Reproduce the review

Prepare the [restored inputs](../README.md#native-firmware-research), then run
`make firmware-expanded RESTORED=1`. Reports go to `build/semantic/<image>/`:

|File|Use it to|
|---|---|
|`review.csv`|Choose the next experiment from incoming sites and the busiest workloads|
|`naming.csv`|Compare each label with its callers, evidence and contract|
|`entries.csv`|Compare calls, tail exits, paired returns and device activity per entry|
|`recovered.csv`|Go from a recovered entry or table to an example run|
|`gaps.csv`|Pick an unclassified range. The order suggests experiments and does not classify the gaps|
|`reference.md`|Look up RAM masks and return sites|

A frequent caller can be a better starting point than a rarely visited
instruction deep inside a handler. Vary one input before promoting a hypothesis.

Two limits apply to the summaries. RAM summaries cover the union of
observations at reachable sites and exclude nested calls, so one invocation may
touch only a subset. Call effects are net changes that include nested calls, so
a temporary change can disappear by return.

`make firmware-compare` ranks matching instruction sequences between the images
in `pairs.json`. A match suggests where to read next. It cannot identify missing
П7 bytes on its own. Updating a fragment requires independent evidence, a
separate overlay trial, the complete regression and circuit suite, and an
explicit review of the pinned digest.

### Recorder format

Set `ISKRA_SEMANTIC` and `ISKRA_INVOCATIONS` to output paths, and
`ISKRA_WATCH_ENTRY` to a hex address to record every returning call for one entry
instead of one sample per site and target bank. Only retired instructions count.

**Session rows** hold tag, PC, address, selector or mask, count, first, last,
minimum and maximum.

|Tag|Records|
|---|---|
|A, P, B, W|Incoming ACC range, input phase, incoming bank, flags|
|E, T|Next PC, table slot and index|
|D|Device and command|
|R/W, r/w|Physical RAM, absent memory|
|I/O|Entry and return states, paired by the 16 hardware stack slots|

State bits 0–7 hold ACC, 8–9 W1/W2, 10 bank and 11 onward page. Phase markers
track the last host event (cold, contact, run or trainer display) without
assuming an interpreter state.

**`.calls` rows** hold entry, caller, RET site, packed input and output states,
initial and final device, IO count, last device × 256 plus command, and the
instruction count after CALL through RET. The remaining fields give decimal
address, old value and new value separated by colons. Registers occupy $18–$2F.

**`.entries` rows** hold PC, one-based step, predecessor (16384 at power on),
successor, packed states before and after, and the incoming stack slot.
