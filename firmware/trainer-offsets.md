# One byte before the next dispatch

One changed bit in a recorded program can make the keyboard reject a letter
or make FORMAT reuse the previous field width. Each experiment compares two
copies of the same [block](trainer-block.md) at a fresh receiver. The intact
copy reports 0022. Changing only the checksum produces 0145 after the last
retry, then the same result as the intact copy. A payload fault leaves the
old checksum, also reports 0145 and changes the next result.

## Can the keyboard see the output state?

Press RECORD immediately after power on. Load the block on a second
trainer, then type A. The recordings named **p12-offset-empty** and
**p12-offset-sum** show the original and the checksum control. At
$0F4F, subtract the translated A ($41) from the last command ($1F).
The borrow takes the text path. The byte at $31 is zero. $0F54 reads
$5B from $0F56 and $0F5E accepts the character because $5E is zero.
$0F61 writes $41 to $50. The [second table](trainer-waits.md) uses
state zero again to resume at $15FA.

[Change bit two of payload $29](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0F54&recording=p12-offset-state&step=4092338&compare=p12-offset-sum&comparePc=0F54&compareStep=4092322#machine-code).
The final load now supplies four at $31. The dispatch reads $07 at
$0F5A and enters [the diagnostic ladder](trainer/0d_editor.asm) with
ACC zero. Add 2, 1, 2 and $15. The result $1A prints as octal 0032.
The poll resumes without accepting A. Neither $0F61 nor $15F2 runs
after this load. The same offset value at $0F58 rejects text during
execution. Changing only $0F5A would separate their responses.

A normal output operation also sets state four at $3FEE. Check the
next example. It restores two at $3D4C before another character can
take this route. The fault shows how the keyboard treats four, without
establishing a keyboard wait inside WRITE.

## One slash and two F fields

Record the following program after finishing with two dollar signs.
After TAPE press DISPLAY.

```text
PROGRAM
A=2.
WRITE(7,1)A,A
1FORMAT(F6.2/F9.2)
STOP
END
```

[Scan the FORMAT bytes](trainer/32_expressions.asm). The stored portion
at $00D0 is shown below. The cassette omits the A registers. Subtract
eight from the RAM address to locate each byte in the payload.

| RAM | Bytes | Read as |
|---|---|---|
| $D0 | C6 01 06 36 | F, one field, width six, printed digit 6 |
| $D4 | C4 02 32 | Point, two places, printed digit 2 |
| $D7 | C3 | Slash |
| $D8 | C6 01 09 39 | F, one field, width nine, printed digit 9 |
| $DC | C4 02 32 | Point and two places again |

At $3415 read through pointer two and advance it. The comparison at
$341A sends low bytes to $34A2. Except for apostrophe and right
parenthesis they simply resume the scan. $ED skips a link. For the
other high bytes add $40 modulo 256 and index the table starting at
$342C. The entry for $C2 contains $15. This sends the reader straight
back to $3415. Compare the [initializer](trainer-editor.md), where
the same $C2 introduces a repetition count.

| Replay suffix | Changed byte | Widths read at $133B | Display before STOP |
|---|---|---|---|
| lines, check | No change to the payload | 6, 9 | Two lines, with two and five leading spaces |
| slash | $D7, $C3 → $C2 | 6, 9 | One line, with five spaces between the numbers |
| second | $D8, $C6 → $C2 | 6, 6 | Two lines, both with two leading spaces |
| first | $D0, $C6 → $C2 | 0, 0 | Neither number |

1. [Compare the slash with the checksum control](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=342A&recording=p12-offset-slash&step=4097151&compare=p12-offset-check&comparePc=342A&compareStep=4097151#machine-code).
   The change bypasses $3455. There are no calls to send CR and LF
   between the two numbers. The next F still replaces six by nine at
   $34D4. To change only the slash behavior, inspect $342F.
2. [Lose the second F](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=342A&recording=p12-offset-second&step=4097362#machine-code).
   The scanner now passes the next bytes $01, $09 and $39 as
   separators. The point consumes $02 as usual. The last writer of
   $4B is still the **first** width store. The value in RAM explains
   the equal indentation.
3. [Lose the first F](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3407&recording=p12-offset-first&step=4096045#machine-code).
   The first point still ends the descriptor. Width and repetition
   count remain zero. For the next value $3407 decrements $48 to
   $FF. $340B now returns via $34A1, so the slash and second F are
   never fetched. This is separate from the [digit counter wrapping
   inside a field](trainer-format.md#when-the-width-wraps).

## Reproduce the comparison

Run `make firmware-reader RESTORED=1` and `python3 -m tools.trainer_block`.
The [chronological checks](../tools/trainer_offsets.py) verify the loaded
byte and its next reader, the actual slot, the sequence of width stores and
the last writer supplying the changed field.
