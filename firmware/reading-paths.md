# Reading an instruction path

What a contract, a straight-line summary and a recorded example each let
you predict, and the traps that make a prediction wrong. For a complete
program start with the [walkthrough](walkthroughs.md). For a particular
behavior use the [chapter index](README.md).

## What you can predict

The assembly contract describes intent. The other two views in the DAC
reader cover different intervals.

**Straight-line summary.** It starts at the selected label and stops **at**
the next transfer, including a call. It lists inputs read before assignment
and possible clobbers, including temporary writes.

* Names like A0 denote page-zero registers. PAGE only qualifies indirect data.
* A high nibble read shifts right four places. A high nibble store uses the
  low four bits of ACC and preserves the other half.
* ADDK.ST and SUBK.ST write the result to page zero at the low offset saved
  in the address latch, called `last`, and clear ACC.
* Indirect references can alias other inputs. A symbolic summary cannot
  establish that two such addresses are distinct.

**Return example.** It runs from the selected entry through its enclosing
return, including nested work. Masks identify the bits read before a write
and the bits written at least once. Values on writes show the whole cell
before its first and after its last write, so a matching value can hide a
temporary clobber. A return restores the call bank from the saved
continuation. It does not restore PAGE. A static call continuation alone
gives no guarantee of return.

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
backward and writes the saved header last.

At trainer $0594 a different copy loop stops when destination A0 and
boundary B1 agree modulo eight. In the original catalog, 663 passes each
wrote offsets 15 through 11. Doubling 11 carries out of the low nibble, so
$05A0 takes $05AA. The alternative at $05A2 fills from the boundary. See
[why the carry is forced](decisions.md#can-the-copy-cross-back-into-the-first-group).

## Three traps when following branches

* **A shared entry with several users.** At [П7 $223F](p7/20_statements.asm)
  BD supplies the variable index. The original 108 sessions include 126
  visits, all with ACC zero. [The next block](p7.asm) saves the index in B4
  and reads A4.high. Bit 2 routes 24 visits to binary conversion. Of the
  remaining 102, bit 3 selects input 49 times and output 53 times. For
  output, follow the count check before interpreting bit 1 as exponential
  format. The expanded audit has 162 visits. $3630 remains a static caller.
* **A flag set across a return.** At [П7 $34CB](p7/34_format.asm) the
  decoder call preserves the condition established on its return path. In
  the expanded audit, $0438 produced W2 = 1 on 1,687 visits and $076B
  produced W2 = 0 on 434. The first is a subtraction without borrow, the
  second an addition without carry. Follow $34B3 to repeat setup or $34CD
  to process padding.
* **A shared increment ladder.** At [П7 $13D8](p7/10_decimal.asm) twenty
  increments precede five more at $0710. A zero-divisor entry with ACC zero
  reports 25. Entering at $13D5 with zero for a negative square root reaches
  the same code with ACC = 3 and reports 28. Changing the shared tail affects
  both diagnostics.

## Read a grammar byte

Trainer $1647 uses pointer 1 to choose a page reader and supply its offset.
In the FORTRAN dimension-123 recording, step 287 reads $91 at $1680 and
step 297 reaches $2564. The top bits place it in the action family. Bit
four requests an argument and contributes to selector $11. Bit five is
clear, so follow action dispatch. The [six source forms](trainer/grammar.inc)
describe the witnessed heads.

Identify the caller before assigning a role. $1687 [can be an argument or
start a call](trainer-waits.md#how-tape-reaches-2296), and a payload fault can
[send the CPU into $1680 as code](trainer-grammar-faults.md#code-across-record-boundaries).
The replay pairs two actual fetches before inferring a call, including one
[across the page boundary at $16FF](trainer-transfers.md#reproduce-the-checks).

On П7, follow $2A20 and $2B1D instead. Page codes have a bias of 14 and
action payloads reserve 0 and 1. $37C9 has two roles.

## Follow a cassette field in both directions

This is the П7 string field. For П10 see
[the block transfer](trainer-block.md). Select **String cassette round trip**
in DAC or reproduce the [five commands](../docs/firmware-audit.md#store-and-reload-a-string).

At $36C6 eight stores go to $01FD down to $01F6. The editor loop uses B2:A0
for the source, B3:A2 for the destination, BE for remaining source bytes and
B5 for destination positions. $03E1 copies a byte before testing the
remaining counts. $03F2 tests BE first. With zero in ACC, subtracting a zero
BE sets W2 and selects space padding. Each output position decrements B5
even when padding, so a count of eight terminates after eight stores. At
$366A the same code copies the eight bytes back to $03EF down to $03E8. The
four spaces were already present in the field.

* To change the width, inspect the limit at $36AB and both counts before
  changing the editor loop.
* To change device status handling, inspect $1F7E before $1F83. The first
  decision uses W1 from IO across a store, the second tests whether the low
  reply nibble equals one. The recording follows the alternative through
  $1F88 with status two.

For the two-field loop and an early marker, see the
[short cassette record](alternate-paths.md#when-the-cassette-runs-out-of-fields).

## Reproduce the checks

Run [the reader build](../docs/firmware-audit.md#from-audit-events-to-the-instruction-reader).
[The executable operations](../tools/reader.mjs) drive the instruction text
and independently reproduce each recorded instruction. External replies and
memory presence come from the recordings.
[Path checks](../tools/reader-paths.mjs) predict selected multi-instruction
outcomes. Replay covers a subset of the audit. An unobserved outcome and an
impossible outcome have different meanings.
