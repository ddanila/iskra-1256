# Follow a trainer value from entry to display

Open [the assignment gate in DAC](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=3F91#machine-code).
Expand **Follow execution**, select **ALGOL 60 · X[1] ← -1.5** and
compare with **FORTRAN IV · I(1) ← -1.5**. Under **Program, input and
terminal output** the two programs include their terminators. The
[replay list](trainer-replays.json) gives the source, subsequent keys
and expected terminal suffix for every example here. A final space on
a numeric input completes the field. The incomplete subscript example
stops on the offending key.

Both programs store a negative fraction in an integer array and copy
the element back to a real variable. Predict the first byte written.
The ALGOL program writes $15. The FORTRAN program writes $10.

## Which digits survive assignment?

[П9 at $3F7C](trainer/3d_translator.asm) chooses a one-byte Boolean
when control bit five is set. Otherwise $3F88 calls
`apply_pending_conversion`. The index path also calls that helper at
$3AC2 after clearing the control flags. Register names below are
[local to these operations](trainer/memory.inc).

```text
if (RAM[$44] & $10) = 0 and RAM[$3D] ≠ 0
    RAM[$3D] ← 0
    if RAM[$38] = 0  call П10 $0878 with ACC = 0
    else             call П10 $0879 with ACC = 0
```

The two
[П10 entries](trainer/06_arithmetic.asm) share the store at $087A.
ALGOL executes two increments. FORTRAN ($38 = $80) executes only one.
A3.low retains the mode when the code selects page zero. ENTIER enters
at the store itself, with zero. The [subunit and range
tests](alternate-paths.md#integer-assignment) precede the digit cutoff.

At $08F3 calculate `s = ((B2 + 1) × 8) & $FF`, including the sign bit.
A2 receives s and A0 receives `byte(7 − (s >> 4))`. The scale factor
encodes one digit as half a byte of displacement. The sign bit drops out
of the product. This calculation locates the cutoff. The later mode
test determines whether to use it.

* **fortran-indexed** has B2 = $80. With A2 = 8 and A0 = 7, $0907
  sees a negative value, then $0916 returns to the mode-one fill at
  $0909. Adding eight to the low nibble carries. $090E clears the low
  digit of $15 and the pairs below it. The sign remains set.
* **fortran-even** has B2 = 1. A2 = $10 and A0 = 6. The addition
  has no nibble carry. $0911 clears entire pairs beginning with $50,
  leaving $12 at $07. **fortran-half** skips both fills and clears
  the group via $08C7.
* **algol-indexed** takes $0902 → $0950. This entry supplies $57
  to the count at $0922. It bypasses the sign and fill tests above.

Choose **Stored value** and **Stored value · 2**. The first is the
write to the array. The second is readback into A. Each address is
the first digit pair. The final byte holds the sign and exponent.

| Replay | Array | A | Bytes at each destination | Printed number |
|---|---|---|---|---|
| algol-indexed | $00F7 | $00FF | 15 00 00 80 | −1.50000 |
| fortran-indexed | $0107 | $00F8 | 10 00 00 80 | −0.100000E+01 |

The second ALGOL store crosses a page. Watch the carry at $3E63,
then the header write to $0102 at $3E83. To change conversion, inspect
the caller and the mode at $087A. Changing the shared copy loop would
also change assignments that bypass conversion.

## Why 1000 reports a range error but 10000 passes

At twelve-digit precision, compare these four ALGOL assignments.
All pass the first nibble comparison at $08E4. The table gives ACC
after the last subtraction at $0925. The final borrow depends on
the low nibble immediately **before** subtracting one.

| Replay | I receives | B2 | ACC | $0926 leads to | Bytes written |
|---|---:|---|---|---|---|
| count-small | 100.0 | $02 | $60 | $092B return | 10 00 00 00 00 00 02 |
| count-limit | 1000.0 | $03 | $5F | $0928 error | 10 00 00 00 00 00 03 |
| count-pass | 10000.0 | $04 | $5E | $092B return | 10 00 00 00 00 00 04 |
| count-repeat | 1.0E19 | $13 | $4F | $0928 error | 10 00 00 00 00 00 13 |

In mode two the failing condition here is
`($57 + precision − B2) & $0F = 0`. At precision twelve the low nibble
of $57 + 12 is three. Exponents 3 and 19 give the same borrow. At
precision six it would be thirteen, already excluded by $08E4 on this
path. This is a property of the instruction sequence. The reason for
the chosen bias remains open.

The dispatch at $0928 reads $E6 at $092A and enters $08E6. The
diagnostic call at $08EC returns. In **count-limit** the display stops
at error 0104, yet the assignment still writes all seven bytes to
$00DE–00E4. In **fortran-limit** the earlier $08E4 test selects
the same diagnostic and the store writes `10 00 00 06` to $00EE.
Read the **Stored value** checkpoint to distinguish a reported error
from an abandoned write. In **resume-count-limit** and
**resume-fortran-limit**, a second DISPLAY lets an assignment read those
same records. [Follow the read](trainer-calls.md#why-the-header-comes-last)
through the digit groups and the separate header byte. In
[an addition after 0104](trainer-links.md#what-survives-a-conversion-error)
the saved left operand can restore the real bit even when the
right operand is an INTEGER result.

## Where the indexed result goes

For the one-dimensional numeric arrays here, subtract the declared lower
bound from the subscript. An exact first-element offset in
**array-subscript** takes $3F61 → $3F75 and keeps the base unchanged.
The zero test checks both B2 = $40 and the leading pair. With nonzero
offset and control bit six clear, $3F6D selects the record stride.
The [pointer adder](trainer/23_workspace.asm) at $25EF adds A1:A2 to
A3:A4, carrying out of the low byte. The high byte wraps at 256.

| Replay | Index minus lower bound | Record | Base | Displacement | Address |
|---|---:|---:|---|---|---|
| array-subscript | 0 | 4 bytes | $00E1 | 0 | $00E1 |
| array-double | 1 | 7 bytes | $00EF | 7 | $00F6 |
| array-stride | 64 | 4 bytes | $00E7 | $0100 | $01E7 |
| array-long | 64 | 7 bytes | $00ED | $01C0 | $02AD |

For four bytes, $3E2E doubles twice. For seven, $3E00 retains n at
$7E:$7F and forms 2n, 3n, 6n and 7n. In **array-long** the sum
$ED + $C0 produces $AD and an extra page. $3F75 clears the offset
after adding it. For the displayed subscript, [П9 at
$33A5](trainer/32_expressions.asm) emits the opening bracket, formats
the index at $33AC and supplies the closing bracket at $33AE.

* **missing-index** stops in translation. The selector at $23C4
  reaches $23FB. Slot $23FD sends it to $244B for 2060.
* **fraction-index** reaches execution. $3AC2 leaves 1.1 intact.
  Subtracting the lower bound leaves 0.1. B2 = $7F gives $3F after
  masking, so $33F1 takes the error path for 0104.
* **unset-number** sees a leading $FF at $32D9. **unset-boolean**
  sees $FF at $32CB and clears $42. Both use the offset −3 at $32DB.
  $45 − 3 selects 0102, followed by the group clear. The numeric
  field shows 0.0 and the Boolean field shows FALSE.

## Read and print a list

In **array-io**, enter `1 2 3 4 ` after DISPLAY. The first two numeric
records go to $00E4 and $00E8. The next two replace those records.
The output list names X twice, so both appearances show 3 and 4.

After each field $3D66 tests the remaining count at $7E:$7F. Zero
continues the list at $3D72. A nonzero count takes $3D6C → $31F6
and crosses to [П10 at $0DF6](trainer/0d_editor.asm). Mode zero
prints a space. Mode $82, seen in **format-reversion**, returns at
$0DFF without adding one. Back in П9, $3FC0 advances pointer seven,
$3FC2 decrements the count, and $3D70 repeats the operation. In the
FORTRAN program the second appearance of X also takes $34B3 → $34B5
to restore the FORMAT position from pointer ten into pointer two.

**quoted-text** and **quoted-prompt** share the quoted argument at
$1EAD. The [list grammar](trainer/1a_shared_tables.asm) reaches it via
$1B75 for output or $1B60 for input. The execution selector seven reads
$357B and reaches $3584. The copy at $34DF sends Y, E and S via $2138,
stops on the closing quote, then returns to $3588. The caller adjusts
the stack once and reads the next code. The prompt continues with A.

## Which kind of field?

The [input and output code](trainer/10_translation.asm) uses $3C for
Boolean output and $42 for the value. In **boolean-true** and
**boolean-false**, $1142 reads a translated token and echoes it.
The comparison with $EA accepts FALSE immediately. $E8 passes the
second comparison and adds one. $114B saves the resulting byte.
In **boolean-retry**, a digit 1 fails both comparisons, reports 0137
and retries the same field before accepting TRUE. $3F85 writes one
byte through pointer seven. On output, $132B selects $E8 directly
for nonzero or adds two for zero. $0CAE expands the token. For
**boolean-literal** the unnamed field takes $3D88 → $2DB1 to insert
a space and clear the remaining count first.

| Replay | Decision to inspect | Observable effect |
|---|---|---|
| input-plus | $117E → $1188 | Accept +1 |
| input-e | $1193 via $1195 → $1226 | E before a mantissa reports 0107 |
| input-exponent | $123A → $1243 | 1.2E+ followed by space reports 0112 |
| algol-zero-field | $137A → $1374 | Print one zero |
| format-zero-field, format-subunit | $137A → $137C | I8 prints seven spaces and zero for 0 and −0.1 |
| format-i8-limit | $13B8 → $13BA | Eight digits exceed precision six, giving six currency signs |
| format-exp | $0962 → $097C, slot $097E → $08C7 | E7.1 on −0.1 clears the group and prints −0.E+01 |
| format-no-places | $14CA → $1482 | F3.0 on −0.1 prints −0. |
| format-tiny | $14CE → $14D9 | F4.1 on 1.0E−6 prints a leading space and 0.0 |
| format-wide | $14B1 → $14B3 | F20.14 on 12345678 caps BA from 23 to 20 before field splitting |

See [the FORMAT comparisons](trainer-format.md) for the first rejected
E width, the effect of repeating a descriptor on an integer, and the
case where a fixed field sends a signed scale through $1476. Follow
the [wrap from $00 to $FF](trainer-format.md#when-the-width-wraps)
to see which characters can come from the program itself.

## Reproduce the comparisons

Run `make firmware-reader RESTORED=1`. The [contact
builder](../tools/reading_cases.py) checks the source against the
[retained audit inputs](audit-runs.json). The native and circuit runs
must agree before accepting new instruction boundaries. The browser
check compares the displayed glyphs. The [guide checks](../tools/trainer_paths.py)
verify the specific branches, table reads and destination bytes.
[Independent predictions](../tools/reader-paths.mjs) use incoming
registers and RAM to check the calls, mode, nibble cutoff, pointer
arithmetic and complete numeric writes in the step recordings.
