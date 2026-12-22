# Why the twelfth power of three can print 531440

Run the following program with DISPLAY. Then use D-RUN and DISPLAY.
The exact answer is 531441. The two displayed values are 531440
and 531440.999999. Changing just the expression to
`3.**6*3.**6` gives the exact answer at either precision.

```
BEGIN
REAL A;
A:=3.**12;
ВЫВОД(A)
END
```

Start at [the exponent type test](trainer/32_expressions.asm#L2328).
The dot in `3.` makes the base real. The exponent is still an integer.
This distinction decides which entries can be reached.

## Which algorithm runs?

[The ALGOL report, §3.3.4.3](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=17)
describes positive integer powers by repeated multiplication. It gives
the exponential of a logarithm product for a positive base and a real
exponent. The trainer also takes that second route for some **integer**
exponents. The following boundary comes from its code and replays.

| Exponent | First decision that selects the algorithm | What to watch |
|---|---|---|
| 8.5 | [Real at $3A98](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3A98&recording=powerstep-frac-a&step=112288#machine-code) | Selector fourteen at $3A4D bypasses $0800 |
| 12 | [Nonzero scale at $0807](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0807&recording=powerstep-positive-a&step=112722#machine-code) | B3 holds $01. Enter $0842, which also supplies fourteen |
| 9 | $0810 | $90 + $70 sets W2 and enters $0842 |
| 8 | [No carry at $0810](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0810&recording=powerstep-eight-a&step=110655#machine-code) | $80 + $70 fits. BE starts at eight |
| −8 | $0810, then $082B | Compute 6561, then take its reciprocal at $082F |

For [the counted path](trainer/06_arithmetic.asm#L693), the first
group already contains the base. Copy it into the second group.
Decrement BE before each test. Eight gives seven calls to $0302.
In **powerstep-multiply-a** there are five per sixth power. The
outer multiplication has a separate caller. Neither sixth power
visits the quotient split. Compare the [alternate entry at $0808](trainer-products.md),
where the preceding instruction has a different meaning.

For a **negative base**, follow [the two earlier divisions](trainer-quotient.md#the-second-division-in-a-power).
Both **split-even-a** and **powerstep-double-d** first divide twelve by
one and two. The positive-base controls skip those tests and still print
the same answers.

## Where the digit changes

Follow [the multiply entry](trainer/01_runtime.asm#L398).
B1 points at the first pair to discard. The first group stores its
most significant pair at $07. With B1 = 3, pairs at $07…04 survive.
Their eight digits include two extra working digits beyond the final six.

| Stage | RUN | D-RUN | П7 |
|---|---:|---:|---:|
| Logarithm before rounding | 1.098612245943419 | 1.098612288667959 | 1.098612288143419 |
| B1 before multiplying | 3 | 0 | 2 |
| Rounded factor | [1.0986122](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0306&recording=powerstep-positive-a&step=130545#machine-code) | [1.0986122886680](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0306&recording=powerstep-positive-d&step=135020#machine-code) | [1.098612288](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=1606&recording=powerstep-twelve&step=60262#machine-code) |
| Times twelve | 13.1833464 | 13.183347464016 | 13.183347456 |
| Before the last rounding | [531440.39](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0700&recording=powerstep-positive-a&step=144135#machine-code) | [531440.99999921](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0700&recording=powerstep-positive-d&step=151125#machine-code) | [531440.9956](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=17A4&recording=powerstep-twelve&step=76053#machine-code) |
| Stored magnitude | 531440 | 531440.999999 | 531441.00 |

The middle line can be checked without the scientific routines.
At [step 130509](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0304&recording=powerstep-positive-a&step=130509#machine-code)
read the pairs `10 98 61 22 45 94 34 19`. The next pair after
`22` begins with four. Adding eleven to four does not carry in W1,
so the fill clears `45 94 34 19`. Multiplying the remaining value
by twelve gives exactly the numerator of [the division at $0686](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0686&recording=powerstep-positive-a&step=131256#machine-code).

Divide by the stored 2.302585092994050. The quotient is five.
The remainder 1.670420935029750 goes into the exponential calculation.
The input to that calculation is already low enough to matter.
As an independent check, the mathematical exp(13.1833464) is about
531440.435, below the six-digit rounding boundary 531440.5.
**powerstep-arg-d** evaluates that same decimal argument at the
longer precision and prints 531440.434538.

## The carry on П7

In **powerstep-twelve** the translator reads both $2E07 and $2E14.
П7 also reads them in **powerstep-eight**. The square rewrite does
not apply. Both expressions reach $105C with ln(10) as divisor.
The second sixth power of **powerstep-twice** saves its quotient
at $04A6 instead of $04A0. The first result occupies the intervening
field.

At [the final test](p7/16_arithmetic.asm#L471), B1 = 3. Read the pairs
`53 14 40 99 56`. Five plus eleven carries. Advance to `99`.
Adding $67 to $99 [carries out of the byte](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=17B4&recording=powerstep-twelve&step=76065#machine-code).
The next pair is $40. Neither digit needs a decimal correction.
Increment it to $41 and clear the less significant pairs. The
five-byte field at $0441 is now `05 00 41 14 53`. Compare
[the trainer carry](trainer/06_arithmetic.asm#L346) and the opposite
[order of digits in storage](numerics.md#two-short-formats).

## Why an explicit LN changes the answer

**powerstep-direct-a** evaluates `EXP(12*LN(3))`. Each operation
finishes at the user precision. LN returns 1.09861. Twelve times
that is 13.18332. The next operation receives 13.1833. Its final
rounding turns 531415.74 into **531416**. Typing the longer decimal
argument in **powerstep-arg-a** also supplies only 13.1833 at the
division. Compare **powerstep-base-a** to see how much precision
the separate LN retains.

[The guide checks](../tools/power_paths.py) reconstruct the factors,
product, quotient, remainder and destination bytes from the recordings.
[The instruction checks](../tools/power-algorithms.mjs) predict the
carry, the next pair and the scale adjustment before the writes.
The comparison covers these programs. It gives no general error
bound for either logarithm routine.

## A negative base on П7

Compare `(3ЗН)^12` with `3^12`. With the negative base, $3AB9
saves the sign $80 in $0037. The exponent leaves a zero remainder
when divided by one and again by two. Follow
[selector eight](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=3E6A&recording=powerstep-minus&step=51606#machine-code).
The [byte at $3E74](p7/39_scientific.asm#L1175) supplies $FA, so
the dispatch enters $3EFA with ACC zero. The CALL reaches
[$3AD7](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=3AD7&recording=powerstep-minus&step=51608#machine-code)
and replaces $80 by zero. The following CALL sets the low digit of
A5 to nine. [Selector nine](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=3E6A&recording=powerstep-minus&step=51952#machine-code)
then takes the adjacent slot. $3ADB reads the new zero, $3ADD writes
one and $3ADE begins clearing the sign in B2. The result is positive
and the rounding carry is the same. Compare [the trainer parity test](trainer-quotient.md#the-second-division-in-a-power).
