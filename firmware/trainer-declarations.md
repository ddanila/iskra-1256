# Following a FORTRAN declaration through both ROMs

Start at [the repeated store in DAC](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=3C73#machine-code).
Select **repeat-two**. Compare **repeat-plain** and **repeat-long**.
All three programs enter through the keyboard. In the first one, follow
the asterisk from the grammar in П10 to two writes in П9.
Compare [the same list grammar reached from ALGOL](trainer-lists.md#where-algol-joins-the-fortran-initializer)
and [a repeat that lands on a Boolean control](trainer-lists.md#why-repetition-changes-the-answer).

```text
PROGRAM
DIMENSION X(2)=2*3.
A=X(2)
WRITE(7,1)A
1FORMAT(E14.6)
STOP
END
```

## Why the count is read twice

The [grammar at $1C25](trainer/1c_fortran_tables.asm#L33) first checks for a
count followed by an asterisk. In **repeat-plain** the first value is
`3.` and the next character is a point. The ordinary value path at
$1C33 handles it. In **repeat-two**, the test succeeds. $1C29 restores
the input cursor, $1C2A calls $1EF2 again and $1C2C matches the asterisk
a second time. This is the same input position in both passes.

[The first digit](trainer/1d_selectors.asm#L382) must be $31–39. Later
digits can be $30–39. The subtraction at $2697 therefore borrows for
the first zero in **repeat-empty** and **repeat-leading**. Both finish
at the asterisk with 2640. The grammar position is $05A0 in hexadecimal.

The two count actions at $1EF6 and $1EFC supply selector two to $2521.
[accumulate_decimal_count](trainer/23_workspace.asm#L712) starts with
ACC zero and BF holding a digit.

```text
digit ← byte(BF − $30)
x ← RAM[$43]
if x + $EA carries then go to $25DF
A0 ← x + x
sum ← A0 + A0 + A0 + A0 + A0 + digit
RAM[$43] ← byte(sum)
if the last addition carried then go to $25DF
go to $250F
```

The first test leaves at most 21. Five copies of 42 plus 9 give 219.
The second carry at $2560 is impossible **for a decimal digit**. The store
at $255E preserves W2. **repeat-limit** reaches 219 twice. In **repeat-high**
the prefix 22 rejects even the final zero of 220 on both passes. The second
pass reports 4375, octal for the grammar position $08FD.

`make firmware-digits` runs [a separate directed check](../cosim/digit_conversions.c)
over every prefix byte, every BF byte and all four initial W1/W2 pairs.
Outside the digit range the second carry is possible. For example, with
x = 21 and BF = $5E the last add is 210 + 46. These seeded entries have
no weight in the keyboard audit.

## From the asterisk to the last copy

The argument at $1C2E supplies $C2. $2CD1 backs up pointer nine and
$2C1B calls the byte writer. In **repeat-two** the record beginning at
$00B8 reads as follows at the start of RUN.

| Address | Bytes | Meaning |
|---|---|---|
| $00B8 | 3D 32 | Equals sign and the original digit two |
| $00BA | C2 02 | Repetition marker and binary count |
| $00BC | 8D 33 2E | Number marker and the text `3.` |

The [class C handler](trainer/32_expressions.asm#L1605) reads $02 from
$00BB, stores it at $48, advances pointer two and pushes $17. The stack
priority at $3917 is one. When the marker is popped, $39B7 subtracts the
$10 base from the selector and reads slot seven at $39C0. This enters
[store_repeated_initializer](trainer/3c_fortran.asm#L109).

| Step in repeat-two | Effect |
|---:|---|
| 152,128 | Enter $3C73 with two slots and two copies left. |
| 152,179 | Start the four bytes `30 00 00 00` at $0102. |
| 152,233 | Decrement $48 to one. The second subtraction does not borrow. |
| 152,237 | [Advance one record](trainer/3d_translator.asm#L813) and reduce the slot count to one. |
| 152,271 | Enter $3C73 again with pointer seven at $0106. |
| 152,379 | Zero minus one borrows. Discard one stack byte and compare priorities again. |

The loop leaves pointer seven at the last element. The next separator
can still advance it. In **repeat-before** and **repeat-trailing**, a
single value precedes or follows the pair. In **repeat-mixed**, the
second $C2 supplies three copies of −1 after the two threes.
**repeat-double** uses D-RUN. Its six packed pairs and header start at
$0108 and $010F. **repeat-limit** writes all 219 records from $010A
through the header at $0475.

Compare the two counters in [the space test](trainer/32_expressions.asm#L459).

* **repeat-long** has one slot and two copies. The second call finds
  $7E:$7F zero, increments it to one and reports 0101. It returns at
  $33D6 without another numeric write. The repetition count still falls to zero.
* **repeat-short** has three slots and two copies. Both writes succeed.
  The later read of X(3) finds $FF at $010C and reports 0102.
* **repeat-plain** supplies both values separately. Its last marker $10
  selects $3C00. That path shares the space test and leaves $48 alone.

## A header lands on a bound

Replace DIMENSION by COMMON in the first program. At six digits, the
initializer still moves **four** bytes. A COMMON subscript uses **seven**.
In these single-unit programs the first lower bound starts seven bytes
after the base. See [the placement of the pending scalar](trainer-storage.md#when-the-overwritten-bytes-are-bounds).

| Recording | Initializer | Base | Last header | Later access |
|---|---|---|---|---|
| repeat-common | `2*3.` | $00F4 | $00FB ← $00 | X(2) reports 0105 |
| repeat-cplain | `3.,3.` | $00F5 | $00FC ← $00 | X(2) reports 0105 |
| repeat-cfirst | `2*3.` | $00F4 | $00FB ← $00 | X(1) returns 0 |
| repeat-preserve | `2*3.E16` | $00F7 | $00FE ← $10 | X(2) returns 1 |
| repeat-preserve-first | `2*3.E16` | $00F7 | $00FE ← $10 | X(1) returns 3 × 10¹⁶ |

The first digit pair of the lower bound changes from $10 to zero in
**repeat-common**. The [first difference](trainer/32_expressions.asm#L2275)
is 2 − 0. Adding one and subtracting the second bound gives 3 − 2 = 1.
The difference is positive. [$3A89](trainer/32_expressions.asm#L2289)
reports 0105. The same calculation for X(1) gives zero and passes. Its
offset is one, so the subsequent read at $00FB sees the zero just written.

With exponent sixteen the header itself is $10, preserving the original
bound. Now X(1) reads the first copy. X(2) selects the bound at $00FE,
three bytes after the start of the second copy. This explains the one.

With **exponent fifteen** the last header is $0F. It reaches the low
digit of the operand at $000F. Run `python3 -m tools.trainer_limits`.
The circuit and reference agree through 153,461 instructions. At $03EA
the circuit model stops before subtracting the invalid digit. There is
no verified output or coverage claim for the rest of that run.

[Compare RUN with D-RUN](trainer-links.md#which-header-belongs-to-x2)
to separate the overlap with a bound from the leftover name tag in
a partially written element. **common-pad** and **common-align**
use the same source with an extra unit.

## Returning from a statement function

Open [the return in DAC](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=3A2E#machine-code).
In **statement-id** the two lines between PROGRAM and WRITE are
`F(T)=T` and `A=F(3.)`. The term *statement function* follows the
[IBM Series/1 FORTRAN IV reference, chapter 7](https://www.bitsavers.org/pdf/ibm/series1/GC34-0133-0_FORTRAN_IV_Language_Reference_Feb77.pdf#page=82).
The implementation details below come from the Iskra recordings.

1. The [name grammar](trainer/1c_fortran_tables.asm#L118) reads T. At RUN
   the class byte following F is $88. $360D uses $3617 to skip the
   definition. At the call, $3504 reads $350E and enters $353A.
2. The priority at $3908 is twelve. Selector eight at $39A4 dispatches
   through $39AE to [the shared body entry](trainer/32_expressions.asm#L2253).
   It saves $00D1 in pointer five and sets pointer two to $00BA, the
   body. $3A29 passes $3C to the trace routine. Mode zero suppresses output.
3. [The return](trainer/32_expressions.asm#L2173) starts with the seven
   bytes `80 00 D1 08 01 03 00` at $0FF3. Read them as mode $80, cursor
   $00D1, selector eight, workspace $0103 and flag zero. Retreat the
   cursor to $00D0. Read backwards from $0103 to restore $44 = $11
   and pointer seven = $0000.
4. The selector in A5 survives those reads. XOR $08 sets W1, so $3A1A
   [skips the operand reload](trainer/32_expressions.asm#L2208).
   Bit four of $44 prevents conversion. Set $33 to one and use cleared
   ACC to zero $3B. The return marker is $3E. A receives `30 00 00 00`
   at $00F4.

**statement-mul** multiplies two arguments. **statement-square** uses
the same argument twice. **statement-twice** executes both returns in
`F(3.)+F(4.)` and writes 25. **statement-value** evaluates `1.+2.`
before adding one in the body. **statement-in** declares INTEGER T
and returns 2.5, as does **statement-half** without that declaration.
Declaring F and T before typing `F(` gives 2362 in **statement-int**.
An empty call gives 2060 in **statement-err**. In **statement-inner**
the reference to F inside G produces 0076 during the name search.

Compare [a function ending in END](trainer-calls.md#does-end-return)
with **statement-twice**. The subprogram returns via selector four
and reads a result slot. Selector eight in the statement function
uses the value already in the digit group.

The [replay checks](../tools/declaration-algorithms.mjs) compare both
stacks and the saved values with the writes at each return. The [recorded
inputs](trainer-replays.json) also include **edit-header** before the
equals sign and **edit-function-short** after STOP. Compare their
[listing records](trainer-editor.md#how-many-bytes-make-one-character).
