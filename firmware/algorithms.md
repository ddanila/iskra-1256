# Following a value through the Iskra firmware

Each ROM page begins with a reading cue. A page may contain unrelated routines,
and a jump can enter the middle of a shared sequence. Start with a value that
you can vary at the keyboard and follow it through the instructions below.

## From 9+3 to a stored program

Enter these three lines on the 4 KiB П7 machine.

```text
#9+3=>А00
#ПЕЧАТЬ(А00,)
СЧЕТ
```

Open [the translation module](p7/2a_translation.asm). At $2A48 the firmware
saves the fetched grammar byte and advances A0. The path through $2A52 uses
bits 5–0 as a count and $2A56 keeps bits 7–6 as a class. After the decrement,
$2A5E adds the remaining count to A0. The restart path at $2AEE restores A0
from B4. This describes one path through the grammar. A value in a grammar
table need not have the same meaning when stored in a program.

At [the store at $2C2B](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=2C2B#machine-code)
the first write goes to $0FFF. Read the following bytes in descending address
order. A later write at the same address supersedes the earlier one. The
first example writes $13 before replacing it with $B0 at $0FFC.

|Expression|Target and print argument|Final bytes written by $2C2B|Printed result|
|---|---|---|---|
|9+3|А00|29 14 23 B0 09 70 1C A2|12.000000|
|9+4|А00|29 14 24 B0 09 70 1C A2|13.000000|
|8+3|А00|28 14 23 B0 09 70 1C A2|11.000000|
|9+3|А01|29 14 23 B1 09 71 1C A2|12.000000|
|9+3|А10|29 14 23 BA 09 7A 1C A2|12.000000|

The examples distinguish $20 plus a digit, $B0 plus a destination index
and $70 plus a read index. They establish those relationships only for
the tested indices. The following tokens occur between the digit bytes
for binary operators or after the digits for postfix functions.

|Operation|+|−|×|/|^|INT|SQR|EXP|SIN|COS|LN|ABS|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|Hex byte|14|15|16|17|18|34|36|37|38|39|3B|3E|

## Why π looks scrambled in the dump

Compare [П7 $3D00](p7/39_scientific.asm) and [trainer $0500](trainer/01_runtime.asm).
Both hold exactly 146 matching bytes. The first 58 form two rows of 29.
The remaining 88 form eight rows of 11. Each copy reads **down** a column.
At П7 $3C74 or $3C8B the firmware supplies the stride in A2. A1 contains the
current index. At $3DBB, TABLE reads one byte and $3DBC writes it through A0.
The next iteration decrements A0 and adds A2 to A1. The trainer splits this
loop between $05E5 and [the continuation at $089B](trainer/06_arithmetic.asm).

|First offset|Read offsets in hex|Byte pairs in read order|Interpretation|
|---|---|---|---|
|42|42 4D 58 63 6E 79 84 8F|23 02 58 50 92 99 40 58|ln(10) ≈ 2.302585092994058|
|43|43 4E 59 64 6F 7A 85 90|31 41 59 26 53 58 97 98|π ≈ 3.141592653589798|
|44|44 4F 5A 65 70 7B 86 91|15 70 79 63 26 79 49 08|π/2 ≈ 1.570796326794908|

The decimal points are inferred. Keep the final digits as stored. The
preceding column ends in $6D, so decimal encoding cannot be assumed for
the whole table.

The same arguments in П7, FORTRAN and ALGOL give the same ordered column
starts for sine, cosine and square root. For example, SIN(9) reads
`02 43 44 44 02 44 0C 3E 13 13`. The two trainer languages share a ROM.
For П7, the sequence for 9^3 splits exactly into the sequences for 9 LN
and 9 EXP. This supports a logarithm and exponential implementation. It
does not identify the intermediate argument to EXP.

## Follow the evidence

In the [DAC browser](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=3D43#machine-code),
open **Arithmetic columns** and select a byte. **Program comparisons**
links the first use of each column to its source. In a recorded program,
**Last writers** follows a read back to the instructions that wrote its
bits. A partial write can leave two producers. Missing writes stay explicit.

Run `make firmware-report RESTORED=1` after [preparing the build](README.md#reproduce-the-review).
The [24 extra trials](../tools/firmware_probes.py) check display text, the
final П7 writes and the ordered TABLE addresses and values. The exported
`contrasts` arrays retain repeated reads. These trials are separate from
the 145-session coverage corpus and the 35 complete recordings.
