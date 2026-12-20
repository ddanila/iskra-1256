# Reading a firmware path

Start with the [input programs and expected displays](walkthroughs.md).
In DAC choose **All instructions** under firmware evidence and enter a
four-digit address. Follow the selected instruction, then use **Back** to
return to a decision. A comparison takes you to the corresponding operation
in the other ROM. The two programs can use different representations.

## What you can predict

The assembly contract describes intent. The straight-line summary starts
at the selected label and stops **at** the next transfer, including a call.
It lists inputs read before assignment and possible clobbers, including
temporary writes. Names like A0 denote page-zero registers. PAGE only
qualifies indirect data. A high nibble read shifts right four places.
A high nibble store uses the low four bits of ACC and preserves the other
half. The address latch called `last` matters for ADDK.ST and SUBK.ST.
They write the result to page zero at its saved low offset and clear ACC.
Indirect references can alias other inputs. A symbolic summary cannot
establish that two such addresses are distinct.

The return example covers a different interval, from the selected entry
through its enclosing return, including nested work. Follow the start and
end steps to see ACC, W1, W2, PAGE, BANK and SP. Masks identify the bits
read before a write and the bits written at least once. Values on writes
show the whole cell before its first and after its last write. A matching
value can hide a temporary clobber. A return restores the call bank from
the saved continuation. It does not restore PAGE. A static call continuation
alone gives no guarantee of return.

## Predict a change before editing

| Operation | П7 | Trainer | Expected consequence |
|---|---|---|---|
| Choose + or − | $1590 | $0854 | П7 uses separate dispatch slots. In the trainer follow the shared sign handler before changing a slot. |
| Add 9 and 3 | $167B | $03CE | ACC $08 selects eight pairs. The high-digit sum 12 leaves 2 and W2 set. Insert 1 and increment B2. Compare 9−3, which needs no leading 1. |
| Normalize | $169C | $0640 | With ACC zero, subtracting a zero pair sets W2. Skip two digits and subtract two from B2. A nonzero pair $06 needs one shift, $60 needs none. |
| Store 12 | $178C | $3E67 | Expect increasing bytes 01 00 00 00 12 and 12 00 00 01 respectively. A change to digit order also affects readers of the saved value. |
| Select a group | $1C1F | $00D0 | Predict A0 = 8 for direct entry with zero, 15 after the preceding OR with seven. Changing the shared bias also changes the longer path. |

П7 starts its result copy with ACC = 1 and zero at offset 3 in the
addition example. The first stored byte includes that bias. Later
iterations start with zero. A1 wrapping from $FF to zero carries into A2.
The trainer uses A1 as the page and A2 as the offset. It walks the source
backward and writes the saved header last. At trainer $0594 a different
copy loop stops when destination A0 and boundary B1 agree modulo eight.
In the original catalog, 663 passes each wrote offsets 15 through 11.
Doubling 11 carries out of the low nibble, so $05A0 takes $05AA. The
alternative at $05A2 fills from the boundary.

## Three traps when following branches

* At [П7 $223F](p7/20_statements.asm), BD supplies the variable index.
  The original 108 sessions include 126 visits, all with ACC zero.
  [The next block](p7.asm) saves the index in B4 and reads A4.high.
  Bit 2 routes 24 visits to binary conversion. Of the remaining 102,
  bit 3 selects input 49 times and output 53 times. For output, follow
  the count check before interpreting bit 1 as exponential format.
  The expanded audit has 162 visits. $3630 remains a static caller.
* At [П7 $34CB](p7/34_format.asm), the decoder call preserves the
  condition established on its return path. In the expanded audit,
  $0438 produced W2 = 1 on 1,687 visits and $076B produced W2 = 0 on 434.
  The first is a subtraction without borrow, the second an addition
  without carry. Follow $34B3 to repeat setup or $34CD to process padding.
* At [П7 $13D8](p7/10_decimal.asm), twenty increments precede five more
  at $0710. A zero-divisor entry with ACC zero reports 25. An earlier
  entry reaching the same code with ACC = 3 reports 28. Changing the
  shared tail affects both diagnostics.

## Read a grammar byte

Trainer $1647 uses pointer 1 to choose a page reader and supply its offset.
In the FORTRAN dimension-123 recording, step 287 reads $91 at $1680.
Step 297 reaches $2564. The top bits place it in the action family.
Bit four requests an argument and contributes to selector $11. Bit five
is clear, so follow action dispatch. The [six source forms](trainer/grammar.inc)
describe the witnessed heads. Identify the caller before assigning a role.
For example, $1687 [can be an argument or start a call](trainer-waits.md#how-tape-reaches-2296).
Follow the [call at $16FF](trainer-transfers.md#reproduce-the-checks)
across the page boundary and back from its target. The reader pairs
the two actual fetches before inferring a call.
[Compare the saved return in COMMON](trainer-grammar-faults.md#code-across-record-boundaries).
A payload fault can send the CPU into $1680 as code. The receiver
passes the low digit of A1 to the packer and then calls $0000.
On П7, follow $2A20 and $2B1D instead. Page codes have a bias of 14 and
action payloads reserve 0 and 1. Inspect both roles of $37C9.

In the trainer, [follow the word КОД](trainer-units.md) through
the trial and the committing pass. In **bridge-af-real** inspect
$1714 twice and decide which read can lead to binding P. Compare
[a word between parameters](trainer-delimiters.md) with an ordinary
comma. A successful translation alone leaves the second formal
address in doubt.

## Compare two writes

In [the trainer examples](trainer-fields.md), select the two indexed
assignments. Compare **Stored value** and **Stored value · 2** for
each language. The first is the array, the second is A. Matching the
occurrence of a repeated milestone matters when both paths loop.

Compare [two Boolean initializers](trainer-lists.md) at the same
address. Find the last writer before the indexed read, then check
the address of A in each declaration order.

## Follow one declaration

In [the declaration walkthrough](trainer-declarations.md) compare
**repeat-two** with **repeat-plain**. Follow the $17 marker into
$3C73. **repeat-common** and **repeat-preserve** show how a single
header byte changes the later array access. Compare **statement-id**
and **statement-twice** at $3A2E to inspect one return or both.

The [SWITCH comparison](trainer-transfers.md#how-a-jump-changes-the-next-listing)
shows why two programs printing the same answer produce different
listings after STOP.

## Inspect the last write

Select **layout-pair** on the trainer. Compare **Already written** at
$223F with **Stack collision** at $2168. The low byte survives.
In **layout-byte**, the stack moves but the data store never happens.
For the editor select **layout-recall** and check **Use the last cell**
before **Cursors meet**. The expandable input includes every contact
from power on.

In П7 compare **quote-short** and **quote-limit**. A closing quote fits
only in the shorter case. In the longer run follow **Read the first
write** at $0A07. The [21-byte sequence](capacity.md#п7-allows-a-write-at-equality)
predicts the next character even after the typed text runs out.

## Compare jumps

Select **switch-direct** and step from **Direct reference** to
**SWITCH reference** at $2A27. Both paths cross one loop marker,
but only the second carries $10 in the control byte. Follow
[the two bindings](trainer-transfers.md#algol-blocks-and-loops)
to distinguish a translation diagnostic from a runtime transfer.

For **index-one** and **index-reverse**, compare **Use the last address**.
The [two additions](trainer-transfers.md#where-does-computed-go-to-land)
at $2000 and $2002 have different carry effects. Inspect **Repeated
label** in **index-tail** to see a link to a previous reference.

## Follow a name from the keyboard

Start in **pad-primary**. In **pad-ops** use **Look up +**. The first
lookup reads $0E0C, the other $0E90. Both store $2B in BF. In П7,
compare **Shift S106** and **Shift S107**. Predict which one uses
the [compact table](keyboard.md#why-п7-can-skip-the-table) and which
one calls $36EA.

Compare **keys-conflict** and **keys-latin** at **Second assignment**,
then **Same storage**. Two keyboard contacts return the same byte.
In **keys-single** the shift bit changes the name instead. See
[the contact table and CRT codes](trainer-debug.md#what-makes-two-names-the-same).

At **Sixteenth character**, **length-digit** and **length-name-x**
both store $10. At **Grammar address** predict why they print
different diagnostic numbers. [The retry](trainer-debug.md#why-the-diagnostic-can-wait-for-another-key)
explains why **length-goto-x** accepts another key first.

Compare **debug-comment** and **skip-comment** at **End address**
and **debug-page** with **debug-empty** at **Resume without copying**.
[Follow the record](trainer-debug.md#three-ways-to-handle-a-comment)
from $36C1 through the two dispatches on page $29.

## Follow an edit

Compare **edit-label** with **edit-label-pair** at **Keep A separate**.
In both programs a statement number touches A. The first scan walks
left to find the start. The next one reads right and stops before A.
[The two map rows](trainer-editor.md#why-23a-becomes-two-spellings)
explain how the later GO TO gets its digits back.

At **Spelling width**, compare **delete-letter** with **delete-assign**.
Open **Program, input and terminal output** to see how cursor controls
and the spaces they position change the final screen.

## Check the address of a read

Compare **alias-b** and **separate-b** at **Read B**. Follow the write
history of the first packed pair. In one run X(2,1) and B share the same
four bytes. See [how the trainer allocates COMMON](trainer-storage.md).
For a separate limit on procedure declarations, **heading-sixteen**
takes $2C77 to the diagnostic while **heading-fifteen** calls the procedure.

Select **reset-rerun** at **Keyboard Reset**. The previous branch targets
$0F10. The switch clears the return stack and selects $0100 between
instructions. Compare **First RUN** with **Second RUN** to see why only
the latter reaches the command dispatcher.

## Compare calls and scale limits

Select **array-parameter** and compare it with **short-argument**.
At **Compare extents**, both cards show $3B23. Check why one continues
at $3B25 and the other at $3B39 in the [argument guide](trainer-arguments.md).
For the same precision with a change of exponent, compare **power-within**
and **power-large** at **Scale check**. [The power examples](trainer-scales.md)
explain why one more power triggers 0116. The [additional predictions](../tools/trainer-algorithms.mjs)
check the packed digits and selected branch outcomes.

## Read the result after an error

At [$3A21](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=3A21#machine-code)
choose **return-small** and compare it with **return-inferred**.
Compare the step at **Read the same header** with **Press DISPLAY**.
The order reverses. [The call guide](trainer-calls.md) follows the
store through the diagnostic, key dispatch and readback.

For a different ordering question, select **chain-index** and
**chain-next**. At **Write $0124**, compare the two step numbers with
**Write $0118**. Both runs use X[1] even though they write I at
different times. [The stack comparison](trainer-calls.md#when-is-a-destination-chosen)
shows why the earlier destination survives.

## Watch a link change

At [$3C96](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=3C96#machine-code)
choose **inspect-inner** and **formal-evaluate**. Compare **Link in the
formal**, then **Actual address**. Both parameter records start with
the same link. Only one recording has already entered P when the
link is replaced. [Follow the second DISPLAY](trainer-links.md#what-display-resumes-after-0102)
to see why the result changes again.

For a second example of storage reuse, align **common-pad** and
**common-align** at **Second initializer**, **Indexed read** and
**Header on readback**. Only one of the reads finds the original
tag selected at **Name tag**.

## Read a program byte out of an address

In [the letter comparison](trainer-tags.md#vary-just-the-letter),
look at the writes to $007B and $007C. Change S to L and predict
why $3504 will select a different slot but still arrive at $3524.
Then open **scan-page** in **Bounded circuit recordings**. Step from
the dispatch to the instruction at $3501 and watch the same tag
return. The byte map counts completed sessions separately.

To see [a CALL inside a jump](trainer-position.md#the-instruction-between-two-instructions),
start **place-c0** at $3816. Step to $38B4, then into the class
directory at $2924. Predict which digits survive the last three
stores. Compare **place-self** at the same dispatch. The offset
now comes from the DISPATCH opcode itself.

Start **revisit-two** at $3A61. Read the word at $00CA and predict
what the scanner will accept when the word becomes $018F. The
[execution cursor](trainer-cursors.md) goes to $00CB. Now compare
the other order of Z and W in **revisit-reverse**.

## Tell a busy printer from a failed selection

Compare **paper-list-busy** with **paper-list-fault** at $0C26.
The offset for one repeats the poll. Zero resumes a formatter with
a different word to print. In П7 try **print-busy** at $312C and
$314D. Reply one means different things before and after the write.
Use [the 015-30 command table](printer.md) to predict which reply
will send a second character.

## Follow a cassette field in both directions

For П10, start with [RECORD and a fresh TAPE](trainer-block.md). Compare
$155B with П7 $3285 and $32B2. Follow the byte at $0020 before and
after a busy reply. On a working load, DISPLAY can use RAM immediately.
On a damaged checksum it can use RAM even after 0145.

Select **String cassette round trip** or reproduce the [five commands](../docs/firmware-audit.md#store-and-reload-a-string).
At $36C6 predict eight stores to $01FD down to $01F6. The editor loop
uses B2:A0 for the source, B3:A2 for the destination, BE for remaining
source bytes and B5 for destination positions. $03E1 copies a byte before
testing the remaining counts. $03F2 tests BE first. With zero in ACC,
subtracting a zero BE sets W2 and selects space padding. Each output
position decrements B5 even when padding. A count of eight terminates
after eight stores. At $366A the same code copies the eight bytes back
to $03EF down to $03E8. The four spaces were already present in the field.

For a change to the width, inspect the limit at $36AB and both counts
before changing the editor loop. For a change to device status handling,
inspect $1F7E before $1F83. The first decision uses W1 from IO across a
store, the second tests whether the low reply nibble equals one. The
recording follows the alternative through $1F88 with status two.

For the two-field loop and an early marker, follow the
[short cassette record](alternate-paths.md#when-the-cassette-runs-out-of-fields).
## Follow an arithmetic result into the interpreter

Compare [the integer split](trainer-quotient.md) in EXP and INT.
At the result test, use **Compare role in П7** to compare $06C7 and $109D.
Follow the header and the leading pair separately. In the trainer,
[a negative fraction](alternate-paths.md) can enter $0808 through
a branch operand. Check what happens when the same high digit that
counts [the products](trainer-products.md) is one instead of zero.
One [assignment over the program](trainer-operands.md) leads to
execution inside the priority and DIMENSION tables.

In [a numeric comparison](trainer-order.md) the two ROM sets have
opposite operand order. Follow the last digit, the return value and the
branch that consumes it. In [a FORTRAN RETURN](trainer-return.md), work
backwards from the decision to the end of the last DO. In the looping
case, the keyboard has already delivered its final contact.

## Reproduce the checks

Run [the reader build](../docs/firmware-audit.md#from-audit-events-to-the-instruction-reader).
[The executable operations](../tools/reader.mjs) drive the instruction
text and independently reproduce each recorded instruction.
External replies and memory presence come from
the recordings. [Path checks](../tools/reader-paths.mjs) additionally
predict selected multi-instruction outcomes. The trainer $0594 example
uses catalog events. Replay covers a subset of the audit. An unobserved
outcome and an impossible outcome have different meanings.
