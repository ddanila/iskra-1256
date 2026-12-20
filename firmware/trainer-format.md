# How the trainer fits a number into a field

Predict the second number in this FORTRAN program. Compare
[a missing F](trainer-offsets.md#one-slash-and-two-f-fields) for a
second way to reuse a field width.

```text
PROGRAM
I=2
WRITE(7,1)I,I
1FORMAT(2E9.1)
STOP
END
```

The trainer prints `  0.2E+01        2`. Open
[the second test at $13A2](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=13A2&recording=editfield-twice&step=114555#machine-code)
and compare [the same test with parentheses](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=13A2&recording=editfield-repeat&step=123625#machine-code).
With `2(E9.1)`, both fields now say `0.2E+01`. Use **Repeat the
parenthesized group** to see where the second pass starts.

These are trials of what the ROM accepts. For a contemporary comparison,
the IBM Series/1 FORTRAN IV manual describes
[repeat counts](https://www.bitsavers.org/pdf/ibm/series1/GC34-0133-0_FORTRAN_IV_Language_Reference_Feb77.pdf#page=46),
[E and its type constraints](https://www.bitsavers.org/pdf/ibm/series1/GC34-0133-0_FORTRAN_IV_Language_Reference_Feb77.pdf#page=52)
and [F output](https://www.bitsavers.org/pdf/ibm/series1/GC34-0133-0_FORTRAN_IV_Language_Reference_Feb77.pdf#page=53).
That dialect associates E with a real or double precision value. It
does not specify what this trainer should do with an integer and E.

## Which operation sets the type?

At [the FORMAT entry](trainer/3c_fortran.asm#L125) П9 copies pointer
four to eleven, skips two bytes and sets two different counts to one.
The selector at $342A uses the same $C0…C9 alphabet as [the listing](trainer-debug.md).
For example $C5 + $40 wraps to five. Slot $3431 contains $65.
[E enters at $3465](trainer/32_expressions.asm#L634) and F one byte later.

| Page-zero byte | Writer | Meaning at output |
|---|---|---|
| $3D | $2CFA, $346A, $3491 | Value type, then any override from a new descriptor |
| $3F | $3466, $3493 | One for E, zero for F or I |
| $48 | $3C8E, $34D4, $3407 | Number of uses of this field, including the current use |
| $49 | $3C91, $34D4, $3446 | Repetitions of a parenthesized group |
| $4B | $34D4 through $34DA | Total columns w |
| $4C | $34D4 through $345F, $3495 | Places d after the point, cleared by I |
| $5B | RUN or D-RUN | Available precision, six or twelve digits |
| $5C | $3FEB, $3D49 | $82 for formatted output, zero on leaving field I/O |

1. On each pass $3D5F loads a value. $2CFA writes its real bit to $3D.
   For I this is zero. $3D61 calls [the format reader](trainer/32_expressions.asm#L527).
2. On the first pass $3407 decrements one to zero. Save the list
   cursor in pointer one and fetch FORMAT through pointer eleven.
   The E code sets $3F to one and $3D to $10. The count and width
   are two and nine. $C4 supplies one place. Save the next format
   position in eleven and return pointer two to the list.
3. On the next pass $2CFA clears $3D again. Two decrements to one.
   $340B returns immediately, leaving $3F at one. At [the formatter](trainer/10_translation.asm#L816)
   A5 now receives zero. The test at $1342 skips the E width check.
   At $13A2 zero minus one borrows. $13A4 checks the integer width
   and $13B3 selects integer output.
4. With parentheses the two goes into $49 instead. The field count at
   $48 is one. On the second pass [the group loop](trainer/32_expressions.asm#L600)
   decrements $49 and reads the E code again. $346A replaces the type.
   Spelling out `E9.1,E9.1` gives the same result. A single `E9.1`
   also reuses E, after the [line break](trainer/32_expressions.asm#L699).

For a control, change I to a real A in **editfield-real**. The second
value already supplies $10. In **editfield-integer** the same effect
works in reverse. `2I9` prints the real A first as `2` and then as
`2.`. **editfield-array** shows that loading another element of I
is enough. It need not be a new name.

## The shortest fields

[The minimum width](trainer/10_translation.asm#L832) is tested before
zero, the sign and rounding. E uses a full-byte comparison of six
minus w at $134B. W2 set means w ≤ 6. F tests w minus three at $1354.
An insufficient width sends w copies of $24 to the output path.
The terminal transcript spells the currency sign as `$`.

| Input | FORMAT | Output | Reason |
|---|---|---|---|
| 1.0E−63 | [E6.1](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=134C&recording=field-six#machine-code) | `¤¤¤¤¤¤` | Six columns fail before the sign test |
| 1.0E−63 | E7.1 | `0.1E-62` | Six fixed characters and one digit |
| −1.0E−63 | [E7.1](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=13FC&recording=field-minus#machine-code) | `-0.E-61` | The minus takes the last column |
| −1.0E−63 | E8.1 or E8.2 | `-0.1E-62` | Space for one digit in either case |
| 9.9E63 | E7.1 | `0.1E+65` | One digit rounds up |
| 9.9E63 | E8.2 | `0.99E+64` | Keep both digits |

The change from −62 to −61 is reproducible. In **field-minus**, B2
is $C1. Strip bit seven and extend bit six. Incrementing the signed
scale gives $C2, or −62. BA is zero. At [rounding](trainer/10_translation.asm#L1011),
$0962 dispatches via $097C to $08C7 and clears the working group.
B2 is now $40. The low bit of $C1 + $40 is one, so $13FC saves $C3,
or −61. The sign was already printed. $142D skips the digit loop.

A real field saves the original pairs to $10…17 and B2 to $65.
[The return path](trainer/10_translation.asm#L1154) restores both.
Compare **field-low** with **field-zero**. Both enter with B2 = $40,
but only the latter has a zero leading pair. With $10 in pair seven
the signed scale is −64 and E7.1 gives `0.1E-63`.

## Why F can print an exponent

Use `A=1.0E6` with `F16.3`. [RUN](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1456&recording=wide-s-fit#machine-code)
gives `1000000000E-03` after five spaces. [D-RUN](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=143F&recording=wide-d-fit#machine-code)
gives `1000000.000` after the same padding.

A0 starts at seven, the distance to the point. In RUN, six packed
digits exhaust A2 before A0 can reach zero. BA still requests four
digits. $144F emits all four zeros without calling $143F. A3 still
says the point has not appeared, so [$1456](trainer/10_translation.asm#L1111)
saves 1 − 4 = $FD. A nonzero residual selects E even for F. In
D-RUN the seventh digit reaches the point and the exponent is omitted.

Now keep w = 176. With seven integer positions, no sign and enough
room, BA starts at 7 + d and the remaining padding is 1 + d.
The residual at $1456 is therefore −d modulo 256.

| d | Residual | Sent to $00AF | Printed suffix |
|---:|---|---|---|
| 0 | $00 | No call | No point or exponent |
| 64 | $C0 | $40 | `E-64` |
| 65 | $BF | $BF | `E+63` |
| 128 | $80 | $80 | `E+00` |
| 129 | $7F | $7F | `E+<7` |
| 156 | $64 | $64 | `E+:0` |
| 157 | $63 | $63 | `E+99` |
| 160 | $60 | $60 | [`E+96`](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=00BF&recording=wide-160#machine-code) |
| 161 | $5F | $5F | [`E+95`](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=00BD&recording=wide-161#machine-code) |

[The sign test](trainer/10_translation.asm#L1129) adds four to the
high nibble. Only $C0…FF carry. The [scale packer](trainer-scales.md#why-subtract-six)
drops bit seven. It returns $A0 for 100. Adding $30 to the high
nibble gives $3A, which explains the colon. The original exponent is
restored after the final character.

## When the width wraps

With `A=1.0E63`, A0 is 64. Width 64 fails the preliminary check
because the point requires one more position. At width 65 or more the
[next check](trainer/10_translation.asm#L1196) computes the layout
in a byte. Hold w at 219 and vary d.

| d | 64 + d + 1 in BA | Leading spaces | BA after reserving the point |
|---:|---|---:|---|
| 190 | $FF | 0 | 218 after capping the total at 219 |
| 191 | $00 | 219 | 255 |
| 192 | $01 | 218 | 0 |
| 193 | $02 | 217 | 1 |

At d = 191, BA requests 255 digits and A2 supplies six. The zero
padding path sends another 249 zeros and the adjustment leaves 65.
At d = 192, [both counters start at zero](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=13FE&recording=span-192#machine-code).
The F path enters the loop directly. E with no places would have tested BA
at $142D. F sends a digit first. Each counter then wraps to 255.
Both reach zero after 256 digits.

```text
pair = 7
repeat
    write high half, then low half on alternate passes
    after a low half, pair = byte(pair − 1)
    if the point is still ahead, count down A0 and emit it at zero
    BA = byte(BA − 1)
    A2 = byte(A2 − 1)
    if BA = 0, leave the loop
    if A2 = 0, pad the remaining positions and leave the loop
```

[The digit reader](trainer/10_translation.asm#L696) uses page zero.
After reading the eight pairs at $07…00 it continues from $FF down
to $88. In **span-192** the original digit `1` is at $B5 as $31.
Output digits 165 and 166 are therefore `31`. Change only that digit
to `2` in **span-digit** and the pair becomes `32`. In both runs
$A8 holds $E0, giving `>0`, and $88 holds $04, giving `04`.
The extra characters include program text interpreted as nibbles.
The formatter does not modify that text.

### Why DISPLAY waits

The formatted line begins at row eight. With d = 192 it uses w − 1
spaces, 256 digits and one point. At
[width 191](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0CD8&recording=span-w191#machine-code)
that is 447 cells. The cursor ends on row 14 at column 63.
At [width 192](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0CE3&recording=span-w192#machine-code)
cell 448 advances to row 15. With printer echo off, $0CE3 clears
console_mode. The formatter finishes, then $0F16 repeats the poll.
[Another DISPLAY](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0C38&recording=span-w192-resume&step=164873#machine-code)
tests row 15 and printer echo again. This time $10F1 sends $03 to
the screen through $0C38. The field disappears before STOP is printed.
In **span-192** the width is 219. The same row test
fires while there are still digits to send.

## Reproduce the comparisons

Use the [actual programs and keys](trainer-replays.json) in the groups
**Repeating a FORMAT**, **The shortest fields**, **Wide F fields** and
**When the width wraps**. Run `make firmware-reader RESTORED=1`.
[The guide checks](../tools/trainer_formats.py) tie each stop to a
specific store, read or successor. [The algorithm checks](../tools/format-algorithms.mjs)
compare the incoming RAM with each selected nibble and character.
The audit compares each retained keyboard run with the circuit model.
`make firmware-digits` separately checks the count conversions
without treating initialized registers as keyboard evidence.
