# When an address becomes an operator

[Open **place-c0** at the last DISPATCH](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3816&bounded=place-c0#machine-code).
Step once. The next CALL takes one byte from a JMP and one from an
ADD. It enters six stores in the middle of the class directory. To
reach them from the keyboard, change the declared size of a FORTRAN
array and the spacing of a STOP line.

## Put any byte at the cursor

The [program generator](../tools/trainer_position.py) uses a deliberately
out-of-range selector. This tests where the interpreter goes after
[computed GO TO](trainer-transfers.md#where-does-computed-go-to-land).
It does not specify the meaning of an out-of-range selector in FORTRAN.

```text
PROGRAM
DIMENSION X(n)
<indent>I=5
GO TO(2),I
2STOP
3STOP<pad>
STOP
END
```

Replace `n` by a decimal bound. The indent is exactly 30 minus the
number of digits in the bound, in spaces. The pad is zero or more spaces
**before** the newline. Use the trainer's program entry and DISPLAY,
or D-RUN followed by DISPLAY. In this family of inputs the saved end
of the workspace at $006C…$006D is predictable.

| Mode | End address | Values of pad |
|---|---|---|
| RUN | $0119 + 4 × n + pad | 0…3 |
| D-RUN | $011F + 7 × n + pad | 0…6 |

The different widths reflect the [packed layouts](numerics.md).
The constants include the particular program and its scalar storage.
For a desired low byte start on page two. If the result would be
below the base plus $0100, use page three. Subtract the base and
divide by the width. The quotient is the bound and the remainder is
the pad. For $C0 in RUN, $02C0 − $0119 = 423 = 4 × 105 + 3. Use
27 leading spaces and three trailing spaces. In D-RUN use 59, 28
leading spaces and four trailing spaces for the same address.

### Why the cursor reaches $006D

1. Pointer two reads $86 at $00E5 and the following control byte $01.
   Now pointer two is $00E7. [The mode load](trainer/32_expressions.asm#L1156)
   supplies $80 in ACC. The first low-byte add wraps to $67. The
   [increment at $2002](trainer/20_pointers.asm#L23) replaces the carry
   and writes $68. The second advance writes $69.
2. The next read is the low byte of pointer one, $87. This time the
   control byte at $006A is zero. [Skip the pair](trainer/32_expressions.asm#L1103)
   with zero in ACC. $006B becomes $006D.
3. [The execution reader](trainer/28_execution.asm#L248) copies the byte
   at $006D to $40. It keeps the low digit in A4 and saves the high
   digit at $52. After advancing pointer two it uses the high digit at
   $2919. The next operation has ACC zero.

In the RUN example $2133 reads $C0 at step 153,230. The class dispatch
is 24 retirements later. Its slot $2927 supplies $D0. The path through
$29D0…$29D2 leads to $3800 with zero in A4.

## The instruction between two instructions

[Class C](trainer/32_expressions.asm#L1590) saves the low digit with
bit four set. It then subtracts ten from the original digit, modulo
256. The index for zero is $F6. Adding it to $18, again modulo 256,
reads $380E. That byte is the ADD A4 opcode $B4. The destination of
the dispatch at $3816 is therefore $38B4.

| Start | Bytes | Effect |
|---|---|---|
| $38B3 | 2F 09 | The ordinary jump goes to $3809. |
| $38B4 | 09 24 | Bank one selects $2924 and the saved continuation is $38B6. |
| $38B5 | 24 38 | The ordinary ADD reads expression mode at offset $38. |

The [two encodings](trainer/32_expressions.asm#L1768) share both CALL
bytes. Changing the jump destination or the following operation can
change the CALL. [The assembler](../docs/assembly.md) checks them
together. The return address would itself be the operand of the ADD.
The recording shows no return.

At step 153,267 the stack pointer changes from 14 to 15. The next
six instructions use [the class offsets](trainer/28_execution.asm#L270)
as opcodes. B9, BA and BB go from 00 03 01 to 00 00 00. A0, A1 and A2
go from C0 73 0E to C0 70 00. The first mask is $FF, the second $0F.
The two unchanged values still have measured writes. The last completed
instruction is $2929 at step 153,273.

### Where both models stop

[Table 12 in the logic-unit manual](../docs/logic-unit.md#table-12-and-the-measured-workloads)
gives the opcodes for those stores. The following candidate fetches
have no entries in that table. The [decoder investigation](../docs/undocumented.md#firmware-witnesses)
explains the remaining electrical uncertainty. The same addresses and
bytes occur in both precisions.

| Byte at $006D | Slot read by $3816 | Last retirement | Next PC | Byte at that PC | Ordinary use |
|---|---|---|---|---|---|
| $C0 or $C5 | $380E or $3813 | $2929 | $292A | $2B | Offset for class F |
| $C3 | $3811 | $3816 | $3825 | $34 | ADDI operand |
| $C6 | $3814 | $3816 | $3823 | $2A | CALL operand |
| $C7 | $3815 | $3816 | $38F6 | $32 | ADDI operand |

The direct cases stop on the dispatch itself. A displayed next PC
does not establish the operation of its byte. Compare
[**place-c3**](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3816&bounded=place-c3#machine-code)
with **place-c0**. Both models attempt the next fetch separately when
checking the boundary.

## Which programs return to the keyboard

* **place-dollar** reads $24. Action four at $3572 goes to $35A2.
  Pointer two retreats to the stop byte before 0017 STOP.
* **place-self** reads $C8. Eight minus ten gives $FE. The slot for
  [DISPATCH at $3816](trainer/32_expressions.asm#L1598) is $3816 itself.
  Its opcode $30 selects $3830. Two increments give the index for
  $3832. The byte $A2 at $3836 also enters $35A2.
* **place-priority** reads $DC. Digit twelve selects incoming priority
  eight at $393C. The stack byte $29 at $0FFA has priority one at
  $3929. Restore the stack pointer and follow continuation one.
  $397A reads $30 at $3988. The rest matches **place-self**.
* **place-repeat** reads $86 again. This time $6F + $80 + 2 = $F1.
  A comma at $00F1 precedes a reference to $00DC. After the assignment
  path the firmware reports 0013 TOO BIG and restarts RUN.

The corresponding `-long` recordings show the same results in D-RUN.
A separate control, **place-add**, uses D-RUN with bound 12 and 21
trailing spaces. It reaches $0188, one page below the usual $0288.
After $88 the reader reaches $DE at $0071. Digit fourteen selects
$398A, where the [ADD opcode](trainer/32_expressions.asm#L2000) supplies
$24. At $3824 the pair store and two pushes lead to index four at
$3832. The offset $EC selects $35EC. A later reference reaches $0101
and eventually a dollar at $0077 supplies STOP. Holding the selected
byte constant while changing the layout can change the outcome.

## When the same address gives different results

Compare each recording with its `-long` partner. These programs
agree on the address to follow but disagree on its contents.
A tag $FF selects [the PAGE loop](trainer-tags.md#reaching-the-operand).
The other path follows [a link back to zero](trainer-transfers.md#change-just-the-declaration).

| Recording | Reference | RUN | D-RUN |
|---|---|---|---|
| **place-02** | $02 at $006D then $00 at $006E | $0200 holds $FF | $0200 and $0201 both hold zero |
| **place-83** | $03 at $0075 then $01 at $0076 | $0301 and $0302 both hold zero | $0301 holds $FF |
| **place-88** | $02 at $0075 then $01 at $0076 | $0201 holds $01, $0202 holds $FF, the pair at $01FF is zero | $0201 holds $FF |

For **place-83** and **place-88**, follow $DE and the same ADD at
$398A as in **place-add**. The first tag comparison after the store
uses pointer one through $0072…$0073. The next reference at
$0075…$0076 is the one that separates the two precisions.

To find out why, inspect the **last store** at the address being
followed. [The allocation loop](trainer/32_expressions.asm#L2412)
repeats [an unassigned numeric value](trainer/32_expressions.asm#L251).
Only the leading pair is set to $FF. The other pairs and the header
can keep earlier values. [The pair copy](trainer/3d_translator.asm#L392)
writes the digits at $3E55. [The pointed store](trainer/20_pointers.asm#L728)
writes the header at $223F.

* **place-02** reads the first pair of the slot starting at $0200.
  In **place-02-long**, the slot begins at $01FD. $0200 is an interior
  pair. Both were written before the jump.
* **place-83** takes another trip through the allocation loop **after**
  reading $83. The slot begins at $02FF in RUN and $0301 in D-RUN.
  The two stores at $0301 occur at steps 154,021 and 152,934.
* **place-88** reads the header of the slot beginning at $01FE.
  The following $FF starts the next slot at $0202. D-RUN instead
  starts a slot at $0201. Compare $223F writing $01 at step 142,692
  with $3E55 writing $FF at step 142,536.

## Entries that share bytes with other paths

* In **place-ae**, $3788 reads the opcode $30 at $3798. The destination
  [$3730](trainer/32_expressions.asm#L1344) normally supplies the $6A in
  `ADDI $6A`. On this path it subtracts three from zero. The append
  routine uses the resulting $FD to read 87 00 at $00FD…$00FE.
* For **place-c9**, the page operand $38 at $3817 directs execution
  to [$3838](trainer/32_expressions.asm#L1642). The offset seen in
  **place-add** now executes as `ST.H [A4]`. A4 is nine and the page
  is zero. The high-digit write at $0009 leaves the value zero.
  The stack supplies $2099 and $0085. Reading $A8 at $0085 sends
  [the declaration scan](trainer/28_execution.asm#L716) past installed
  RAM. Zero replies continue through $FFFF. After wraparound the first
  accepted tag is $80 at $0038, the expression mode itself. A zero
  pair at $0086 sends the reader into the 87-instruction link loop.
* In [**place-df**](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=394D&bounded=place-df#machine-code)
  TABLE reads $00 from $393F. The next PC is $394E, which saves zero
  at $43. The priority is a value. DISPATCH would have used the value
  as a low address byte.

### What keeps printing

In **place-27**, the low byte of $0227 opens a quoted field. The reader
starts at $006E and does not find another quote until $00D9. The next
byte $A2 at $00DA resumes evaluation. The same jump runs again. SP
advances four slots modulo sixteen on each pass. Compare four passes
at a time to align the stack. The observed periods are 75,784 retired
instructions in RUN and 77,644 in D-RUN. Repetition includes the
display commands. Neither recording reaches a keyboard wait in this
comparison.

## Reproduce the comparison

After `make firmware-reader RESTORED=1` run
`python3 -m tools.trainer_position --jobs 8`. Inspect
`build/firmware-audit/trainer/positions.csv`. Each row gives the bound,
pad, selected pointer, read and dispatch steps, ROM address, result
and digest. For a second lookup the `selected_` columns identify it.
For the matched layouts compare `numeric_start` with `numeric_bytes`.
The writer columns locate the last store before `indirect_read_step`.
The check watches the address from power on, then verifies each pair
and its header in a second window around that store.
The final step is the measured end of the comparison. A budget exit
alone cannot establish repetition.

The native interpreter locates the read first. Both models restart
from power on with the same contacts. The comparison includes the
display, rolling checks of retirements and bus activity, the final
RAM image and detailed windows. The repeat check matches three turns
including flags, RAM accesses, live stack mask, top of stack and I/O.
The long scans have a second window. The [recording guides](../tools/trainer_position_paths.py)
keep explicit steps for DAC. [Predictions](../tools/position-algorithms.mjs)
use the registers and RAM **before** the selected instructions.
Only sessions reaching a wait contribute to audit coverage.
