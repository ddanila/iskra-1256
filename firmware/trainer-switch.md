# Which label follows an index error?

Run this program with DISPLAY. Press DISPLAY again after 0013.
The result is four. Repeat with `T[2]`. It is now three, although
both entries of T lead to J.

```
BEGIN
REAL A;SWITCH T:=J,J;SWITCH S:=L,M;
A:=0;GO TO T[1];J:GO TO S[1000];L:A:=1;M:A:=A+3;
ВЫВОД(A)
END
```

Follow [the return in the first case](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2356&recording=switchprev-first&step=329841#machine-code)
and [the same return in the second](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2356&recording=switchprev-second&step=329952#machine-code).
The first selection wrote one or two to $7E:$7F. The second exponent
is three. At $2314 the full-byte subtraction has no borrow, so the
converter reports octal 0013 **before it writes to either byte**.
The return at $2356 goes to $3B4C with the first index still there.

The [SWITCH handler](trainer/32_expressions.asm#L2432) checks the page
and compares the offset with the length. One selects L, which sets
A to one before M adds three. Two selects M directly. **switchprev-part**
first uses 2.1, with the same effect as two. **switchprev-reset** changes
the second expression to `S[2]`, replacing the first index normally.

## The boundary at 256

Use **switchsize-byte** and **switchsize-carry**. Each has a single
list `S:=L,M`. Both end with 0103 and name S. The paths diverge
at [the hundreds conversion](trainer/23_workspace.asm#L85).

| Index | Source pairs at $07, $06 | Low-byte sum | Word | Decision |
|---|---|---|---|---|
| 255 | $25 $50 | 200 + 55 | $00FF | [Length less than 255](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B56&recording=switchsize-byte&step=316639#machine-code) |
| 256 | $25 $60 | 200 + 56 | $0100 | [Page nonzero](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B4F&recording=switchsize-carry&step=316636#machine-code) |
| 1000 | $10 $00 | No conversion | $04DE | [Page from a name search](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B4F&recording=switchsize-overflow&step=318520#machine-code) |

At $2328 subtract the high digit six times to convert a packed
byte to binary. For 56, $56 is 86 in binary and 86 − 6 × 5 is 56.
The hundreds contribution comes from [two rows shared with code](trainer-operands.md#a-call-made-of-priorities).
Adding $C8 sets W2 only in the second sum. The store preserves W2
for [$234B](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=234B&recording=switchsize-carry&step=316630#machine-code).
$2350 increments the high byte and returns via $2351. The calculated
indices `255+1` and `2**8` and the D-RUN control agree.

**switchafter-neg** fails the sign test at $3B44. **switchafter-tiny**
has become zero before $3B48. Neither gets as far as the size conversion.
**switchafter-half** and **switchafter-almost** select M for 2.5 and 2.9.
For an index that fails with 0103, $3B5E advances pointer zero by three
and the firmware resumes scanning. A second DISPLAY reaches L by
falling through. With `L:A:=3;M:A:=A+1;N:A:=A+1` the result is five.

## Counting from zero

Replace T with an unused `ARRAY X[1:2]` before S in the single-list
example and use `S[1000]`. The upper bound survives in $7E:$7F.
The [selection after the error](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B56&recording=switchprev-array2&step=360740#machine-code)
still reaches M. Bounds of one and three give L and 0103 respectively.

In [the bounded recording](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B56&bounded=switchprev-zero&step=408858#machine-code)
the bound is one and `X[1]:=1` comes before `A:=1`. The offset
calculation ends by clearing both size bytes at $3F75 and $3F77.
The old word is now zero. This passes the length test because the
machine only checks that the index does not exceed two.

```
cursor = pop_word() + 5
repeat
    page = read_and_advance(cursor)
    if page >= $20
        continue
    left = byte(left - 1)
    if left == 0
        follow(page, RAM[cursor])
        break
    cursor = word(cursor + 1)
```

$3B6D adds $E0 to skip spellings and punctuation. Each address
consumes one decrement even when its offset also looks like a page.
$3B72 writes back to A6 and clears ACC. At $3B73 zero minus the
new A6 sets W2 only for zero. Starting at zero therefore takes
256 decrements. The [last one](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B74&bounded=switchprev-zero&step=421892#machine-code)
selects a zero page with an offset read from $030B. The link at zero
also points to zero. The [period check](../tools/trainer_periods.py)
compares all 87 instructions of two passes, their memory accesses,
RAM and the hardware stack. The recording ends at a chosen instruction
boundary. No key wait has occurred.

For comparison, [ALGOL 60 §3.5.4](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=20)
defines the entries from one through the length of the list.
[Section 4.3.5](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=23)
specifies no transfer for an undefined switch designator. The
stale-word behavior above comes from the trainer circuits. It is
unsafe to depend on that behavior in a source program.

[The guide checks](../tools/trainer_selections.py) identify the
last writes before the error. [The algorithm checks](../tools/selection-algorithms.mjs)
predict the conversion and the reference read from the incoming state.
Compare the different [FORTRAN computed GO TO](trainer-cursors.md#moving-the-computed-go-to).
