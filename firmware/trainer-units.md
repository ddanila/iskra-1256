# A call across the language boundary

The trainer can run a FORTRAN main program with an ALGOL procedure,
and an ALGOL main program with a FORTRAN function. In both directions
it resolves the name on the machine, from ordinary keyboard input. The
language of the caller alone cannot tell you whether the procedure can
change the caller’s variable.

## Which heading controls X?

Start with **bridge-sub-name**. Enter the two units together.

```
PROGRAM
A=2.
CALL P(A)
WRITE(7,1)A
1FORMAT(E14.6)
STOP
END$
PROCEDURE P(X);REAL X;X:=X+1;$
```

The first dollar ends the main unit. The next one ends the separate
definition. Compare **bridge-sub-value** with `VALUE X;` inserted
before `REAL X;`. Predict the output from the address the assignment
will use.

| Read or write | [By name](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B9A&recording=bridge-sub-name&step=222231#machine-code) | [By value](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B9A&recording=bridge-sub-value&step=229096#machine-code) |
|---|---|---|
| A starts with the packed pair $20 | $010B | $010F |
| Control of X at $3B9A | $90, go to $3B9C | $10, go to $3BC1 |
| First word at the stack top $0FF2 | $00AF, the tag of A | $011B, the copy |
| Next word | $00F2, the tag of X | $00F2 |
| New link at $00F4…$00F5 | $00AF | $011B |
| Where the first pair becomes $30 | $010B | $011B |
| WRITE of A | `0.300000E+01` | `0.200000E+01` |

Open [the two calls at $3B9A](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B9A&recording=bridge-sub-name&step=222231&compare=bridge-sub-value&comparePc=3B9A&compareStep=229096#machine-code).
Step once to see the paths separate. Select **Read both stack words**
to bring the recordings back to the same instruction.

At the [choice of passing mode](trainer/32_expressions.asm#L2518)
the named actual is present in both cases. Bit seven of the formal’s
control decides whether to use its address. In the first replay
$00AF holds `82 10 01 0B`. The last two bytes lead to A. In the
second replay $3BCD loads the scalar and $3BD4 arranges a private
value. [Step 229301](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=bridge-sub-value&step=229301#machine-code)
writes $20 there before the link is installed.

[The common binder](trainer/3c_fortran.asm#L134) pops the first word
into pointer seven and the next into five. Advance five twice and store
seven through five, high byte first. At this point both versions have
the same formal address. Compare the [write through A](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=bridge-sub-name&step=226417#machine-code)
with [the write to the copy](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=bridge-sub-value&step=233352#machine-code).
The assignment produces three in both cases.

## What КОД promises

Reverse the direction in **bridge-af-real**.

```
BEGIN
REAL PROCEDURE P(X);VALUE X;REAL X;КОД;REAL A;
A:=P(2.);
ВЫВОД(A)
END$
FUNCTION P(X)
P=X+1.
RETURN
END$
```

The output is `A=3.00000`. The [1965 Russian text of ALGOL 60,
§5.4.6](https://djvu.online/file/NtgxQ2ll3OMhg) and the [Revised
Report, §5.4.6](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=35)
allow a body written outside ALGOL and leave the convention to the
implementation. The following details come from this ROM.

1. The [trial at $170C](trainer/17_algol_tables.asm#L17) tries the
   type, procedure name and parameter heading. At $1713…$1716 the
   options are `4B 4F 64 3B`. $64 is Д. The [first O](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1744&recording=bridge-af-real&step=39451#machine-code)
   is still part of the trial.
2. On the committing pass the argument $0A at $171D selects the
   declaration action. [Index one](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2E47&recording=bridge-af-real&step=72731#machine-code)
   uses the byte $11 at $2E4A and continues through $2F11. The
   grammar then matches the word again at $1725…$1727. This time
   [the Д](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1744&recording=bridge-af-real&step=73154#machine-code) belongs to a
   declaration whose body is still outstanding. A later unsuccessful
   trial can read the same grammar offsets. Check the return path.
3. At the unit boundary $16C8 tries SUBROUTINE, $16CE tries
   FUNCTION and $16D4 starts the other heading route. Here the
   FORTRAN function supplies the definition. In **bridge-af-deck**
   a separate ALGOL procedure does the same job. In the opposite
   direction [the call at $16D8](trainer/16_startup.asm#L276)
   reads the name, then the grammar enters the body via $1807.
4. The [binding test](trainer/28_execution.asm#L2472) checks B8.
   With an inferred name, as in [bridge-fa-value](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3148&recording=bridge-fa-value&step=132432#machine-code),
   $80 goes straight to $3150. The explicit declaration in
   [bridge-fa-explicit](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=314C&recording=bridge-fa-explicit&step=139395#machine-code)
   leaves B8 zero. Control $D1 has bit six set, so $314E steps over
   the two-byte external link. The КОД version follows the same
   [explicit path](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=314C&recording=bridge-af-real&step=202776#machine-code).
   The zero-bit exit to 0052 still needs separate evidence.

For the variable experiment, use an untyped `PROCEDURE P(X)`, set
A to two and call `P(A)`. The two ALGOL headings can disagree.
The table shows A **after** the separate unit assigns three to X.

| First heading | Separate ALGOL definition | Recording | A |
|---|---|---|---|
| no VALUE | no VALUE | **bridge-af-nolink** | 3 |
| VALUE X | no VALUE | [bridge-af-byval](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B9A&recording=bridge-af-byval&step=289863#machine-code) | 3 |
| no VALUE | VALUE X | **bridge-arg-nolink** | 2 |
| VALUE X | VALUE X | [bridge-arg-byval](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B9A&recording=bridge-arg-byval&step=296731#machine-code) | 2 |

The control used at execution comes from the **definition** in these
examples. The first heading still affects argument checking. A
literal with no VALUE list in **bridge-af-literal** gives 0073 for X.
With a separate FORTRAN SUBROUTINE both **bridge-af-call** and
**bridge-af-copy** change A. In the latter the first heading specifies
VALUE. At [the actual call](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3B9A&recording=bridge-af-copy&step=287887#machine-code)
$90 still selects the caller’s address.

## A Boolean link without a tape error

Compare [the altered EXTERNAL record](trainer-record-fields.md#an-external-result-that-lands-a-page-early)
with **bridge-code-bool**. Here both ALGOL headings say BOOLEAN and
the first one says КОД. The original, intact translation supplies
control $E1. Bit six specifies an external reference, bit five a
Boolean and the low digit one parameter. Bit four is clear.

During the declaration scan, the procedure result has control $21.
[Bit five at $2F29](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2F29&recording=bridge-code-bool&step=301422#machine-code)
skips the extra pair through $2F11. Compare the unused definitions in
**bridge-fa-real** and **bridge-fa-boolean**. The first takes $2F2B
with $11. Both main units print one, so the display alone would miss
this distinction.

When the execution scan reads $E1, $365B first selects the external
path. [The next bit test](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3665&recording=bridge-code-bool&step=303446#machine-code)
enters [the indirect operand path](trainer/32_expressions.asm#L1150).
$3667 supplies selector $42 to the pointer helper. The definition
returns its Boolean argument. TRUE selects the arm assigning one
and FALSE in **bridge-code-false** selects two. **bridge-code-ref**
uses a Boolean variable and **bridge-code-constant** ignores the
argument. This resolves the intact-input question for $3667. The
$F1 value produced by changing a real record is a separate case.

## Where a rejected heading stops

| Change | First useful distinction | Result |
|---|---|---|
| **bridge-af-code** types Latin D | $44 fails the $64 option | 0050 for KOD |
| **bridge-af-late** puts REAL A before the heading | The declaration no longer completes the initial КОД route | 0050 for КОД |
| **bridge-af-unbound** ends the main unit with two dollars | P is still unresolved at $2F0B | 0074 for P |
| **bridge-sub-real** follows CALL with a typed procedure | Class four disagrees with five at $2A7A | 0060 for P |
| **bridge-sub-change** assigns to a name parameter in a typed procedure | Argument $07 fails the high-digit comparison | 4304 for X |

The last number is an octal position. [The lookup](trainer/28_execution.asm#L2193)
can leave $10 at $3F. Descriptor $B8 selects the last entry of the
[grammar action table](trainer/28_execution.asm#L549). It increments
ACC once before dispatching through $2CEB. The [attribute comparison](trainer/28_execution.asm#L1801)
uses the low digit of $07 to select $38 + 7. At
[step 202022](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2EEA&recording=bridge-sub-change&step=202022#machine-code)
the selected byte is $10. Its high digit differs from zero. $35 is
zero too, so $2EF3 falls through to the position report. The cursor
$08C4 corresponds to grammar argument $1EC4 and prints as 4304.
**bridge-sub-local** adds VALUE and completes the assignment.

## Verify the calls

The [input records](trainer-replays.json) include the keys, source
and expected displays. The [unit guides](../tools/trainer_units.py)
check the two stack words, both bytes of the link and the affected
addresses. The [grammar reader](../tools/grammar-algorithms.mjs)
checks both returns for each page. The [parameter tests](../tools/parameter-algorithms.mjs)
predict the passing mode and high-digit test from RAM before execution.
Run `make firmware-reader RESTORED=1` to rebuild the recordings.
For the earlier checks on the two names, see [declarations and
delimiters](trainer-delimiters.md).
