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
The replay verifies the count and the return to $094B. The trace explains
the extra work. It leaves open why the result disagrees with ALGOL.
No ROM patch is part of this test.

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

Run `python3 -m tools.reading_controls` after the reader build. These ten
additional comparisons check both models. They reuse the existing
instruction, transfer and table coverage and stay outside the audit totals.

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
two full tape hashes with `node tools/check-audit.mjs` after the build.
See [questions 88–90 and 104–105](../docs/open-questions.md) for what
the checks leave open.
