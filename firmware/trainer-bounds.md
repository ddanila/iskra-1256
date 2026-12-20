# When the limit test itself overflows

Enter this program on a cold trainer with 4 KiB of RAM, finish with
`$$` and press DISPLAY. A positive step points away from the limit.
The loop looks easy to skip. Instead the display says `!0114 ERROR`.

```text
BEGIN
REAL A,X;
A:=0;FOR X:=9.0E63 STEP 1 UNTIL -1.0E63 DO A:=1;
ВЫВОД(A)
END
```

Replace 9 with 8. Now it skips the body, prints zero and stops normally.
The [two scale tests](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=066C&recording=bound-overflow&step=201903&compare=bound-skip&comparePc=066C&compareStep=201809#machine-code)
show why. The trainer actually subtracts the counter from the limit.
The first magnitude needs a leading 1 at scale 64, one beyond the
[positive scale limit](trainer-scales.md). The second fits at scale 63.

## Two sign changes

Compare the FOR program with the ordinary assignment `A:=A-X` after
setting A to 9 × 10⁶³ and X to −1 × 10⁶³. For the FORTRAN version use
`A=A-X`. All three cases print 0114. To distinguish them, inspect
[the address read at $0059](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0059&recording=bound-overflow&step=201912&compare=minus-overflow&comparePc=0059&compareStep=203615#machine-code).

| At the subtraction | A−X in either language | ALGOL limit test |
|---|---|---|
| First group, header B2 and leading pair at $07 | X, BF 10 | limit, BF 10 |
| Second group, B3 and $0F | A, 3F 90 | counter, 3F 90 |
| Toggle bit seven | B2 at $3D9F in П9 | B3 at $0386 in П10 |
| Entry in П9 | $32F8, add $10 | $32F6, add $10 twice |
| Dispatch in П10 | $0857 to $038A | $0858 to $0386 and then $038A |
| Saved A3 | $14 | $24 |
| Error slot | $0048 | $0049 |

At $03CE the packed addition carries out. The shift at $03D3 makes
room for a leading 1. $03D8 increments the scale to $40. The sign
is still separate. At $0666 the test takes the top two bits of
`byte($C0 + B2)`. For $40 these bits vanish. The store at $066B
preserves W1 from the mask, so $066C takes the error route.

The dispatches at $067F and $08B3 lead to $02F2. ACC is zero. Subtracting
the low four of A3 gives $FC. W1 is clear, so $02F3 selects $02F8.
The high digit indexes the row starting at $0047. Both slots give $4C,
printed in octal as 0114. A low digit of zero would have selected
the function row at $0038, using the low digit of RAM $35. Compare
[SH and TH](trainer-scientific.md) for the earlier write to that byte.

**Where to change the behavior.** The two constants let the firmware
report different codes for an overflowing addition and an internal
subtraction. Changing $0049 would also affect the bound subtractions at
$34C0 and $3A7E. To change only the loop comparison, start at $328F.
The [relational operators](trainer-order.md) already have paths that
compare signs and digits without forming a difference.

## After the display

The reporter writes one to $5E and clears $60. It returns through $2147,
$005D and $02FA. The next instruction at $32FD merges the operand types.
Follow $32FF to see which caller receives the result.

* At $3D99 the evaluator resumes the precedence test. In
  [FORTRAN](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E83&recording=minus-overflow-f&step=175010#machine-code)
  the assignment crosses a page boundary. $3E55 fills $00FE…$0100 and
  $3E83 writes $0101. ALGOL writes $00ED…$00F0. Both store
  `10 00 00 40` despite the error. The smaller, successful subtraction
  stores `90 00 00 3F`.
* At $3291 the loop tests for zero. $0995 first checks B2 for $40.
  For that header $099A loads $07, and $099C supplies the W1 used at
  $3293. A zero leading pair accepts equality. After the overflow $07
  still holds $10, so execution takes the sign test. The loop flag can
  be one even while the pending error prevents another body execution.

The sign of the step has moved from $30 to $42. For a nonzero result
$3295 adds the header to this sign, either zero or $80, modulo 256.
The final addition of $80 carries exactly when the two signs differ.
$329A then skips the increment, so $329D writes zero. Equal signs or a
zero difference give one. In `bound-descend` the saved sign is $80 and
the successive differences are −1, 0, 1. The flags are 1, 1, 0.
The zero goes through $0678 and returns at $09D6. The nonzero results
return through $07F1. $385F tests the saved flag in ALGOL.

## What the first DO compares

Try changing only the step in a FORTRAN program.

```text
PROGRAM
A=0.
DO3I=3,1,1
A=A+I
3CONTINUE
WRITE(7,1)A
1FORMAT(E14.6)
STOP
END
```

[Compare the first exchange](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3C2F&recording=bound-one-f&step=205634&compare=bound-two-f&comparePc=3C2F&compareStep=205636#machine-code).
With step one, the body adds three once. With step two it never runs.
The first group holds the step, the second the counter three. On this
first pass $3273 sees the incoming one at $42 and skips both the
addition and the store. $3C2F then exchanges the groups. $3C31 loads
the limit into the first group, replacing the three. The second group
still holds the step. The first test therefore computes 1−1 or 1−2.
Equality takes $3C42 to $3CDB. A negative result with a positive step
goes to $3C44. This also explains the [past-limit example](trainer-control-flow.md).

On the next pass with step one, $3273 sees zero. The addition at $3275
leaves four in the first group. $3277 stores it before the exchange.
This time the test is 1−4. ALGOL takes a different path at $3DB3 and
loads the actual counter on the first pass too.

To make the initial DO test overflow, keep the initial value at one
and select −9 × 10⁶³ as the limit and +1 × 10⁶³ as the step. Compare
`bound-overflow-f` with `bound-skip-f`. They reach the same П10 slots
as the two FOR examples through the other caller at $3C37.

## Check the predictions

Run `make firmware-reader RESTORED=1`. The [input programs](trainer-replays.json)
in **Two routes to error 0114** include both signs, both languages and
a nearby in-range case. [Chronological checks](../tools/trainer_bounds.py)
follow each pass to the next reader of the loop flag or the final four
assignment bytes. The [pseudocode checks](../tools/bound-algorithms.mjs)
predict the zero and sign tests from the pre-call digits and check both
diagnostic rows. A slot inferred from its column is distinct from a
recorded read.
