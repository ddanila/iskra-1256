# When a FORTRAN array changes another variable

Open [the trainer at $2E57](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=2E57#machine-code).
In **Follow execution**, select **alias-b** and compare it with **separate-b**.
Select **Read B**. One card shows $30 at $010D and the other shows $90 at
$0141. These are the first packed digit pairs for 3 and 9.

Both runs enter this main program on a 4 KiB trainer.

```fortran
PROGRAM
COMMON X(2,2)
REAL B
B=9
X(2,1)=3
A=B
WRITE(7,1)A
1FORMAT(E14.6)
STOP
END
```

**alias-b** ends the deck here with two dollar signs. **separate-b** ends
the main program with one and adds an unused unit, `SUBROUTINE P`, `RETURN`,
`END$`. The latter uses a second DISPLAY contact. There is no CALL in
either main program. See [the full inputs](trainer-replays.json), including
the two that swap the assignments and read X instead of B.

| Recording | First write | Second write | Read for A | Display |
|---|---|---|---|---|
| alias-b | B at $010D | X at $010D | B at $010D | 3 |
| separate-b | B at $0141 | X at $0125 | B at $0141 | 9 |
| alias-x | X at $0112 | B at $0112 | X at $0112 | 9 |
| separate-x | X at $012A | B at $0146 | X at $012A | 3 |

The first digit is a particularly useful witness. Each write reaches
[$3E55](trainer/3d_translator.asm), the header follows at $3E83 and
$3E9A reads the digit from RAM. With a single unit the last assignment
wins in both directions. Adding a unit changes the allocator's path
before it changes the program's result.

## From the first comma to four slots

The grammar reader at $1BDD fetches [the comma path](trainer/1a_shared_tables.asm#L387).
In `COMMON X(2,2)` the workspace action at
[$2CA5](trainer/28_execution.asm#L1185) runs with selectors **0, 4, 1, 4, 2, 3**.
Each selection uses the low-byte offset at $2CA9 + selector on page $2C.

| Selector | Entry | Effect |
|---|---|---|
| 0 | $2CAE | Save the record position in pointer five. |
| 4 | $2CC6 | Copy pointer ten to two. Scan an extent with six digits of precision and count it at $2C74. |
| 1 | $2CB6 | Enter $38FC after the first instruction of division. BANK selects П10 for $06E9. Exchange the operand groups and return to П9. |
| 2 | $2CBA | Call $32F4. Three additions of $10 select the multiplication path. The two scanned extents give four. |
| 3 | $2CBE | Decode the product. Store $00 $04 from $7E:$7F through the position in pointer five. |

The $1BF3, $1BF7 and $1BF9 heads request the next byte. Their arguments
are 1, 4 and 2. Between them $1BF5–$1BF6 changes the grammar cursor to
$09:$1E. A single extent skips the exchange and multiply. Compare
**common-single**, which also follows the initializer through $1C50–$1C51.

## Why the end moves back

The pointer pairs are big-endian at $66 + 2 × selector. During this pass
pointer eight is the running end, nine the saved end and fourteen the
start from which each unit lays out the shared area. The following
pseudocode covers the observed 4 KiB cases. All pointer additions wrap
at 16 bits.

```text
on an array at $2F3E
    read count from the shape
    running ← running + 7 × count             $2854
on reaching $2F14
    if saved < running then saved ← running   $2F1C
    running ← start                           $2F20
at the zero tag ending pass zero
    running ← saved                           $2E57
    while pointer_3 ≠ $0E01                   $2E59
        descriptor ← pop pair from pointer_3
        store running at descriptor + 2
        running ← running + 7
    saved ← running                           $2E67
```

[$2082](trainer/20_pointers.asm#L208) compares pointers nine and eight
for $2F18. For unequal pages the firmware subtracts the left page from
the right. W1 compares the low nibbles, which are the complete page
numbers here. On the same page the byte subtraction goes the other way.
A borrow goes through $2091–$2092, turning zero into $FF and back.
That sets W1. Otherwise $2094 returns one and clears W1. At $2F18 a
set W1 means the running end is larger. This interpretation needs the
page range assumption.

In **alias-b**, [$2854](trainer/28_execution.asm#L78) advances $0106 by
28 to $0122. The scan does **not** visit $2F1C. At $2E57 it reloads $0106.
The pending records receive $0106 and $010D. X(2,1) also uses $010D.
In **separate-b**, $011E + 28 gives $013A. The scan visits
[$2F14](trainer/28_execution.asm#L1772) and saves that end. $2E57 now
reloads $013A, keeping the pending records past all four slots of X.

## When the overwritten bytes are bounds

Remove REAL B and use `X(i,j)=3` followed by `A=X(i,j)`. **common-row**
advances $00FD to $0119 and reloads $00FD. Only one pending scalar
remains. The bounds start at $0104. They occupy four bytes per number
even though the COMMON slots are seven bytes apart.

| Subscripts | COMMON destination | What the next lookup sees | DIMENSION destination | Shared destination |
|---|---|---|---|---|
| 1,1 | $00FD | A also uses this slot. The result is 3. | $0112 | $0140 |
| 2,1 | $0104 | First lower bound changes from 1 to 3. The result is 0105. | $0116 | $0147 |
| 1,2 | $010B | A bound's header becomes $30. The result is 0104. | $011A | $014E |
| 2,2 | $0112 | A digit pair of the second upper bound becomes $30. The result is 0104. | $011E | $0155 |

The suffixes **first**, **row**, **column** and **last** follow this order.
For example, compare **common-row**, **dimension-row** and **shared-row**.
The DIMENSION runs all print 3. The shared runs include a subroutine
that doubles the element in place, so they all print 6. The address
progression matches [DEC FORTRAN IV §2.6.3](https://www.bitsavers.org/pdf/dec/pdp11/rt11/v4.0_Mar80/4_fortran/DEC-11-LFLRA_FORTRAN_Language_Reference_Manual_Jun77.pdf#page=37).
The addresses, widths and overlap above come from these Iskra traces.

For **common-row**, stop at **Overwritten bound**. $3E9A reads $30.
The difference for index two is negative. At $34C4 the sign test
falls through and $34C6 reports $45, octal 0105. For **common-column**
and **common-last** the masked exponent at $33F0 is $30 or $3C.
Subtracting the precision of six does not borrow. $33F4 supplies −1,
so $34C6 reports $44, octal 0104. **common-vector** and
**common-vector-unit** isolate the overlap with a single subscript.

[Repeated initializers](trainer-declarations.md#a-header-lands-on-a-bound)
show how the collision can involve only the last byte of a numeric
record. The six-digit initializer loop and subsequent COMMON lookup
use different strides. [Compare the header after a second unit](trainer-links.md#a-separate-unit-moves-the-bounds)
to see how the last tag read at $2E40 can affect a later numeric result.

These runs establish the address collision. They leave the intended
single-unit COMMON convention open. See [question 111](../docs/open-questions.md).

## Nearby limits in the translator

* **array-single** and **array-extra** give one or two initializers to
  `DIMENSION X(1)`. The first store succeeds in both. The second value
  reaches [$33CD](trainer/32_expressions.asm#L431) with a zero 12-bit
  count. $33D1 increments the pair to one, then $33D3 passes −4.
  The result is $41, octal 0101, with no second store.
* **heading-fifteen** accepts fifteen formal names and calls the procedure.
  In **heading-sixteen**, $2C76 tests 15 + 1. Its low carry sets W1.
  [$2C7E](trainer/28_execution.asm#L1149) reports position 1070 on the
  closing parenthesis. The count remains 15.
* **external-dimension** tries to dimension a name already declared
  EXTERNAL. B7 = 9 takes $3080 to [$3048](trainer/28_execution.asm#L2062).
  That first increment adds one to the **value-unknown** path, so the
  diagnostic changes from 0051 to 0052. **external-call** and
  **external-unresolved** show two routes to 0074, naming F and P.

The [checked reading stops](../tools/trainer_storage.py) test the stores,
reads and diagnostics in order. The [independent instruction replay](../tools/reader.mjs)
checks every intervening RAM access. The [multi-instruction checks](../tools/trainer-algorithms.mjs)
also predict the pointer comparisons, record writes and low carries.

## Why a low byte of one can still mean 128 names

On the last pass through [the pending descriptors](trainer/28_execution.asm#L1604),
both pointer bytes must match. A single REAL declaration shows why.
Use **pending-128**. The names run from A0 through A9, B0 through B9
and so on up to M7. The program stores one in A0, two in M7, adds
M7 to A0 and prints A0. The neighboring examples change the end of
the list and both references to the last name.

| Last name | Initial pointer three | First slot | End after the last pop |
|---|---|---|---|
| M6 | $0EFF | $0463 | $07DC |
| M7 | $0F01 | $046A | $07EA |
| M8 | $0F03 | $0471 | $07F8 |

Every pending address occupies two bytes above $0E01. For M7,
$0E01 + 2 × 128 = $0F01. The [first XOR](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2E5D&recording=pending-128&step=2977750#machine-code)
finds the low byte equal to one. The [second test](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2E63&recording=pending-128&step=2977753#machine-code)
finds $0F different from $0E. $2E70 processes the pair. For M6
the first test goes straight to $2E70. For M8 it takes one pop to
reach $0F01.

M7 therefore gets the first slot. A0 gets the last, $07E3.
[The same page test](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2E63&recording=pending-128&step=3000184#machine-code)
now sees $0E01, so $2E65 saves $07EA as the new end. Compare
[writing two to M7](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=pending-128&step=3086398#machine-code) with
[reading three from A0](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E9A&recording=pending-128&step=3090977#machine-code).
[The replay checks](../tools/trainer_selections.py) follow each
decrement, the final pointer copy and both ends of the allocation.
