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

At the [choice of passing mode](trainer/32_expressions.asm#L2577)
the named actual is present in both cases. Bit seven of the formal’s
control decides whether to use its address. In the first replay
$00AF holds `82 10 01 0B`. The last two bytes lead to A. In the
second replay $3BCD loads the scalar and $3BD4 arranges a private
value. [Step 229301](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=bridge-sub-value&step=229301#machine-code)
writes $20 there before the link is installed.

[The common binder](trainer/3c_fortran.asm#L142) pops the first word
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
   direction [the call at $16D8](trainer/16_startup.asm#L312)
   reads the name, then the grammar enters the body via $1807.
4. The [binding test](trainer/28_execution.asm#L2478) checks B8.
   With an inferred name, as in [bridge-fa-value](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3148&recording=bridge-fa-value&step=132432#machine-code),
   $80 goes straight to $3150. The explicit declaration in
   [bridge-fa-explicit](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=314C&recording=bridge-fa-explicit&step=139395#machine-code)
   leaves B8 zero. Control $D1 has bit six set, so $314E steps over
   the two-byte external link. The КОД version follows the same
   [explicit path](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=314C&recording=bridge-af-real&step=202776#machine-code).
   A [second definition](#when-the-same-name-already-has-a-body)
   reaches the other exit and reports 0052.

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
enters [the indirect operand path](trainer/32_expressions.asm#L1193).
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

The last number is an octal position. [The lookup](trainer/28_execution.asm#L2199)
can leave $10 at $3F. Descriptor $B8 selects the last entry of the
[grammar action table](trainer/28_execution.asm#L549). It increments
ACC once before dispatching through $2CEB. The [attribute comparison](trainer/28_execution.asm#L1801)
uses the low digit of $07 to select $38 + 7. At
[step 202022](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2EEA&recording=bridge-sub-change&step=202022#machine-code)
the selected byte is $10. Its high digit differs from zero. $35 is
zero too, so $2EF3 falls through to the position report. The cursor
$08C4 corresponds to grammar argument $1EC4 and prints as 4304.
**bridge-sub-local** adds VALUE and completes the assignment.
[Resume after FUNCTION F(X)](trainer-pause.md#a-wrong-page-inside-a-trial)
to compare the other exit at $2EF3. A one-bit fault in the saved
cursor selects a different argument while $35 still holds one.
The failed match sets $36, then a grammar return restores the page.

## When the same name already has a body

[Compare the two visits to $314C](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=314C&recording=unit-repeat&step=136953&compare=unit-repeat&comparePc=314C&compareStep=216896#machine-code).
In **unit-repeat** the main program declares `EXTERNAL F` and calls
`F(2.)`. After `END$` enter the following. Leave the last line at the
opening parenthesis.

```text
FUNCTION F(X)
F=X+1.
RETURN
END
FUNCTION F(
```

There is no dollar between the two definitions. The opening
parenthesis finishes the spelling of F. The trainer reports
`!0052 ERROR  F` before asking for the next argument name.

| What to inspect | First definition | Next definition |
|---|---|---|
| Name record at $0E04 | `21 00 AD` | `21 00 EA` |
| Control byte after the class | $D1 at $00AE | $11 at $00EB |
| B8 and bit six | B8 zero, bit set | B8 zero, bit clear |
| Exit at $314C | Step 136953 to $314E | Step 216896 to $3134 |

Follow the [first binding](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=unit-repeat&step=137196#machine-code).
$30B9 keeps tag $21 and updates both the old link at $00AF and the
word at $0E05 to $00EA. The AND with $3F leaves $11 at $315D.
The new heading receives `84 11` at $00EA. The next lookup follows
the updated word. The old $D1 can still be in memory without granting
permission to attach another body.

For **unit-forward** omit EXTERNAL. B8 takes the first binding past
$314C via $3148. The next definition still reaches the rejection at
step 209808. For [an ALGOL Boolean procedure](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=314C&recording=unit-bool&step=225491&compare=unit-bool&comparePc=314C&compareStep=309442#machine-code),
the type changes the control values to $E1 and $21. The same bit
distinguishes the two headings.

## Why adding zero can admit a literal

Try two separate functions after `EXTERNAL F,G` and `A=F(2.)`.
G computes `X+1.`. F adds one to the result of G.

| Body of F | Tag for X in F at $00F9 | Result |
|---|---|---|
| `F=G(X)+1.` | $8F at step 150137 | 0073 for X |
| `F=G(X+0.)+1.` | $82 at step 197841 | A = 4 |

Both headings bind successfully. The difference is visible
[before RUN](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=unit-pair&step=150137&compare=unit-pair-zero&comparePc=223F&compareStep=197841#machine-code).
Passing X directly leaves its class digit $F unspecified. Using X
in arithmetic takes $2EDC to $30F1 and $30FA writes a scalar tag.
The two formals are separate records. In **unit-pair-zero** the
corresponding tag for G is at $012B.

[Compare the first runtime tests](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2ACB&recording=unit-pair&step=321310&compare=unit-pair-zero&comparePc=2ACB&compareStep=337147#machine-code).
The literal 2. has no name. B6 is nonzero, allowing the exception at
$2AC8. A class digit of two gives zero after XOR, so $2ACB goes to
$2AEE. The digit $F takes $2ACD instead. The failing test belongs to
**F** even though the source change is inside the call to **G**.
The control **unit-pair-calc** evaluates `F(2.)+G(3.)` and prints eight.

Use the [definition checks](../tools/trainer_definitions.py) to follow
both name records, the last store of the tag, and the branch that
uses it. Compare [passing a name and a value](trainer-delimiters.md)
when a formal has already been classified.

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
