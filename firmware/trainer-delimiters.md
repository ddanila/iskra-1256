# The two checks on a parameter

A program can pass the checks on the name in a procedure heading
and fail on the same name at the call. To see the difference, start
with **clash-formal** and **clash-value**. Both set A to two and
call `P(A)`, where P assigns three to X. Only the version with
`VALUE X` leaves A at two. [Follow the addresses across a unit
boundary](trainer-units.md) for a second example.

## What changes in the heading

[VALUE](trainer/28_execution.asm#L2580) tests control bit seven.
A new formal has it set. $31C8 clears it and $31E6 writes the
control back through pointer four. The [second X](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=31C6&recording=clash-double-value&step=48079#machine-code)
in `VALUE X,X` therefore finds that bit clear. $31C6 branches
to $3132 and the accumulated bias of two plus $2A produces 0054.
The procedure’s own name also fails this test. An outer variable
instead reaches $3049, giving 0051.

[Specifying the type](trainer/28_execution.asm#L2592) uses a different
test. Increment $4E **before** checking the class. Add one to the
untouched class $0F. The low digit carries and $31D3 falls through.
The new tag at pointer six combines the high digit with the type.
The next specification of a scalar now encounters class two.
[REAL followed by INTEGER](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=31D3&recording=clash-change-type&step=54141#machine-code)
and repeating X in one REAL list therefore both give 0054. The
counter has already changed when the test fails. The
[Revised ALGOL 60 Report, §5.4.5](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=35)
also restricts multiple specifications of a formal and requires a
specification for a value parameter.

## A word instead of a comma

**sep-unequal** uses two different words between parameters.

```
BEGIN
REAL A;PROCEDURE P(X)LEFT:(Y);VALUE X,Y;REAL X,Y;A:=X+Y;
P(1)RIGHT:(2);
ВЫВОД(A)
END
```

It prints three. [ALGOL 60 §4.7.7](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=30)
allows different delimiters in the declaration and the call.
**sep-comma**, **sep-formal**, **sep-actual**, **sep-both** and
**sep-spaced** agree on the result. Inspect the records read at
[the first colon](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=183A&recording=sep-unequal&step=40823#machine-code)
and [the second colon](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=183A&recording=sep-unequal&step=193125#machine-code).

* [The trial](trainer/17_algol_tables.asm#L257) first checks for a
  closing parenthesis and one letter through $1F16. An AND token
  or a colon in place of the first letter makes the trial fail.
  **sep-word** and **sep-blank** report the cursor $0218 as 1030.
* [The full path](trainer/17_algol_tables.asm#L262) reads the closing
  parenthesis again. It requires a letter, repeats the letter rule and
  then expects `:(`. A digit or an opening parenthesis where the
  colon belongs gives 1122, the cursor $0252 in **sep-digit** and
  **sep-missing**.
* [Action $A5](trainer/17_algol_tables.asm#L271) patches the translated
  text. The sharing of pointer four between this action and the formal
  scan explains why a successful parse can still give the wrong tag.

## A name after the word

Compare **sep-copy**, **sep-naked** and **sep-expr**. All three use
the same heading `P(X)T:(Y)` with `VALUE X,Y`. Set V to one and
W to two. Stop on the closing parenthesis in the second row.

| Call | Start of the second scan | First accepted tag | Check of the second actual |
|---|---|---|---|
| `P(V,W)` | $00D2 | $82 at $00DA for Y | Class two agrees with two |
| `P(V)R:(W)` | $0116 | $85 at $0FFE on the stack | Class two disagrees with five |
| `P(V)R:(W+0)` | $0116 | $85 at $0FFE on the stack | Only the Boolean check runs |

1. [The forward patch](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2C2C&recording=sep-naked&step=258162#machine-code)
   copies pointer nine into ten. It pops $0112 into four. The
   [patch writer](trainer/28_execution.asm#L1101) writes $17 at $0112
   and $01 at $0113. It leaves four at $0113, the high byte of the
   little-endian address $0117.
2. [The advance](trainer/1d_selectors.asm#L545) adds three.
   [The tag search](trainer/28_execution.asm#L1384) now starts at
   [the opening parenthesis](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=sep-naked&step=258920#machine-code)
   in the translated call. It looks for a byte in $80…$8F, skipping
   $8E and two following bytes. It has no end-of-heading test.
   [Step 400270](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=sep-naked&step=400270#machine-code)
   supplies $85. The next byte is zero.
3. [The saved-formal check](trainer/28_execution.asm#L750) pops that
   address. At $2AE1 a bare W has $80 at $3A, so it continues to
   the class test. [The branch at $2A7A](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2A7A&recording=sep-naked&step=409802#machine-code)
   selects 0060. The earlier VALUE list cannot prevent this. Its
   absence in **sep-close** gives the same error.
4. With [W+0](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2AE1&recording=sep-expr&step=429317#machine-code) the byte at $3A
   is zero. $2AE1 skips to $2AEE and the Boolean check succeeds.
   **sep-plus**, **sep-brackets**, **sep-first** and **sep-numbers**
   take this route too. Execution subsequently scans the actual heading
   through the return to $37A8. It sees Y there and A receives three.

In the [paired recording at $2AE1](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2AE1&recording=sep-naked&step=409794&compare=sep-expr&comparePc=2AE1&compareStep=429317#machine-code)
check the two successors. Select **Reposition after the diagnostic**
and open **Program, input and terminal output** to see how the first
recording ends. The second program has already finished by that step.

This is why a correct numerical result alone cannot verify the
translation. The scan into the stack also happens with literal
arguments and different delimiter words.

## Why the screen is blank

**sep-naked** and **sep-close** end at the closing parenthesis. The
error occurs while typing. The input contains no RUN command.

At [step 409972](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0C38&recording=sep-naked&step=409972#machine-code) in **sep-naked**,
device five begins receiving `!0060 ERROR  `. The trainer then
tries to [print the name](trainer/20_pointers.asm#L352) preceding
the tag. $0FFD holds zero. The backward search finds no spelling,
and the forward cursor is already equal to the end at $0FFE.

```
end ← pointer six
cursor ← first address after the nonletter
repeat
    emit_name_character(read(cursor))
    cursor ← (cursor + 1) modulo 65536
until cursor = end
```

The test comes **after** the output. The [first read](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=sep-naked&step=410921#machine-code)
supplies $85, emitted as $05. The scan passes through uninstalled
addresses, wraps, reads the working registers and finally reads
[$0FFD again](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=sep-naked&step=8937009#machine-code).
It has emitted from every address. The number of console bytes differs
from the number of source bytes because the output routine can expand a
token. The [same loop over a different record](trainer-operands.md)
also occurs without a spelled delimiter.

The scan sends [$0E](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0C38&recording=sep-naked&step=8933305#machine-code)
to select 32 columns and [$03](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0C38&recording=sep-naked&step=8934279#machine-code)
to clear the display. More output follows. The
[last Home](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0C38&recording=sep-naked&step=8937287#machine-code)
starts a sequence of 255 line feeds and 19 tabs. These are counts of
operations. The CRT has eight rows in this mode. Scrolling erases
what remained of the report.

## A different conflict in FORTRAN

Statement numbers share a name table. The first use of a number
already constrains a later one, even if no statement has yet
defined it. The [diagnostic entries](trainer/28_execution.asm#L2377)
add different biases before the common $2A base. The examples below
stop as soon as the editor has enough input to reject the second use.

| First use of 1 | Next use | Deciding instruction | Octal diagnostic |
|---|---|---|---|
| GO TO | define FORMAT | [$3163](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3163&recording=clash-jump-format&step=27362#machine-code) finds bit four clear | 0065 |
| GO TO | reference in WRITE | [$31EC](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=31EC&recording=clash-jump-write&step=34850#machine-code) finds bit four clear | 0065 |
| WRITE format | GO TO | [$31FC](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=31FC&recording=clash-write-jump&step=43357#machine-code) finds bit four set | 0066 |
| WRITE format | bind CONTINUE | [$3180](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3180&recording=clash-write-bind&step=41489#machine-code) finds bit four set | 0066 |
| defined CONTINUE | DO limit | [$31A8](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=31A8&recording=clash-back-loop&step=33019#machine-code) finds B8 zero | 0067 |
| pending GO TO | DO limit | [$31AC](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=31AC&recording=clash-jump-loop&step=29457#machine-code) finds bit five clear | 0071 |

For example, the first two enter at $312C, add eleven to $2A and
print $35 as 0065. The third enters one instruction earlier. The
additional one makes $36, displayed as 0066. Compare **clash-double-write**,
**clash-early-format** and **clash-double-jump**. Compatible references
can share a definition in either order. **clash-common-loop** uses
the same terminal statement for two nested DO loops. The body adds
one four times. Compare the [index controls in input and output](trainer-lists.md).

## Reproduce the distinctions

Run `make firmware-reader RESTORED=1` with the [recorded inputs](trainer-replays.json).
The [conflict guide](../tools/trainer_conflicts.py) checks the original
class and the diagnostic bias. The [delimiter guide](../tools/trainer_delimiters.py)
checks the patch, the last tag read and the actual console suffix.
The [name printer check](../tools/capacity-algorithms.mjs) follows
earlier writes during a full lap because the working cells can change
before their own turn. The [browser export](../tools/check-audit.mjs)
checks both the geometry and the final rows.
