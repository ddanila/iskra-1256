# Inside the interpreter

How each ROM represents a stored program and fetches it back. The examples
are named recordings under **Inside the interpreter** in the DAC firmware
browser, each a cold start with 4 KiB RAM.

## П7 from spelling to executable bytes

[Translation](p7/2a_translation.asm) splits the grammar count and class at
$2A48. The $2B handlers call across the table into the $2C routines. At
$2C7E the selector goes to RAM $58. At $2C2B the program writer stores
through BD:A7 and retreats. A later write can replace a preliminary value.
The [walkthrough](walkthroughs.md#п7) lists the record, action and runtime
address of each arithmetic sign.

For 9+3 the final stream from that writer begins at $0FFF. Read downwards.

|Bytes|Meaning in this example|
|---|---|
|29 14 23|9 + 3|
|B0|Store in А00|
|09 70 1C|ПЕЧАТЬ, read А00, closing delimiter|
|A2|Trailing byte, purpose still open|

$091C reads the stored expression. A first read of a byte may be a scan. The
arithmetic dispatch is independently observed. Literal, parameter and opcode
bytes can have the same value, so the inspector keeps ambiguous positions
raw. For other forms see **manual-branch** (computed transfer),
**manual-input** (contact input), **manual-array** (indexed π stores) and
**manual-errors** (diagnostic recovery).

## Two front ends in the trainer

**a-add** and **f-add** take different paths to the shared [grammar
interpreter](trainer/23_workspace.asm). At $2389 the reader follows
$68:$69, $238B latches A0 and $2359 dispatches to $2564.

[The reader at $1647](trainer/16_startup.asm#L109) adds ACC to the low
cursor byte, discards a carry and saves the offset in B0. The high cursor
byte selects an adapter at $1658 + four times that byte. The dispatch clears
ACC. Adding B0 then supplies the index and clears both flags. TABLE
preserves those flags through the return to the adapter and the second
return to the grammar caller.

|Descriptor|Observed action|
|---|---|
|00–1F|Save a return position and replace the cursor at $258F/$2593|
|80–BF|Bit $10 requests the next argument via $21B1. Bit $20 gates the depth check|
|20–7F and C0–FF|Enter the workspace option path at $2597|

In the action family, a clear $20 selects the low-five-bit dispatch at
$2584. When set, $257C tests workspace depth before resuming the scan or
entering page $2A. These rules describe the tested decoder, not a global
interpretation of every byte on the table pages. A call can also cross a
page. The head at $16FF takes its operand from $1700 and reaches $1B96.

[Stack operations](trainer/20_pointers.asm) use $66:$67. The single-byte
push retreats first, then $20C5 calls the writer at $223F. Pop reads
through $2154/$2133 before advancing. Pair operations and the CPU return
stack have separate lifetimes. Expression [priorities](reading-guide.md#the-trainer-compares-two-priorities)
decide when a stacked operator runs. The arithmetic paths meet at $0854.
Assignment stores digit pairs at $3E55 and the exponent at $3E83.

In [execution](trainer/28_execution.asm) pointer four supplies the tag
and control byte at $2A68 and $2A6E. $2CEF splits the latter into two
independent flags and the low selector count. Recordings that isolate a form:

* **a-reference** and **f-external** for calls
* **a-control-0** and **a-control-1** for loops
* **f-arithmetic-if-1** through **3** for branch outcomes
* **a-control-6** for a two-dimensional array
* **a-bounds** and **f-bounds** for error 0105

For formal declarations the grammar reads $1887 for a procedure, $188B for a
switch and $188F for a label. The word in the source alone does not identify
the reader. Confirm the slot at $183A and the later [class comparison at
$2A7A](trainer-arguments.md#which-checks-apply-to-algol-names).

## Evidence and reproduction

Run `make firmware-layouts RESTORED=1`. The circuit engine replays each
contact stream and checks the session observations and final state.
Intermediate step numbers come from the fast core.
[Layout definitions](layouts.json) supply the operator dictionary and
workspace writers. [Replay checks](../tools/grammar-algorithms.mjs) verify
the selected ROM byte, both returns and the stack position. Unknown grammar
fields, overlapping data and unobserved paths retain their original bytes.
