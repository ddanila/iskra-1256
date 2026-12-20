# How SH and TH choose a selector stream

Try this in ALGOL on a fresh trainer. End the program with two dollar
signs and use DISPLAY. Then replace SH with TH. Both print
`A=0.100000E-02`. To distinguish them, inspect A4 and the later read
through $041B.

```text
BEGIN
REAL A;
A:=SH(0.001);
ВЫВОД(A)
END
```

[Compare the stores to A4](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0083&recording=hyper-sh-001&step=119761&compare=hyper-th-001&comparePc=0083&compareStep=119899#machine-code).
The two stopped instructions have different inputs, $19 and $1A.
Both clear ACC, so the following ORI puts the same offset $CA in B5.

## From the expression to the first half

П9 $3A3D copies the function number into A6. The subtraction at $3A42
tests whether eleven is at least A6. A successful test clears ACC at
the branch, so $3A4B can reload the function number. $3A4C switches
banks. Both ALGOL and FORTRAN use the call to П10 $0847 at $3A4D.

The selector in A0 is compared with fourteen. A larger byte uses its
high digit to select a [direct operation](trainer-order.md). Otherwise
$085E calls [start_scientific_function](trainer/00_decimal.asm). The
first store captures the low nibble in A5. The second clears A3.low.
Follow the same column at $0018 and $0028 to get B5 and A4.

| Column | Function | B5 | A4 |
|---|---|---|---|
| 0, 1, 2 | ARCSIN, ARCCOS, ARCTAN | 58, 5E, 68 | 07, 17, 07 |
| 3, 4, 5 | SH, CH, TH | A5, A5, A5 | 10, 11, 13 |
| 6, 7 | SQRT, EXP | 00, A5 | 13, 12 |
| 8, 9, A, B | SIN, COS, TAN, LN | 26, 23, 27, 90 | 0C, 1C, 08, 00 |
| C, D | ГР and РГ on П7 | 12, 1C | 00, 10 |
| E | [General power](trainer-power.md) | 7E | 00 |

The columns match the separate pages $3A00 and $3B00 on П7. There
`1ГР=>А00` and `1РГ=>А00` use C and D. Follow [the two divisions by
sixty](trainer-quotient.md#why-the-divisor-scale-survives) to see why
РГ displays 57.174481. The trainer's eleven test
excludes both from the ordinary function call. Real powers supply
fourteen directly via $3AAA and $3AAC. $0844 also supplies fourteen
when the integer shortcut fails. The paired bytes at $0024…25 and
$0034…35 therefore have a structural identification, with **no
trainer read** in these examples. No normal caller has been established
for column F. Do not infer a key from the trailing $00 and $13.

## Why 0.1 changes the path

[Compare the second carry](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0074&recording=hyper-sh-edge&step=122861&compare=hyper-sh-1&comparePc=0074&compareStep=118244#machine-code).
SH(0.0999999) and SH(0.1) both display 0.100167. The exponent in B2
nevertheless changes from $7E to $7F. Strip the sign bit before adding.
The first sum wraps to $3E or $3F. Adding $C1 gives $FF or $100. Only
the latter sets W2 at $0072. The carry from $0070 has been replaced.

```text
e = signed_seven_bits(B2 & $7F)
if e < −1
    if function == 3 or function == 5
        A4 = $19 + (function == 5)
        B5 = $CA
A6 = A7 = 0
RAM[$35] = (B2 & $80) + function
RAM[$37] = 0
B7 = $98
```

For nonnegative exponents through 63 the first sum lies in $C0…FF
and the second always carries. For codes $40…7E it lies in $00…3E
and the second never carries. **hyper-sh-zero** also takes this path.
The exponent test treats the zero header $40 like −64.

SH matches the XOR at $0077, so $0079 jumps directly to $0081.
TH fails that test and matches the XOR at $007C. The inverted test at
$007E falls through, and $0080 contributes one. **hyper-ch-001**
misses both tests and keeps the original B5 and A4. To change the
threshold, inspect $0070…74 and the corresponding П7 $3B26…2A.
Changing the comparison alone would also affect the zero case.

## The selected program

The [reader at $01F3](trainer/01_runtime.asm) addresses
$0100 + byte(B5 + 3). The selector offset $CA therefore reads $01CD,
which itself contains $CA. $0931 toggles the high digit of A4 from
one to zero. This selects the **low** digit A and advances B5 to $CB.
A4.low is still nine or ten. Compare [a nonbinary phase](trainer-products.md)
before assuming that every high digit alternates between zero and one.

At $0096 the selected digit replaces the function number in A5.low.
The addition of nine at $0099 makes $13. ST.L stores three in A2.low
and preserves the low carry. $009B therefore continues at $009D and
$00A0 indexes $00A5, the fourth entry. Without that carry, digits zero
through six continue via $00F2 with the operation digit unchanged.

[Compare the continuation reads](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=041B&recording=hyper-sh-001&step=128002&compare=hyper-th-001&comparePc=041B&compareStep=128140#machine-code).
By $0279 the phase is one again. Adding the whole byte A4 to zero
selects $0419 for SH and $041A for TH. B5 becomes $D1 or $D2 and
$027D clears the phase. The streams share the initial operations and
then differ. To follow the other side of the magnitude range, compare
[the large arguments](trainer-scales.md#why-does-one-more-power-change-the-result).

## Two ways back to the assignment

On the trainer, $07EB sets B0 to $C0, clears A3.low and selects
page zero. $07F0 returns to $0860. The next RET restores the upper
bank at $3A4F. In both examples B2 is $7D and the leading pairs are
10 00 00 before either return. [The assignment](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E83&recording=hyper-th-001&step=130738#machine-code)
stores 10 00 00 7D. The six significant digits already agree.
[FORTRAN with −0.01](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E83&recording=hyper-th-minus-f&step=134603#machine-code)
uses the same TH path as ALGOL. It saves 99 99 67 FD. The incoming
header was $FE, so the scale has decreased by one and the sign survives.

On П7 enter `0.001HIP SIN=>А00` or `0.001HIP TAN=>А00` with ПУСК.
[Compare the selector replacements](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=3B39&recording=hyper-sh-001&step=37486&compare=hyper-th-001&comparePc=3B39&compareStep=37640#machine-code).
The call at $1BF1 reaches $3A6B. For HIP SIN, A5.low minus A3.low
is eight minus five. For HIP TAN it is ten minus five. Both begin
at the low half of $39CA. The matching continuation slots are
$3E19 and $3E1A.

П7 calls $151F with $C0 via $3AB4. The destination is BF.
$152A dispatches to $1B56 after fetching the next statement byte.
Neither example returns to $1BF3. At [the first assignment store](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=1791&recording=hyper-th-001&step=50139#machine-code)
read the header first, then the pairs in reverse order.

| П7 command | Bytes at $049B in the 8 KiB runs | Stored value | Immediate display |
|---|---|---|---|
| HIP SIN | 7D 02 00 00 10 | 0.0010000002 | 0.0010000 |
| HIP TAN | 7C 67 99 99 99 | 0.00099999967 | 0.0009999 |

For HIP COS at 146 the continuation is $93 from $3E11.
[The error path](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=13DC&recording=hyper-ch-positive&step=36301#machine-code)
crosses $13DC with seven in ACC. Adding the remaining 21 gives
error 28 at $0715 and skips the assignment.

## Check the comparison

Run `make firmware-reader RESTORED=1`. The [guided checks](../tools/trainer_scientific.py)
follow both column reads, the first half, the exits and the assigned
bytes. [The selector checks](../tools/scientific-algorithms.mjs)
compare the ordered relative addresses, halves and digits for each
paired input, including repetitions, using $3900 and $0103 as bases.
Equal programs can give different results at the two precisions.
The native and circuit sessions retain the [trainer inputs](trainer-replays.json)
and [П7 commands](p7-scientific-replays.json). See [the audit](../docs/firmware-audit.md)
for replay and provenance.
