# From a letter key to the execution listing

Open [the input table in DAC](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=0E6C#machine-code).
Choose **Follow execution**, then **keys-pair**. The first stops are
in П10. At **Start execution**, the same program is now a stream of
records in П9. Step through **Execute class six** and **List class six**.
The two stops use different tables to process the same letter.

The [recorded inputs and results](trainer-replays.json) start at power
on. Addresses here are hexadecimal and the digits after `!` are octal.
Pointer numbers refer to the big-endian pairs beginning at $66 in page
zero. A record in the program can put the low byte first.

## What makes two names the same?

The [007-30 manual](https://djvu.online/file/7erjlkQ0PFdIe), §6.2.10
and appendix 1, describes the register selection and the execution 3
keyboard. The [input encoder](../tools/trainer.py) keeps the shift bit
in the contact. [read_keyboard_map](trainer/0d_editor.asm#L267) indexes
page $0E with the whole byte. The results below come from the ROM and the
recordings.

| Recording | Key | Contact | Result | Byte sent to the CRT |
|---|---|---|---|---|
| keys-pair | Й | $2C | $6A | $EA |
| keys-single | J | $AC | $4A | $4A |
| keys-pair | У | $2E | $75 | $F5 |
| keys-conflict | Х (Cyrillic) | $36 | $58 | $58 |
| keys-conflict | X (Latin) | $C7 | $58 | $58 |
| keys-hard | Ъ | $20 | $5F | $5F |

**keys-conflict** declares Latin X. In `X:=1;Х:=2;A:=X` the second
assignment uses Cyrillic Х. Both names resolve to $00E1. The leading
digit pair changes from $10 to $20. The next assignment copies $20
into A at $00DD and the program prints 2. Compare **keys-latin** at
**Same storage**. There is no separate alphabet test to change in the
name search for this case. The distinction has already been lost at the
keyboard lookup.

In **keys-single** Й and J use the same physical key with different
shift bits. The two values go to $00E7 and $00EB. Reading Й gives 1.
The difference survives both translation and execution.

The [П7 row at $022C](p7/02_keyboard.asm#L17) and the [trainer row at
$0E2C](trainer/0d_editor.asm#L256) have the same ordering. Compare
[П7 key_lookup](p7/02_keyboard.asm#L96) with П10 $0E6C. П7 stores
$EA and $F5 directly for Й and У. The trainer uses seven-bit codes.
On output [П10 $0C2B](trainer/0c_console.asm#L69) subtracts B0 from
$5F. A borrow causes the addition of $80 before command 9 to device 5.
This explains the difference between **Pass Й to П10** in **keys-pair**
and **Display Й** in **keys-quoted**. **keys-format** supplies the
same text through a FORTRAN Hollerith field.

At exactly $5F the subtraction does not borrow. In **keys-hard** the
ASCII transcript shows an underscore. The [БОСГИ character
generator](../docs/bosgi.md) has Ъ at that position. The letter tests
at $1F16 accept $41–5A and $60–7E. Being printable inside quotes does
not put $5F in either range.

## Where a name ends

Compare **length-name-x** and **length-digit** at **Sixteenth
character**. Both counter values change from $0F to $10. Only the
low digit carries. [count_name_character](trainer/23_workspace.asm#L595)
tests W1, so changing a byte-overflow test would miss this limit.

The starting point is the [name rule](trainer/1d_selectors.asm#L344).
Action $0E clears $43. The first letter passes through the I–N test or
the general letter rule, and action $0F at $1ECC counts it. The repeated
part uses distinct copies of action $0F after a digit and after a letter.
The [statement-number rule](trainer/1d_selectors.asm#L396) starts with
1–9 and accepts 0–9 thereafter. It shares the counter.

| Last accepted category before the count fails | Action | Pointer one | Printed number |
|---|---|---|---|
| Digit in an identifier | $1ED1 | $08D1 | 4321 |
| Letter in an identifier | $1ED5 | $08D5 | 4325 |
| Digit in a FORTRAN statement number | $1F0C | $090C | 4414 |

Read **Grammar address** in each recording. The subtraction of the
grammar base $1600 converts a ROM address to the two-byte position.
[П9 $26A6](trainer/23_workspace.asm#L1050) calls $213F, which switches
banks. [П10 $0D7B](trainer/0d_editor.asm#L126) takes the low byte for
BA and saves the high byte in editor_control. The diagnostic prints
this offset in octal. A change to the shared counter affects all these
rules. A change to one letter interval belongs in the grammar instead.

**length-print-mixed** successfully uses a fifteen-letter Cyrillic
name. **length-fifteen** uses X followed by fourteen digits in FORTRAN.
**length-label** takes a GO TO to a fifteen-digit statement number.

### Why the diagnostic can wait for another key

In **length-goto-x** the first failed count has $35 = 0 and $37 = 1.
The depth test at $26A4 goes to $26AA and sets the grammar flag through
$250C. The editor then reads the semicolon. On the next failure both
low digits are zero and the reporter still points at $08D5. The error
names X. **length-goto-digit** also retries the count but reaches $08D1
a second time before any further key. Its diagnostic names 5.

The same distinction occurs with a FORTRAN statement number.
**length-statement** reads the A that follows the digits before
reporting 6. **length-branch** reports 6 as soon as the last digit of
the GO TO target arrives. The stops at $24F3 and $26A4 separate the
failed match from the decision to print a diagnostic.

## A return across a stack page

The grammar runs its own stack in RAM. The return at
[$23CA](trainer/23_workspace.asm#L262) is separate from the machine
instruction RET. When mode is active, it compares pointer zero with the
saved stack at $8C. The high-byte test subtracts the saved byte and then
subtracts one. Only a zero difference borrows on the second subtraction.
Equal pages need another comparison. Different pages can immediately
pop the two-byte return cursor into pointer one.

In **nest-self-28**, A starts at 1. The expression nests `A+(...)`
around 1 twenty-eight times. At **Different pages**, the stack is $0EFD
and the saved position is $0F05. $0E − $0F wraps to $FF, then $FF − 1
gives $FE. W2 is set. $23D6 skips the low-byte comparison, $23EA pops
the cursor and $23EC resumes the grammar. The program later prints 29.
In **nest-self-27**, $0F05 and $0F0D differ by the same amount, but
only $23DF can distinguish them. The program prints 28.

Try **nest-fortran-29**, **nest-element-16**, **nest-function-19** and
**nest-bracket-37**. In each pair, the shorter input uses one fewer
level. A subscript needs different grammar records from a parenthesized
literal. Even **nest-element-15** compares addresses in page $0E, but
at that point both addresses have moved there. These pairs isolate the page comparison.
The programs still run and give the expected answers.

## Why a mixed assignment fails at the second sign

Use the same declarations for both tests, with A REAL and B BOOLEAN.
Type `A:=B:=` in **types-mixed**, then reverse the destinations in
**types-reverse**. The second assignment sign is enough to get
`!1571 ERROR` in either case. The position $0379 points to [grammar
action $0D at $1979](trainer/17_algol_tables.asm#L488). Execution has
not started.

[save_expression_class](trainer/23_workspace.asm#L585) pushes the class
at $3C and then the marker at $3B. It clears the marker for the next
destination. A Boolean name gives $20 at $3C. In that case $2DEA sets
the marker to $80. At [check_assignment_class](trainer/23_workspace.asm#L534)
both paths consume two stack bytes.

| Input | Current marker and class | Saved marker and class | Decision |
|---|---|---|---|
| A:=B:= | $80 $20 | $00 $00 | $24C2 sees a nonzero class difference and falls through |
| B:=A:= | $00 $00 | $80 $20 | $24D1 sees the old marker. $24D6 sees a borrow on $00 − 1 |
| B:=C:= | $80 $20 | $80 $20 | Matching classes set W1 at $24C0 |
| A:=I:= | $00 $00 | $00 $00 | The old marker is zero. $24D1 accepts |

**types-pair** stores TRUE twice. **types-numeric** stores in I before
A and prints their sum. Compare [the assignment stack at
execution](trainer-calls.md#when-is-a-destination-chosen). In
**types-to-bool**, the same action at $19C0 checks a completed expression
and reports 1700 for `B:=1;`. **types-to-real** instead rejects TRUE
at a grammar return, with position $0430 or 2060 in octal.

[Save B:=1 before the semicolon](trainer-pause.md#where-the-semicolon-gets-its-class).
With an intact tape, $24D6 still rejects the assignment. Changing
one bit of the saved expression class takes the other exit. The
class is now nonzero with a clear expression marker. Compare $20
and $01 to see why only W2 matters. At execution the previous
Boolean in $42 determines what goes into B.

## Three ways to handle a comment

Open [the COMMENT record](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=36C1#machine-code).
Compare **debug-comment**, **skip-comment** and **trace-comment**.
All three run this source.

```text
BEGIN
REAL A;
COMMENT A;A:=1;
ВЫВОД(A)
END
```

[read_comment_end](trainer/32_expressions.asm#L1249) receives pointer
two just after $8E. The records in this example are laid out as follows.

| Address | Bytes | Read as |
|---|---|---|
| $00B8 | 8E | Class eight, selector E at $360D |
| $00B9 | BD 00 | Low byte first. Put $00BD in pointer four |
| $00BB | 20 41 | Space and A. Pointer two now addresses the space |
| $00BD | 3B | Semicolon that follows the body |

At $36C7 the firmware subtracts two from the listing mode. RUN and TRACE
use zero and one. They copy pointer four into two and skip the body.
The last addition in the copy, $20AA, adds a byte to zero. It cannot
carry in the low digit. $36CC therefore takes the W1-clear exit to
$3651.

DEBUG uses two. It keeps pointer two at $00BB and compares pointer
four with two. The end is later, so $36D2 takes the same exit. The
class-eight record itself contributes no further text at $2949.
The next trip through [fetch_execution_code](trainer/28_execution.asm#L250)
reads the space. The following trip reads A. The ordinary listing
machinery prints both.

**debug-empty** has equal pointers at $00BA. **debug-page** has the
start at $00BB and the end at $0118. In the first case the comparison
returns one. In the second it returns $FF from the page subtraction.
Both clear W1. [A changed end word](trainer-record-fields.md#a-comment-ending-inside-its-address)
sets W1 and reaches the extra listing loop at $36D4. Even an end
on page $10 can do that. Keep this medium fault separate from the
intact keyboard examples.

In **debug-fortran** the body starts at $00AE, ends just before $00B6
and the next code is $21, the line break. Compare **skip-fortran** and
**trace-fortran** at **First byte after the body**.

To see why the comment disappears from the final screen, follow both
DISPLAY presses. In **debug-fortran** and **debug-write** the terminal
receives $03 just before `1 FORMAT( & )`. In **debug-page** it receives
$03 just before `'END'`. The [control handler](trainer/0c_console.asm#L127)
resets both coordinates. The [replay inputs](trainer-replays.json)
keep the earlier lines and the clear in `cursorOutput`. The browser
compares `output` with the cells still visible after STOP.

## Two tables for the same byte

$2919 selects the execution handler with the high digit of A0. The
interpreter saves that digit at $52 before advancing the cursor.
When the mode is DEBUG and the low digit of evaluation_flag is zero,
[$293F](trainer/28_execution.asm#L301) uses the saved digit to choose
the listing action. That distinction matters after a handler has used
A0 as a pointer offset.

| High digit | Listing action |
|---|---|
| 0, 1, 8 | Resume polling |
| 2–7, D–F | Send the byte through $2187 to П10 |
| 9 | Emit $2C, a comma |
| A, B | Strip bit seven and suppress the $22 delimiter |
| C | Index the [same character row as EDIT](trainer-editor.md#how-many-bytes-make-one-character) |

In **keys-pair**, the execution slots $2921 and $2922 for Й and У
lead to $292B. Listing slots $2947 and $2948 both select $2951.
**keys-edit** uses $27BA and $27BB instead. Both lead to $27C7 in
the reconstruction loop. The index ranges of the two execution tables
include class one. In the [bounded test with X](trainer-cursors.md#reaching-the-class-one-entry)
the interpreter reads $291C for a control byte at $00CF. A
[shifted GO TO](trainer-cursors.md#moving-the-computed-go-to)
reads the same offset for $1D. Neither control returns to a keyboard
wait. The listing slot $2942 still lacks a read.

In **debug-fields** a declaration separator $95 and the input and
output separators $96 all select [list_separator](trainer/28_execution.asm#L330).
The listing prints a comma for each. Compare **debug-array**. The
second input overwrites the first in the same array. The repeated
output is `X=3.00000 4.00000,X=3.00000 4.00000`. To change only the
printed punctuation, follow $2956. The execution dispatch at $2919
has already interpreted the field.

## Verify the predictions

Run `make firmware-reader RESTORED=1`. The [stops](../tools/trainer_debug.py)
verify the order of the key reads, decisions and transfers in the
selected programs. The [reader checks](../tools/debug-algorithms.mjs)
predict the counter carries, stack bytes, pointer comparisons and
listing targets from memory before each operation. The static checks
compare the two tables and their selectors with ROM. They add no
reads to the [audit](../docs/firmware-audit.md#source-decisions).
