# Inside the interpreter

Choose **Inside the interpreter** in the DAC firmware browser. Each recording
starts with 4 KiB RAM. Its source, last screen lines and instructions belong to
one execution. Buttons open the actual ROM bytes. Watch opens a live RAM watch
in the separate lab. The inspector groups events by purpose, so use the step
numbers to recover their order.

## П7 from spelling to executable bytes

Open [the grammar records](p7/24_grammar.asm) and select **add**. Compare
**sub**, **mul**, **div**, **units**, **tens**, **var1** and **var10**.
The keyboard expansion reads at $0375 lead into the editor. $25FD reads a
grammar spelling before it reaches the token at offset five. Each seven-byte
infix macro retains the trailer literally. All seven addresses map back to
the invocation. The arithmetic dictionary links each field to the code.

|Sign|Record|Action via $2B1F|Token|Runtime via $1590|
|---|---|---|---|---|
|+|2530|2BCE|14|159A|
|−|2537|2BCB|15|159E|
|×|253E|2BC8|16|15A2|
|÷|2545|2BC5|17|15A6|

In [translation](p7/2a_translation.asm) $2A48 splits the grammar count and
class. The $2B handlers call across the table into the $2C routines. At
$2C7E the selector goes to RAM $58. At $2C2B the program writer stores
through BD:A7 and retreats. A later write can replace a preliminary value.

For 9+3 the final stream from that writer begins at $0FFF. Read downwards.

|Bytes|Meaning in this example|
|---|---|
|29 14 23|9 + 3|
|B0|Store in А00|
|09 70 1C|ПЕЧАТЬ, read А00, closing delimiter|
|A2|Trailing byte, purpose still open|

$091C reads the stored expression. Compare the first subsequent read of
each byte with [the execution walkthrough](walkthroughs.md). A first read
may be a scan. The arithmetic dispatch is independently observed. Compare
**manual-branch** for computed transfer, **manual-input** for contact input,
**manual-array** for indexed π stores and **manual-errors** for diagnostic
recovery. Literal, parameter and opcode bytes can have the same value.
The inspector keeps ambiguous positions raw. It shows the last byte per
address from the selected writer, including overwritten workspace history.

## Two front ends in the trainer

Compare **a-add** and **f-add**. The language changes the path to the
shared [grammar interpreter](trainer/23_workspace.asm). At $2389 the
reader follows $68:$69, $238B latches A0 and $2359 dispatches to $2564.
The inspector lists the first observed use per ROM slot. Each linked
record includes the original TABLE instruction and matching byte.

Follow [the reader at $1647](trainer/16_startup.asm#L109) into a
specific page. It adds ACC to the low cursor byte, discards a carry
and saves the offset in B0. The high cursor byte selects an adapter
at $1658 + four times that byte. The dispatch clears ACC. Adding
B0 then supplies the index and clears both flags. TABLE preserves
those flags. Follow the return to the adapter and the second return
to the grammar caller. [The replay checks](../tools/grammar-algorithms.mjs)
verify the selected ROM byte, both returns and the stack position.
For the distinction between pending and committed input, follow
[the call across two language units](trainer-units.md#what-код-promises).

|Descriptor|Observed action|
|---|---|
|00–1F|Save a return position and replace the cursor at $258F/$2593|
|80–BF|Bit $10 requests the next argument via $21B1. Bit $20 gates the depth check|
|20–7F and C0–FF|Enter the workspace option path at $2597|

In the action family, a clear $20 selects the low-five-bit dispatch at
$2584. When set, $257C tests workspace depth before resuming the scan or
entering page $2A. These rules describe the tested decoder, not a global
interpretation of every byte on the table pages.

[Stack operations](trainer/20_pointers.asm) use $66:$67. The single-byte
push retreats first, then $20C5 calls the writer at $223F. Pop reads
through $2154/$2133 before advancing. Pair operations and the CPU return
stack have separate lifetimes. In the [expression reader](trainer/32_expressions.asm)
$394D and $3957 read priorities, $3959 tests them. Equality processes the
stacked selector. The arithmetic paths meet at $0854. Assignment stores
digit pairs at $3E55 and the exponent at $3E83.

In [execution](trainer/28_execution.asm) pointer four supplies the tag
and control byte at $2A68 and $2A6E. $2CEF splits the latter into two
independent flags and the low selector count. Compare **a-reference** and
**f-external** for calls, **a-control-0** and **a-control-1** for loops,
**f-arithmetic-if-1** through **3** for branch outcomes, **a-control-6**
for a two-dimensional array and **a-bounds** and **f-bounds** for error 0105.
In **f-dimension-257** the declaration produces $0101 in $7E:$7F before
subsequent conversions reuse that pair. **f-dimension-123** needs no carry.

The [input and output examples](trainer-fields.md) include a shared
quoted-text target. Compare **quoted-prompt** and **quoted-text**.
The list arguments differ, but both reach $1EAD and the handler at
$3584. **array-io** and **format-reversion** show the separator call
when another array element remains.

Follow the formal declarations in the [argument guide](trainer-arguments.md).
The grammar reads $1887 for a procedure, $188B for a switch and $188F
for a label in the respective examples. The word in the source alone
does not identify the reader. Confirm the slot at $183A and the later
class comparison at $2A7A.

Follow the [COMMON selector sequence](trainer-storage.md#from-the-first-comma-to-four-slots)
from $1BF3 to $2CA7. Nine more inputs expose 102 additional descriptor
heads, including the CALL descriptor in **external-call** and the extent
actions in **common-row**.

The [editor recordings](trainer-editor.md) identify 48 more descriptor
heads from five inputs. Compare **edit-format** and **format-slash**.
The former restores a slash between two fields. The latter reads the
same record code at $1E3A before rejecting a closing parenthesis.

The [scope and signature checks](trainer-transfers.md) follow
a call across a page boundary. The [declaration examples](trainer-declarations.md)
distinguish a count argument from a call destination.
Select $16FF in the reader to see a call with its second byte on the
next page. The listing groups each witnessed operand with its head.
The reader links the offset at $1700 to the caller, and the caller to
$1B96. All three are backed by the same recording.

## Evidence and reproduction

Run `make firmware-layouts RESTORED=1`. The grammar target records
independent programs. The layout target checks addresses, source
mapping, all decoder routes and the array conversions. The circuit engine
replays each contact stream and checks the session observations and final
state. Intermediate step numbers come from the fast core. Historical and
expanded coverage totals remain independent.

[Layout definitions](layouts.json) supply the operator dictionary and
workspace writers. The generated index includes per-entry visit counts for
these examples. A contract describes a local operation unless a stronger
claim has its own evidence. Unknown grammar fields, overlapping data and
unobserved paths retain their original bytes.
