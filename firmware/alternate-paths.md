# Two ways to enter the same byte

Start with [the trainer at $0808](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=0808#machine-code).
Choose **Replay entier-tail** and compare the **Alternate entry**, **Product count**
and **Return** milestones. From the reader, follow **Operand of** to see
what happens when the CPU starts one byte earlier.

## What ENTIER does with a negative fraction

The [Revised Report on ALGOL 60, §3.2.5](https://www.moorecad.com/standardpascal/Algol60-RevisedReport.pdf#page=11)
defines the recommended transfer function as the greatest integer at most
equal to its argument. Use that definition as a comparison. The following
results describe the shared П10 + П9 image in both models.

| Replay | Assignment | Expected | Printed | Decision at $0942 or $0946 |
|---|---|---:|---|---|
| entier-whole | A := ENTIER(−1.0) | −1 | A=−1.00000 | Scan reaches the group boundary and returns at $0948 |
| entier-half | A := ENTIER(−1.5) | −2 | A=−2.00000 | Low digit five goes directly to $094B |
| entier-tail | A := ENTIER(−1.01) | −2 | A=13.0000 | The scan finds $10 and calls $0808 |

The three programs declare A as REAL and print it after assignment.
All three end in STOP. The [input generator](../tools/reading_cases.py)
supplies ordinary keyboard contacts to a cold machine with 4 KiB RAM.

Follow [check_fractional_tail](trainer/06_arithmetic.asm) and
[retreat_scan_pointer](trainer/1d_selectors.asm). In the third case A0
starts at 7. The pointer retreats to 6. The pair there is $10, so XOR
with zero at $1FBA clears W1. The branch and return preserve W1 through
$0946. In the first case, retreating from 0 to $FF makes the low digit
carry on adding one at $1FC2. That sets W1 and ends the scan before
another read. Both paths return with ACC zero.

| Start | Bytes fetched | Effect |
|---|---|---|
| $0807 | 2E 42 | W2 set selects $0842, otherwise continue at $0809 |
| $0949 | 08 08 | Bank zero selects $0808 and saves $094B |
| $0808 | 42 | Subtract B2 from ACC, then continue at $0809 |

The П10 [archived reads r3 and r4](https://github.com/radioegor146/iskra-1256/tree/64263032c38410bc8ebd4e150c11459c2753809b/p-rom-dumper-firmware/software/dumps)
agree on these bytes. The instruction rules are in [3.030.002 ТО](../docs/logic-unit.md),
appendix 1. The shared byte needs both [assembly statements](../docs/assembly.md#projects).
Changing the branch destination can also change the alternate opcode.

In the recorded alternate call, ACC starts at zero and B2 is $80. The
subtraction gives $80 modulo 256. Adding four gives $84 and $080A stores
only its low digit in A3. The selected long group starts with zero. Its
high digit becomes the product count BE. The loop tests **after** decrement.

```text
count_products at $0822
    BE ← (BE − 1) modulo 256
    if BE = 0 go to $0828
    call multiply_decimal_operands at $0836
    select long group and retreat digit source
    restore B3 from A4
    repeat
```

Zero therefore gives 255 multiplications and 256 tests. The call from
$0949 takes 152,040 instructions from $0808 through the return at $0835.
The replay checks the count and the return to $094B. To predict the
answer, start with the two packed pairs $10 $10 at $07 and $06. The
second operand at $0F and $0E stays at $10 $10. A3.low selects four
significant digits. Represent the magnitude as m × 10^e / 1000.

```text
m ← 1010, e ← 0, sign ← negative
repeat 255 times
    p ← m × 101
    scale ← 100
    if p ≥ 999950
        scale ← 1000
        e ← e + 1
    m ← floor((p + scale / 2) / scale)
    reverse sign
```

Multiplication by 1.01 divides the product by 100. At 999950 that
quotient would round to 10000, so the extra factor of ten goes into
the exponent. The [independent calculation](../tools/reader-paths.mjs)
checks both groups, B2 and BE at all 256 visits to $0822. The magnitude
goes from 9.955 after 230 products to 10.05 after 231. The final product
is **+12.76**, packed as $12 $76 with exponent one.

At **Round product** ($0833), B1 is back at six. The call to $0700
adds $0B to the high digit seven of $76. The carry out of the low
digit advances A0 to seven. Adding $67 to $12 gives $79 without a
carry. The path through $0716 increments $12 to $13 and clears the
lower pairs. At $0835 the pointer has retreated to $FF. Consequently
$094C writes to $00FF. The call at $094D leaves $10 there and clears
$00FE down to $00F8. The result at $07 through $00 survives as **13**.
The historical reason for this behavior remains open.

Now vary the exponent. [The other product returns](trainer-products.md)
explain how $07D8 can enter the second instruction of an addition
or skip the load of the first pair. If a previous operation left
one at the leading digit, follow [the new reference at $00FF](trainer-operands.md)
through the next assignment and both name scans.

## Integer assignment

Open [the shared byte at $0950](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=0950#machine-code)
and select **integer-real**. Use this ALGOL program for the first three
rows, substituting the indicated expression for 3/2. The fourth assigns
the function result directly to REAL A.
Compare [the integer quotient in П7](trainer-quotient.md#why-int-can-use-the-other-exit)
to see which path can remove the fraction without this conversion.

```text
BEGIN
INTEGER I;REAL A;I:=3/2;A:=I;ВЫВОД(A)
END
```

| Replay | Expression | Decision | Display |
|---|---|---|---|
| integer-real | 3/2 | $0902 enters $0950 | A=1.50000 |
| integer-half | 1/2 | $08D2 selects $08C7 | A=0.0 |
| integer-limit | 1.0E6 | $08E7 falls through to $08E9 | !0104 ERROR |
| floor-limit | ENTIER(1.0E6) | $08E7 selects $08EF | !0130 ERROR |

In П9 [apply_pending_conversion](trainer/3d_translator.asm), a clear
control bit four and a pending expression marker let the assignment
consume that marker. With language_mode zero, BANK and CALL at
$3FA2–03 enter П10 [convert_algol_integer](trainer/06_arithmetic.asm).
ACC starts at zero. Two increments give mode two in A3.low at $087A.
FORTRAN enters one instruction later at $0879 for mode one. ENTIER goes via
$3A46 and $09BF to $087A with mode zero.

* **3/2.** B2 is zero. Bit six is clear, so $08E0 tests the low digit
  of B2 against the low digit of the limit minus one. With limit six
  the accepted low digits are zero through five. W1 measures a nibble
  borrow here. The test alone says nothing about higher digits. The
  call at $08D4 and dispatch via $08D8 reach $0900 with ACC zero.
  Mode two minus two sets W2. The branch at $0902 enters $0950.
* **1/2.** B2 is $7F. With bit six set, $08BE subtracts the mode from
  zero. Only a nonzero mode can fall through $08BF. The calculation
  `(B2 + 1) & $7F` gives zero and $08C5 selects $08D0. No intervening
  instruction writes A3. The only known path into $08D2 therefore
  subtracts one from a digit in 1…15. W2 must be set on this path.
  $08C7 selects page zero, clears the first group and leaves B2 at $40.
* **1.0E6.** B2 is six, so $08E4 falls through. At $08E6 zero minus
  mode two borrows, selecting $44. Zero minus mode zero selects $58.
  Both paths use the bank change at $08EB and call $214D. The display
  prints these codes in octal.

The bytes at $094F–53 are `2F 22 57 2F 22`. In **entier-tail** the
first two form a jump to $0922. In **integer-real** the CPU starts at
the first $22, executes ORI $57, then jumps from $0952 to $0922.
The biased count is $57 + 6 − 0 − 1 = $5C. W1 selects the return at
$092B to $3FA5, leaving the fractional digit intact. Both decodings
are required to explain the readback. The [indexed assignments and
D-RUN experiments](trainer-fields.md) also take the other exit at $0926.
A low-nibble borrow selects a diagnostic via $092A. The original
value is still written. The reason for choosing $57 remains open.

## When the cassette runs out of fields

Open [retry_short_record at $3652](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=3652#machine-code).
Choose **Replay fields-short**. The [programming appendix 3.050.187](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681),
§§5.12.5–7 on printed pages 94–95, describes writing and reading a
logical record and rewinding it. The manual says excess string destinations
receive spaces when the record contains too few values. Put OLD in the
second destination first so that an unchanged value is visible.

```text
"TEST"=>СА01
"TWO"=>СА02
"OLD"=>СА06
ВЫВОДА(,СА01,1)
F04(2)
ВВОДА(,СА05,2)
ПЕЧАТЬ(СА05,СА06,)
```

| Replay | Record | Write | Read | Result |
|---|---|---:|---:|---|
| fields-single | unnamed | 1 | 1 | TEST and OLD |
| fields-short | unnamed | 1 | 2 | ОШИБКА 46, then TEST and OLD |
| fields-pair | ABC | 2 | 2 | TEST and TWO |

The first two runs have identical 512-byte tape images. Only the read
count differs. The last run exercises the two-field loop and also changes
the name, so it cannot isolate a naming effect.

1. [Read the marker](p7/36_media.asm). A1 addresses page one. The first
   $54 is T. Copy eight bytes, restore A1 and decrement A6. With one
   more field requested, 1 becomes 0 without borrow, so $3671 repeats.
2. On $17 the branch at $3650 falls through. $3655 calls the
   [shared test at $381C](p7/38_operators.asm) with A5 in ACC.
   Both visits take $3659. The helper at $36E6 saves $FE at direct
   offset $78. The first read returns to $365D. The next attempts
   another read and enters the diagnostic path.
3. [Read the device reply](p7/32_tape.asm). Command $0C at $323B
   returns zero. The low digit in A0 selects slot $328A, which contains
   $E4. The destination is $32E4. Replies one and two would instead
   select $32A6 and $3292 respectively.
4. Command one at $33E7 returns two. BANK switches to the lower bank
   for the call at $33E9. The [error ladder](p7/10_decimal.asm) adds
   44 to the incoming two. Table 16, printed page 146, identifies code
   46 as an I/O data failure. The firmware reaches that diagnostic
   before another field is copied.

The manual describes the successful transfer rule. The trace shows an
I/O failure. It does not settle whether a different tape layout, a
different controller response or the П7 reconstruction accounts for it.
For the ordinary path see [the string round trip](reading-paths.md#follow-a-cassette-field-in-both-directions).

## Separate the name, length and arithmetic effects

Run `python3 -m tools.reading_controls` after the reader build. These 19
additional comparisons check both models. They reuse the existing
instruction, transfer and table coverage and stay outside the audit totals.

* Assign 1.5, −1.5, the REAL variable A holding 1.5, or 15.0E−1 to
  INTEGER I. Each enters $0950 and preserves the fractional digit.
  Both 0.5 and −0.5 enter $08D0 and clear the group. With 1.0E−2 the
  test at $08C5 falls straight through to $08C7 and also gives zero.
* Compare 1.0E5 and 1.0E16 with the error for 1.0E6. The first two
  reach $0950 and print `100000.` and `100000E+11`. Exponent 16
  has low digit zero, so it passes the same test as exponent zero.
* Keep one field in the first record and request two. With or without
  the first name ABC, the result is 46 and OLD when no record follows.
  Before rewinding, add `ВЫВОДА("DEF",СА02,1)`. The second destination
  now prints DEF. Changing only that name to XYZ changes the output to
  XYZ. The payload is TWO in both cases. This distinguishes the following
  record’s name from its payload. The read enters $3652 twice in all six
  comparisons.
* Compare ENTIER of −1.1 and −0.01. They print −2 and −1, respectively,
  without entering the product loop. For −1.001 and −101.0/100.0,
  $0836 runs 255 times in each case and the printed values are 1.30000
  and 12.7724. The number of passes alone cannot predict the result.

## Reproduce the comparisons

Run `make firmware-reader RESTORED=1` with the
[documented prerequisites](../docs/firmware-audit.md#run-the-investigation).
The [retained inputs](audit-runs.json) include retirement totals and
circuit comparison hashes. The reader checks RAM, flags, calls and
returns against the step recordings. Check the browser output and the
two full tape hashes with [the DAC export](../docs/firmware-audit.md#publish-to-dac).
See [questions 88–90 and 104–107](../docs/open-questions.md) for what
the checks leave open.
