# When a changed tape byte becomes a program word

A bad checksum does not undo the load. Does the trainer ever use the
changed byte? In the first example it lists the address as text. In the
second it computes four correctly and sends the result to the wrong page.

In the [DAC byte map](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer#rom-audit)
choose the trainer, open **Trace the transfers and compare error paths**
and select **Program field**. Expand **Source sent to RECORD** or use
[the original inputs](../tools/trainer_block.py). **Compare the two copies**
runs RECORD once. Two fresh machines receive the bytes, one with the
selected bit inverted. Neither inherits RAM or the return stack.

The [payload](trainer-block.md) skips $18…$1F. Above that gap subtract
eight from the RAM address to find the tape offset. On a changed copy,
[the store at $15A5](trainer/10_translation.asm#L1441) writes the same
changed byte three times. The final checksum comparison reports 0145.
[The recording checks](../tools/trainer_record_fields.py) find the next
read at $2133 and check the **last writer** all the way back to TAPE.
These paths establish what the firmware does with a damaged block.
Whether the translator can supply the same fields on its own remains open.

## A COMMENT ending inside its address

Start with `COMMENT A;` between a REAL declaration and `A:=1`.
Use TAPE, DEBUG and DISPLAY. At $00B8 the translator left `8E BD 00 20 41 3B`.
The end address is little-endian. Pointer two advances past the word
to the space at $00BB. Pointer four receives the end. In the
[unchanged recording](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=36D2&recording=p12-field-normal&step=1370849#machine-code)
the end is later. DEBUG reads the body normally.

| Payload change | Four starts at | Bytes read through four before listing the body |
|---|---|---|
| None | $00BD | None |
| $B1, bit 2 | $00B9 | B9 00 |
| $B1, bit 3 | $00B5 | 3B 21 EC 8E B5 00 |
| $B2, bit 4 | $10BD | Zero from each uninstalled address through $10FF |

Follow [the first extra read](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=36D4&recording=p12-field-short&step=4096128#machine-code).
The [loop at $36D4](trainer/32_expressions.asm#L1253) calls $2BFA.
It reads through four into BF and advances four alone. $36D6 calls
$331F. Mode two passes BF to the [encoded output helper](trainer/32_expressions.asm#L295).
Thus $B9 prints 9 and the next byte sends a zero. The terminal transcript
marks the latter with `<00>`. On equality $36D2 leaves the loop.
[The next program read](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=p12-field-short&step=4096476#machine-code)
still sees the space. With $00B5, even the $8E that introduced the comment
passes through the helper, expanding into another COMMENT.

Why does an end on page $10 also enter the loop? On different pages
[the subtraction at $2087](trainer/20_pointers.asm#L213) computes
`page(two) − page(four)`. The first result is $F0. W2 reports a borrow,
but the [branch](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=36D2&recording=p12-field-extra&step=4096120#machine-code) uses W1.
The low digits are both zero. There is no low-digit borrow. After
$1100 − $10BD = 67 reads, zero minus $11 gives $EF and
[W1 clears](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=36D2&recording=p12-field-extra&step=4106225#machine-code).
The zeros describe this model with 4 KiB installed.
See [ordinary COMMENT handling](trainer-debug.md#three-ways-to-handle-a-comment)
for the difference between DEBUG and RUN.

## An EXTERNAL result that lands a page early

The FORTRAN main unit declares `EXTERNAL F`, assigns `A=F(2.)`
and prints A. The other unit defines `F(X)` with `F=X*X`.
Use TAPE and DISPLAY twice. In this record, addresses are high byte
first. At $00AD the four bytes are `84 D1 00 EA`.

* [The original](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3665&recording=p12-field-link&step=1366478#machine-code) has bit six set
  and bit five clear. $3665 goes to $364F. The result link at $00EC
  still points to $0116.
* Bit five of payload byte $A6 changes $D1 to $F1.
  [The same test](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3665&recording=p12-field-flag&step=4091755#machine-code) now falls
  through. [Selector $42](trainer/32_expressions.asm#L1150) loads four
  from $00AF…$00B0 and restores two. Adding two skips the tag and
  control at $00EA. $365F replaces the link at $00EC…$00ED with $011D.
  The same control bit selects a single $FF marker for the new slot.

Compare the following bytes **before** the function stores its result.

| Field | Unchanged | Bit five set |
|---|---|---|
| Result starts at | $0116 | $011D |
| Following `0F FB` | $011D…$011E | $011E…$011F |
| Saved address `01 0F` of A | $011F…$0120 | $0120…$0121 |
| Fourth result byte | $0119 | $0120 |

The multiplication still produces four. The [pair store](trainer/3d_translator.asm#L392)
writes `40 00 00`. [The scale store](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E83&recording=p12-field-flag&step=4100268#machine-code)
writes zero. That fourth byte is the page of A in the changed layout.
The subsequent assignment therefore goes to
[$000F](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=p12-field-flag&step=4101498#machine-code) instead of
[$010F](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=p12-field-link&step=1375995#machine-code).
[Reading A](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E9A&recording=p12-field-flag&step=4103165#machine-code) still returns $FF.
The trainer reports 0102 and prints 0.0.

Use **p12-field-link-list** and **p12-field-flag-list** to follow the same
assignment with DEBUG. As a control, **p12-field-link-class** changes
bit four instead. $C1 also fails the checksum. Bit five is still clear,
so the original binding survives and A prints as `0.400000E+01`.
This separates the effect of the control bit from the diagnostic itself.

To check the visible screen separately from the computation, follow
[the clear with $F1](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0C38&recording=p12-field-flag-list&step=4116742#machine-code).
The extra diagnostic brings the text to the end of the screen before
the FORMAT line. $03 erases the result. With $D1 or $C1 the
[first STOP has already printed](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0C38&recording=p12-field-link-list&step=1393351#machine-code)
when the screen clears. Expand **Program, input and terminal output**
to compare the original sequence with the surviving lines.

For an intact example, [translate a Boolean procedure with КОД](trainer-units.md#a-boolean-link-without-a-tape-error).
Its $E1 control reaches $3667 directly. Compare the result type
and link with the changed $F1 in the recording above.
