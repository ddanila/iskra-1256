# Which half of the division comes back?

Run `EXP(123.45)` on either machine. The first division leaves **53**
in one field and **1.41299007131535** in another. The function needs both.
It can use 53 as a decimal scale and evaluate the much smaller argument
left over from subtracting 53 copies of the stored approximation to ln(10).

Now give П7 the same number and ask for `INT`. It uses the same
division with a different divisor and returns the other field.
Compare [the branch for EXP](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=109F&recording=split-exp&step=40581#machine-code)
with [the branch for INT](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=109F&recording=split-manual&step=66562#machine-code).
The instruction just before each branch subtracts A3.low from zero.

| Task | Entry | Divisor | A3 | Where the result goes |
|---|---|---|---|---|
| П10, EXP | [$0686](trainer/06_arithmetic.asm#L159) | 2.302585092994050 | $00 | Quotient to page zero, normalize the remainder |
| П7, EXP | [$105C](p7/10_decimal.asm#L106) | 2.302585092994050 | $10 | Quotient to page four, normalize the remainder |
| П7, INT | [$1055](p7/10_decimal.asm#L92) | 1 | $16 at $105C | Copy quotient over remainder and return |

## Where the five and three come from

The two groups run backwards on page zero. Read the numerator from
$07 down to $00 and the denominator from $0F down to $08. Each byte
holds two decimal digits, high digit first. B2 and B3 supply the headers.
The sign of the value is bit seven. Bit six is the sign of the scale.
At $00DD in П10 and $1C08 in П7, entering with ACC zero saves the
numerator sign in B4 and sign-extends each scale. In an operation that
brings the other sign in ACC the effect on B4 is exclusive OR.

For EXP the initial scale difference is two. Doubling it tests its sign
in W2. A negative difference gives the zero header $40. Otherwise
each digit counts how often a whole divisor can be subtracted. These
are mantissas in the [recorded calculation](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0686&recording=split-high-a&step=123315#machine-code).

| Operation | Dividend | Divisor | Digit | Remainder before shifting |
|---|---:|---:|---:|---:|
| Test the first place | 1.2345 | 2.302585092994050 | 0 | 1.2345 |
| Shift the divisor right once | 1.2345 | 0.230258509299405 | 5 | 0.083207453502975 |
| Shift the remainder left | 0.832074535029750 | 0.230258509299405 | 3 | 0.141299007131535 |

The first digit failed the subtraction of one at $06A3. The next
digit replaces that zero in the high half of $17. The units digit
occupies its low half. The final left shift gives 1.412990071315350.
Now A2 has retreated to $16. The low-digit exit computes
`2 × ($17 − $16) − 1`, giving scale one. Adding the saved sign produces
the header $01. For negative input the corresponding header is $81.

The [independent calculation](../tools/quotient-algorithms.mjs) uses
integers in units of the last decimal place. It predicts the two groups,
quotient, header and counter from the entry state. EXP, SIN and INT
supply a divisor of scale zero. The [angle conversion](#why-the-divisor-scale-survives)
supplies 60. The check rejects other scaled divisors.

```text
places ← signed scale of numerator − signed scale of denominator
clear the quotient at $10…17
if places ≥ 0
    take a digit, suppressing a leading zero
    if places > 0 shift the divisor one digit to the right
    while places > 0
        take the next digit
        shift the remainder one digit to the left
        decrement places
        if the low half of $10 was filled
            clear the remainder
            leave the loop
if no digits survived use header $40
else use the saved sign plus digit count − 1 plus places
```

In **split-beyond-a**, SIN of 10¹⁷ halves the argument first. Dividing
5 × 10¹⁶ by the stored π fills the pairs with 1591549430918954.
Subtracting one from $10 in A2 borrows out of the low digit. $06BC
clears the first group even though B2 still holds one. The quotient
header is $10. The trainer prints zero. Compare **split-end**,
**split-large** and **split-square** in П7. They reach $1092 with
zero, one and two places left.

## Why the divisor scale survives

Enter `1РГ=>А00` on П7. The displayed `57.174481` packs degrees,
minutes and seconds. One radian becomes 206264.8062 seconds in this
calculation. Two visits to $15BE supply a leading pair of $60 at
$0F, zero pairs below it and B3 = 1. That represents 60.

| Dividend | Integer quotient | Remainder | Recombine as quotient + remainder / 100 |
|---|---:|---:|---:|
| [206264.8062](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=105C&recording=math-radians&step=31217#machine-code) | 3437 | 44.8062 | 3437.448062 |
| [3437.448062](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=105C&recording=math-radians&step=33327#machine-code) | 57 | 17.448062 | 57.17448062 |

The first quotient counts minutes. Moving the seconds two decimal
places to the right of that number keeps them as a pair of digits
plus a fraction. The second split leaves 17 minutes and 44.8062 seconds.
The combined field rounds to eight significant digits.

At $1066 subtracting one from the scale changes the first dividend's
five to four. $112F saves the one in A0. The subtraction counter uses
B3 temporarily. $1070 after the first digit and $1101 after later
digits put A0 back into B3. At $109D the first remainder begins with
$44 and B2 is zero. After saving the quotient in the field at $04A0,
[$10D0](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=10D0&recording=math-radians&step=32046#machine-code)
adds the one back. The remainder is therefore 44.8062. With the EXP
divisor this scale adjustment is invisible. Compare the
[corresponding selector columns](trainer-scientific.md) in П10.

## Find the saved pair

The quotient header is written first. The remaining bytes come from
$11 + B1 through $17, so the leading pair is the last one written.
These links stop on the store of $53, before any later use of the field.

| Recording | B1 | Header | Last store |
|---|---:|---|---|
| RUN | 3 | $0098 | [$009C at $075C](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=075C&recording=split-high-a&step=123825#machine-code) |
| D-RUN | 0 | $0098 | [$009F at $075C](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=075C&recording=split-high-d&step=125047#machine-code) |
| П7 | 2 | $04A0 | [$04A5 at $124B](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=124B&recording=split-exp&step=40670#machine-code) |

In П7 the destination page BB takes over A2. The header has already
been saved separately. A carry from incrementing the destination after
the header would enter $10CB. Here the offset starts at $A0.

On the trainer B1 also determines the last destination of the
[backwards copy](trainer/01_runtime.asm#L1009). $025B clears ACC and
$025C calls $00CE to set A0 to $0F. The copy stops on the first
equality modulo eight with B1. That leaves A0 at `8 + (B1 & 7)`
for **every** byte in B1. For RUN this is $0B and for D-RUN $08.
Doubling either produces a carry out of bit three. $05A0 therefore
branches to $05AA. There is a separate dispatch into $05A2.

## The second division in a power

In **split-power-a** the trainer splits 11 by one, then by two, then
splits a different number by ln(10). The middle call is easy to miss.
At $02E4 selector ten reads $C5 from $02F0. The instruction at $04C6
adds two to the operation digit four in A5 without changing the mode
already set in A3. This gives operation six. Follow the [second return
choice](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=06C9&recording=split-power-a&step=126244#machine-code).
Eleven divided by two leaves one. With twelve in **split-even-a** the
remainder is zero. This supplies a parity test for the negative base.
The displayed answers are −177147 and 531440. The latter is one
below the exact integer power. [Rounding the logarithm](trainer-power.md)
before multiplication explains the difference.

## Why INT can use the other exit

The [programming appendix, §4.3.2(г), printed p. 30](https://retro-computer.ru/Lists/DocumentList/Attachments/681/Процессор%20интерпретирующий%20«Искра-1256».%20ТО%20и%20ИЭ.%20Приложение.%20Инструкция%20по%20программированию.pdf#page=16)
uses `А17INT⇒А18` to take the integer part of a variable. In
[the retained input](p7-quotient-replays.json) the first line supplies
123.45. **split-minus** changes its sign with ЗН. П7 prints 123 and
−123. For −0.9 it prints zero.

The [INT caller](p7/14_interpreter.asm#L462) enters at $1055, fills
the second group with one and adds two to A3. A3 changes from $14 to
$16. At $109F the subtraction of six borrowed. $10A1 sets the destination
offset to zero. The quotient header is saved in $5A while A2 serves
as a page. All eight pairs overwrite the first group. $10AB puts the
header in B2 and the routine returns directly.

In П10 the [second dispatch](trainer/01_runtime.asm#L702) selects
$0686 without the INT setup. At [the mode test](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=06C9&recording=split-high-a&step=123781#machine-code)
the low digit of A3 is zero. The [snapshot experiment](#test-the-other-exit)
confirms that $06CB…$06D1 copy the quotient back on the same page
when that digit is nonzero. Under the
[reviewed entry conditions](#can-operation-six-keep-a-nonzero-mode) this exit
cannot be taken. A keyboard recording that enters below $0686 does take it.

Assigning a real to an integer variable on the trainer takes a
[different path](alternate-paths.md#integer-assignment). Compare
**split-decimal-a** and **split-decimal-f**. With −123.45 ALGOL
takes $0950 and prints −123.450 after copying back to a real.
FORTRAN clears the fraction and prints −0.123000E+03. For −0.5
in **split-small-a** and **split-small-f**, $08BF has already
excluded mode zero. Nothing changes A3 before $08D1. Subtracting
one from either remaining mode sets W2 and $08D2 clears the group
via $08C7. At scale −2 the preceding test takes that exit directly.

[The recording checks](../tools/quotient_paths.py) follow the last writers of
the operation and mode, the branch flags and the actual destinations of both
copies.

## Can operation six keep a nonzero mode?

Use A5.low for the operation and A3.low for the mode. They can change
independently. Seeing six at a selector is insufficient to identify
the result. Start with [the first lookup](trainer/00_decimal.asm#L224).

* For an operation below seven the addition of nine has no low-digit
  carry. $009B goes to $00F2. In this case [the store at $020A](trainer/01_runtime.asm#L91)
  gives mode zero. Operation six can reach $0686 from $0232.
* Thirteen plus nine also has low digit six. It carries. The
  [other dispatch](trainer/00_decimal.asm#L228) reads $00A8 and enters
  $0280. By the time the mode becomes two the operation has changed
  to seven or ten.
* During the parity test the [increment at $04C6](trainer/01_runtime.asm#L906)
  changes four to six. It leaves mode zero alone.

[The caller analysis](../tools/decision-proofs.mjs) works backwards from
$06C9 to find every instruction in the reviewed graph that can lead
there. A CALL has its continuation as successor for this calculation.
The called code is checked separately for writes to the low digits.
A RET ends that local path. For each instruction in the resulting graph,
propagate the possible pairs of digits forward until no new pair appears.
At $00A0 and $0232 use the operation as an index, at $07D8 the mode.
Keep both sides of other branches unless the tracked digits decide them.

At $005F and $0847 allow both digits to start at any value. The calls
at $082F and $0836 can also enter **inside** the graph. Their entry
condition matters, including on a later product after a diagnostic.
For modes 0, 4, 12 and 14 the check allows any operation. For mode two
it requires operation one. It verifies that condition at each such CALL
in the step recordings, including bounded paths. See
[the product counter](trainer-products.md) for a call that can repeat
after reporting an error.

Under these conditions the only pair at both $0686 and $06C9 is
mode zero, operation six. ST at $06C7 clears ACC. Subtracting zero
at $06C8 sets W2. The [branch](trainer/06_arithmetic.asm#L241)
must take $06DB. The argument assumes the reviewed transfer targets,
ordinary returns and no additional write through a pointer that changes
a tracked digit. It does not exclude a new entry through damaged data.
An arrival at either product call in mode two with a different
operation would require rechecking the argument. Keep the alternate
instructions visible and distinguish their proposed meaning from the
[observed INT behavior on П7](#why-int-can-use-the-other-exit).

A [stock keyboard recording](../docs/trainer-rom.md#a-keyboard-route-into-the-division-exit)
does reach $06CB. It dispatches through $0F8F and calls $06D9, entering
below $0686 with a nonzero mode. That fallthrough is outside the reviewed
entry conditions.

## Test the other exit

In **split-high-a**, stop just before `$06C8`. Change A3 to 1.
The subtraction leaves `$FF` in ACC with W1 and W2 clear. At `$06C9`
the branch falls through to `$06CB`. The branch clears ACC, so
`ST A1` selects destination zero. The copy at `$075B` moves the eight
pairs at `$10–$17` to `$00–$07`. At `$0678` B2 receives the saved
header `$01`. The first group now represents **53**.

This happens for every nonzero low digit of A3 regardless of the upper
digit. When the low digit is zero, the branch selects `$06DB` and the
first group still holds the remainder. Changing A3 directly tests the
contract of the copy routine. It gives no evidence that a trainer program
can select this path through `$0686`.

### Run the experiment

Run `make trainer-permute-verify`. It crosses both numerator signs and
magnitudes 1 through 9999 with positive divisors 1 through 9, and permutes
digits 1 through 8 against divisor 7. It also probes scale, leading-zero and
precision boundaries, replays the original contacts on the C edge model and
compares SUB.L and BW2 for every selector with C, pinned Rattle and RTL.
Division by zero and malformed packed digits are outside this experiment.
`make trainer-permute` runs only the native part. A short regression with
deliberate faults in carry, branch selection and copied data is part of
`make test`.

To inspect one case, run the following and read
`build/trainer-permute/trace.txt`. Compare with `selector-16` to change only
the high digit relative to zero.

```sh
python3 -m tools.trainer_permute --case selector-1
```

### Read the evidence

Each native batch boots the original 4 KiB trainer once and records
the first split during an uninterrupted keyboard replay. Restoring the
snapshot at `$0686` must reproduce the complete state at `$06C8` and
`$06DB`. Restoring at `$06C8` must also reproduce `$06DB`. The
[generator](../tools/trainer-permute.mjs) calculates the expected results
independently with BigInt, and a second check uses integer division directly.

`build/trainer-permute/report.md` separates the unmodified split, changed
operands at `$0686` and synthetic selectors at `$06C8`. Branch mask 1 means
fall-through, 2 means taken and 3 means both. The ROM audit receives no new
coverage from this campaign.
