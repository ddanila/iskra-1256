# Decimal scales in the trainer and П7

Open [the trainer at $00AF](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=00AF#machine-code).
Compare the same role in П7 at $1321. Both routines take a count in A2
and return two decimal digits in that byte for 0…99. The opposite conversions at
П10 $07AA and П7 $1709 match byte for byte.

## Why subtract six?

A decimal pair with tens t and units u stores 16t + u. Its value is
10t + u. At [unpack_scale_digits](trainer/06_arithmetic.asm) ACC starts at
zero. Six high-digit subtractions followed by one addition of the whole
byte give 10t + u. For $62, subtract 36 from 98, giving decimal 62 or
binary $3E. A1 receives the result and ACC returns to zero.

For the other direction, compare **tiny-log** with **minimum-log** in
**Follow execution**. At the call from $04D6 each passes the magnitude
of the decimal scale in A2. The same routine formats the exponent after
the sign in an E field at $1476.

Take x = A2 & $7F and write x = 8q + r. The mask $F8 drops r. Adding A2
again gives 16q + r. To turn q into tens, first subtract 2q, since
the target bias for q tens is 6q and the initial bias was 8q. Each decimal
borrow out of the low digit then costs six more. The low-digit carry in
the addition at $00C9 determines when the correction is complete.

| Instruction | x = 63 | x = 64 |
|---|---|---|
| $00B3 saves 16q + r | $77 | $80 |
| $00B9 tests the carry from q + q | 14 fits | 16 carries |
| $00BD tests q + 4 | skipped | 12 fits |
| First $00CA store | $77 − 14 = $69 | $80 − 16 − 6 = $6A |
| Next $00CA store | $69 − 6 = $63 | $6A − 6 = $64 |

The first result $69 happens to look like two decimal digits. Stopping
just because both digits are valid would be wrong. The first addition
uses low digits 7 and 2, which do not carry. On the second addition 9
plus $A carries, so $00CB exits. For 64 the corresponding sums are
0 + $A and $A + $A. A2 retains the packed result. With q zero the
routine returns early at $00B5.

The extra correction at [$00BF](trainer/00_decimal.asm#L199) needs
q ≥ 12. In **wide-160**, a [wide F field](trainer-format.md#why-f-can-print-an-exponent)
sends 96 through $1476. $00B3 saves $C0. Both corrections apply,
so the first addition uses −24 − 6 − 6 = −36. $00CA saves $9C and
then $96. **wide-161** sends 95. Its quotient is eleven and $00BD
skips the first correction. Compare [П7 $1331](p7/10_decimal.asm#L899).

Bit seven adds $80 twice and disappears in the byte store. For every
input, A2.high on return is the quotient of x by ten and A2.low the
remainder. At x = 100…127 the high digit is ten, eleven or twelve.
`make firmware-digits` runs the [directed test](../cosim/digit_conversions.c)
through real CALL instructions. It checks all 256 bytes independently in
both directions with all four entering flag combinations, compares the
entire RAM and verifies the return address. The experiment seeds registers
and contributes **no keyboard coverage**. The keyboard replays in both
images reach the extra correction separately.

## Why does one more power change the result?

Compare **power-within** and **power-large** at **Scale check**. The
scale at [select_power_scale](trainer/01_runtime.asm) is a decimal order
derived from the calculation. The exponent in the source is 209 or 210.

| Input | Leading pair | Add $9D | Action |
|---|---|---|---|
| `2.0 ** 209` | $62 | $FF | Unpack to $3E, display 822750E+57 |
| `2.0 ** 210` | $63 | $00 with carry | Select 0116 through $0046 |
| `0.5 ** 210` | $64 | $01 with carry | Use the negative limit path, display zero |
| `0.5 ** 31` | $10 | $AD | Unpack ten and negate it to $F6 |

$0485 checks W2. A carry transfers to $04EA, which reads slot $04EC.
At $076F zero minus B4 selects the sign path. With a clear sign the
table index is A4. With the sign bit set the code adds A4.low to A4.
The TABLE at $041B reads a selector from page $04. The negative path
places it in B5 before the dispatch at $07F6.

The same lookup distinguishes the hyperbolic functions. **positive-sh**
and **negative-sh** both read $0410. **positive-ch** reads $0411 and
**negative-ch** reads $0412. All four get $93. The later diagnostic
lookup uses $003B for SH and $003C for CH. Both contain $54, displayed
as 0124. For TH the positive run reads $C0 from $0413 and displays one.
The negative run reads $BF from $0416 and displays minus one.

## Underflow and the shared zero representation

At $0669 the code masks the exponent with $C0. Zero exits at $066C.
Doubling $80 or $C0 carries out of the byte. That leaves only $40 to
fall through at $0670. The dispatch reads $0674, selecting $09D7.
This clears the eight pairs at offsets seven down to zero, then sets
B2 to $40. [П7 $16CC](p7/16_arithmetic.asm) tests the same carry and
calls the group clear directly.

Compare **tiny-product** with **tiny-exp** at **Underflow mode**.
The trainer makes an additional decision at $09AB. A3.low equal to four
reports 0127. In the exponential calculation A3.low is zero. The zero
intermediate can be used by the remaining calculation. Slot $09AF
resumes at $07D6 and EXP(1.0E−63) displays 1.00000.

The [reader checks](../tools/trainer-algorithms.mjs) predict intermediate
stores, carries and transfers from the incoming state in the published
recordings. The [arguments guide](trainer-arguments.md) follows the
corresponding checks on the П9 side.
