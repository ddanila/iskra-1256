# Which address does the trainer actually use?

A formal parameter starts with a link to the block that declares it.
In a normal call, the argument binding replaces that link. In one
ALGOL example the body runs **before** the replacement. The number
reader then loads the beginning of a block as if it were a REAL.

Open [the trainer at $3C96](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=3C96#machine-code).
Under **Follow execution**, compare **formal-inner** and
**formal-evaluate** at **Link in the formal**. Both store $00B8.
In the first recording follow **Read the block header**. In the
second, look for **Replace the link** and **Read the actual**.
The [recorded inputs](trainer-replays.json) include the keys to
press after translation. Addresses and stored bytes are hexadecimal.
Diagnostics are octal.

## Where $00A9 comes from

In [the first example](trainer-calls.md#a-function-name-passed-by-value)
the outer block starts at $00A8. Move the declarations and call into
an inner block to obtain **formal-inner**.

```text
BEGIN
REAL A;
BEGIN REAL PROCEDURE F;F:=3;PROCEDURE P(T);VALUE T;REAL T;A:=T;P(F) END;
ВЫВОД(A)
END
```

Follow these changes to RAM, with the pointer numbers from
[memory.inc](trainer/memory.inc). A pointer occupies two bytes,
high first, starting at $66 plus twice its number.

1. [Open a block](trainer/28_execution.asm#L1028). $2C02 saves and
   clears the preceding code. $2C0A appends $8B through pointer nine.
   At $2C0E the selector $9D copies nine to thirteen. In the outer
   block nine has just advanced to $00A9. In the inner block it is
   $00B8. $2C10 appends this very address at that position. The
   reader can check both writes at $223F.
2. [Declare T](trainer/28_execution.asm#L2008). $3004 and $3006 each
   add $40 to ACC. $3008 adds the old control and $300A stores the
   result. At [$30A0](trainer/28_execution.asm#L2142)
   the new name uses class $0F, so the tag is $8F. Write $8F and
   $80 at $00E2 and $00E3. ACC returns zero. Slot $3010 selects
   [$2C14](trainer/28_execution.asm#L1042) to append the current
   block address at $00E4 and $00E5. The record now reads
   `8F 80 00 B8`.
3. `VALUE T` clears the top control bit. `REAL T` installs class
   two and control $10 through $31DE and $31E6. The record becomes
   `82 10 00 B8`. Its last two bytes have not changed. Closing the
   scope [restores thirteen](trainer/28_execution.asm#L1537) from
   pointer four. The copy in the record survives.
4. [Enter the block](trainer/32_expressions.asm#L1182). $3694 appends
   the stack address at pointer three. $3698 replaces the word that
   referred to itself with the advanced pointer three, here $011C.
   The bytes at $00B8 now begin `01 1C A2 E1`. Ordinary scalar
   declarations receive [addresses of new slots](trainer/32_expressions.asm#L276)
   through $365F. T is still waiting for its argument.
5. In `P(F)`, $3BCB recognizes class four. $3BDC retreats the stack,
   sets the evaluation flag and clears the name flag. $3BE3 goes to
   $353A with pointer four at $00E3, the control byte of **T**. The
   result address saved from pointer seven is $011C, belonging to
   **F**. Adding five to four leaves $00E8. From there
   [the declaration scan](trainer/28_execution.asm#L703) reaches
   $80 at $00F0, the entry for **P**.
6. `A:=T` follows the pair at $00E4 through $321C and $2964.
   Pointer seven becomes $00B8. $3E9A reads $01 there. The copy
   into A starts at $0116. On return [class four](trainer/32_expressions.asm#L2128)
   still requests the result of F. The first pair at $011C is $FF,
   so $32DC reports 0102.

Change only the last argument to `(F)` in **formal-evaluate**.
F now runs at $00CA, writes three and returns. Its evaluated value
occupies $0126. At [the binding](trainer/3c_fortran.asm#L132)
pointer seven takes $0126 and five takes $00E2 from the stack.
$3CA0 adds two to five. $3CA4 writes `01 26` at $00E4 through
selector $75. The same load in P now reads $30 as the first pair.
The display says `A=3.00000`.

The [Revised ALGOL 60 Report, §4.7.3.1](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=28)
places assignment of value parameters before the procedure body.
[Section 4.7.5.4](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=29)
specifically allows the name of a parameterless procedure producing
a value as a complete expression. That gives a reason to compare
these spellings. Whether the trainer intended a different rule
remains open.

### Move the block or move a name

Predict the link by locating the block marker before examining the
first number read. Adding a local variable moves the stored workspace
address without moving the link.

| Recording | Change | T reads from | Bytes read |
|---|---|---|---|
| **nullary-number** | Outer block | $00A9 | `01 0E A2 E1` |
| **formal-shift** | B before A | $00A9 | `01 16 A2 E1` |
| **formal-inner** | F and P in the inner block | $00B8 | `01 1C A2 E1` |
| **formal-local** | Z inside that block | $00B8 | `01 24 A2 E1` |
| **formal-outer** | Z outside it | $00C0 | `01 28 A2 E1` |
| **formal-after-store** | Assign seven before the block | $00B7 | `01 22 A2 00` |
| **formal-nested** | One more enclosing block | $00C6 | `01 32 A2 E1` |

The order of arguments supplies a separate control. **formal-first**
passes `P(4,F)` and uses the first argument. The four has already
been stored at $0128, but the pair in U still names $00A9.
**formal-second** uses the other argument and reaches the same
header. In **formal-first-group** and **formal-group** both pairs
are installed before P runs. The bindings come off the stack last
argument first. The respective results are four and three.

## What DISPLAY resumes after 0102

The handler clears the group. The caller waits before storing it.
**inspect-inner** continues **formal-inner** with one more DISPLAY.
State two resumes the execution cursor at $0108, the $D4 for END.
The following sequence explains the second entry to P.

| Step | Event |
|---|---|
| 256,758 | $290A reads the next execution byte through pointer two. |
| 257,399 | The dispatch at $39B7 selects slot $39C2. The top four stack bytes are `01 25 00 E2`. |
| 257,400 | $3C96 installs the address of the cleared argument, $0125, in T. |
| 257,656 | The precedence table at $3928 gives zero for the $28 marker. Execution then resumes at the following byte. |
| 257,716 | $290E stores $3B, the semicolon following the inner END. |
| 257,778 | The next stacked selector is $05. The table at $3905 returns one. The subtraction at $3958 gives zero with full carry. |
| 257,784 | Slot $39AB sends $05 to [the body search](trainer/32_expressions.asm#L2208). |
| 257,818 | $3A61 starts at $00E6, just beyond T’s four-byte record. |
| 258,231 | $3A63 copies $00F0 to pointer two. This time P reads the cleared argument and writes zero to A. |

**inspect-separated** retains the semicolon after `P(F)`.
**inspect-block** puts only the call in the inner block. Both print
zero after the second entry. With the call at the outer level,
**inspect-shift** prints the bytes copied from the header before
the binding. The byte after the final END is $24. It stops execution
before $05 can start another scan. **inspect-final** omits the output
statement and still binds the argument before stopping.

In **inspect-action**, put an output statement *inside* the inner
block after the call. Reading A for output leaves pointer four at
$00B3. When the semicolon brings back $05, the scanner now reads
`01 1C 3B 21 8B` and stops at $00B7. That is the **block** entry.
A fresh F result slot starts at $0131, fifteen bytes after $0122.
The two additional DISPLAY presses show `A=-0.0122:2E-30` and
`A=0.0`, each followed by a fresh 0102. In **inspect-change** a
new assignment supplies seven before each inner output. Grouping
the argument in **formal-action-group** gives three on both sides
of the inner END.

Change the last name read to a local. The [Z and W comparison](trainer-cursors.md#why-printing-w-changes-a-call)
follows the same saved selector until the new storage address
itself becomes a declaration tag.

## What survives a conversion error?

In D-RUN let R be 1000.0, S be 100.0 and P an INTEGER procedure with
a REAL argument T and the body `P:=T`. Compare **add-before** with
**add-restore** at [the type test](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=33DA#machine-code).
Both produce 1001. Changing the left operand from `1` to `1.0` adds
another 0104 and requires another DISPLAY.

The first 0104 happens inside P. Reading T [unpacks its control
byte](trainer/28_execution.asm#L1277), leaving $10 in $3D. At $3F99
the INTEGER destination sees the bit and $3F9B clears it before
calling П10. [The digit count](trainer/06_arithmetic.asm#L1038) at
$0925 changes from $60 to $5F. Its **low nibble** borrows. $0926
therefore falls through to $0928 and the diagnostic. $08EE returns,
the header $03 reaches P’s result, and $3A21 reads it back.
Unpacking the INTEGER result clears $3D again. The keyboard poll
comes after that read.

[The type merge](trainer/32_expressions.asm#L446) uses two sources.
The right operand leaves $3D. The left operand’s flags come back
from the stack through $21C5 into $44. For the additions here the
two subtract-one tests give the following rule.

```text
if pending_real is zero
    pending_real ← control_flags AND $10
    if pending_real is still zero
        compare (B2 AND $3F) with precision_digits
        report 0104 on full carry
```

| Recording | Expression assigned to I | Source of $3D on assignment | Where 0104 appears |
|---|---|---|---|
| **add-before** | `1+P(R)` | Both clear | P |
| **add-restore** | `1.0+P(R)` | $33E3 restores $10 from the left | P and I |
| **add-one** | `P(R)+1` | $37DE clears it for the literal | P |
| **add-real** | `P(R)+1.0` | $129B sets it on the right, $33DD keeps it | P and I |
| **add-bridge** | `P(R)+S+P(S)` | The first addition keeps S’s bit. The second restores it | First P and I |
| **add-triple** | `P(R)+P(R)-P(R)` | All three results are integer | Each P |
| **recover-sum-integer** | `P(R)+P(R)` | Both results are integer | Both calls, then I skips conversion |

**add-safe-real** takes the conversion route for both P and I.
Exponent two leaves $60 at $0926. **add-million** ends with exponent
six and $5C. Neither borrows in the final low nibble. A larger value
can therefore avoid this particular 0104. To check the actual operands
after an error, compare **recover-right** with **recover-left**. Both
orders give 1100. **recover-difference** gives 900.

## Which header belongs to X(2)?

Use `COMMON X(2)=2*3.` followed by `A=X(2)`. There are three
separate decisions to inspect.

* [Reserve the slots](trainer/3d_translator.asm#L736). $3FC5 copies
  pointer fourteen to three. While three is below nine, $3300 sets
  the leading pair to $FF. [The copy](trainer/3d_translator.asm#L487)
  includes the header in B2. RUN appends four bytes and then skips
  three more. D-RUN appends seven. Both reach the next numeric slot
  seven bytes later.
* [Initialize the elements](trainer-declarations.md#a-header-lands-on-a-bound).
  The repeat path advances four bytes in RUN, seven in D-RUN.
  `3.,5.` instead of `2*3.` changes the values but uses the same
  precision-dependent stride.
* [Read the array](trainer-storage.md#when-the-overwritten-bytes-are-bounds).
  The subscript check reads the bounds first. For this COMMON array
  the element step is seven at either precision.

In **common-long** D-RUN writes the second three at $00FB, exactly
where the lower bound was one. Both subscripts are now less than
three. $34C4 finds a negative difference and reports 0105.
**common-scale** puts `3.E16` there. Now the exponent comparison
at $33F1 reaches 0104 before the sign test.

### A separate unit moves the bounds

Append a subroutine containing only RETURN and END. It need never be
called. In **common-pad** and **common-align** the extra unit puts
the first bound at $0121, past the two slots starting at $010C and
$0113. Compare the same program in RUN and D-RUN.

| Event | RUN | D-RUN |
|---|---|---|
| $2E40 last [name tag](trainer/28_execution.asm#L1562) copied into B2 | $21 | $21 |
| Reserve X(2) | $FF at $0113, $21 at $0116 | $FF at $0113, $21 at $0119 |
| First initializer | $010C–010F | $010C–0112 |
| Second initializer | $0110–0113 | $0113–0119 |
| Read X(2) | First pair $00, old header $21 | First pair $30, new header $00 |
| Output | `0.000000E+34` | `0.300000E+01` |

The last byte of the RUN copy erases the **marker** at $0113.
That suppresses 0102, yet the header at $0116 still comes from
the last declaration tag. Its exponent is 33. The output format
moves the decimal point one more place. **common-once** stops
after one initializer, leaves the marker intact and reports 0102.
**common-pad-scale** leaves $10 at $0113 and prints `0.100000E+34`.

In **common-sub-five** the other unit also declares X. The last tag
is now $80, and the partial copy leaves a signed zero on output.
With D-RUN, **common-sub-align** reads five. **common-sub-call**
also invokes the other unit. After RETURN the main program reads
three. These are observations about the trainer’s layout. They do
not require a particular FORTRAN implementation on another machine.

## A missing name prints PR

Keep the parameterless function F and add a second formal U. In
**formal-eval-first** the call is `P((F),4)`. The body uses T and
gets three. **formal-eval-next** reads U and gets four. Removing
the parentheses around F can leave the pending argument scan at
address zero. [A bounded check](../tools/argument_scans.py)
compares RAM and the events in successive 87-instruction cycles
after `P(F,4)` and `P(F,F)`. These runs stay outside the audit.
Follow [the stack words](trainer-cursors.md#where-the-extra-returns-come-from)
to see which case uses a saved grammar position as a declaration.

Now try `P(F,A)`, where A is an unassigned scalar. The
[token-tail-pr input](../tools/token_tail.py) uses a PROCEDURE
contact immediately before each of the names F and P. The omitted
spaces change the address saved by the translator. They do not
introduce a new keyword.

1. At step 91,138 the write at $223F saves $DF at $0E1E. This is
   the **low byte of an address** in the reference list. The call
   chain includes $30A5, $29F5 and $2254.
2. As in **formal-inner**, the bare F takes $3BDC. $353C and $353E
   save its result address and control. For the next actual,
   $3B8C and $2AB2 pop an address just beyond that control. Here
   pointer six becomes $012A. The class check at
   [$2A7A](trainer/28_execution.asm#L668) selects $2A7F. The
   error number is $30, octal 0060.
3. $0DB7 calls [the name printer](trainer/20_pointers.asm#L351).
   It copies six to fifteen, scans backward and finds $10 at $0129.
   This control byte cannot end a spelling. $2118 advances fifteen
   to $012A. The start and end already agree.
4. The test at $2122 follows the first read and output. The cursor
   must therefore traverse all 65,536 addresses before the comparison
   succeeds again. This is a property of the 16-bit cursor on the
   4 KiB model. Most of the addresses have no installed RAM.
5. [Character output](trainer/20_pointers.asm#L844) encounters $DF
   at $0E1E. [The expansion](trainer/0c_console.asm#L255) uses
   [length two](trainer/0a_tables.asm#L159) and
   [offset $9C](trainer/0a_tables.asm#L232). P and R go to device five.
   By the time the keyboard waits, these characters have scrolled away.

The [audit walkthrough](../docs/firmware-audit.md#how-the-trainer-prints-pr)
gives the exact reads, controls for $FD–FF and the reproduction commands.
The observation establishes a PR expansion. It leaves the intended
keyboard or diagnostic use of PR open.

## Check the predictions

Run `make firmware-reader RESTORED=1` to rebuild the recordings.
[The stops](../tools/trainer_links.py) check the order of the key
events. [The reader checks](../tools/link-algorithms.mjs) use the
registers, stack and memory **on entry** to predict the selected
table slot, branch, writes and normal or error exit. The long name
walks use the full audit, with separate windows for individual bus
cycles. Run `python3 -m tools.argument_scans` for the bounded scans.
