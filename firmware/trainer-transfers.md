# Which jumps reach their targets?

In **enter-compound**, the trainer jumps to L and prints 3. In
**enter-block**, inserting `REAL B;` just after the inner BEGIN
makes the outer jump fail with `0076 ERROR  L`. It fails on the first
dollar sign, while the translator still has a reference to resolve.

```text
BEGIN
REAL A;
A:=1;GO TO L;BEGIN A:=2;L:A:=3;END;
ВЫВОД(A)
END
```

Open the [firmware reader](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=2A22#machine-code)
and select a recording under **Label scope** or **Loop boundaries**.
The [input decks](trainer-replays.json) include the contact that causes
each diagnostic. On entry errors the script stops there. Extra contacts
would keep editing the line and could obscure the original error.

## How the translator finds the name

[find_matching_name](trainer/28_execution.asm#L873) searches three-byte
rows backwards. The first byte is a tag. The other two give an address
in the encoded program, high byte first. The spelling ends just before
that address. The tag and the class byte at that address are different
fields. For example, a tag of $81 describes an unresolved one-byte
name. A class of seven says that the name is a label.

| Field | Role during this search |
|---|---|
| Pointer eight | End of the remaining rows, then the address of the row under test |
| Pointer ten and $43 | Start and length of the requested spelling |
| Pointers four and twelve | Moving cursors in the stored and requested spellings |
| BE and A3 | Row tag and its low nibble, the stored length |
| BB and BC | Match indication and count of loop boundaries crossed |
| $46 and $44 | Class byte and following control byte at a match |
| B8, B9, BA and $3E | Separate masks for bits seven through four of the row tag |

```text
BB ← ACC
BD ← 0
repeat
    pointer_8 ← word(pointer_8 − 3)
    tag ← byte at pointer_8
    pointer_4 ← big-endian address at pointer_8 + 1
    if tag = $80 continue
    n ← tag & 15
    if n = 0
        BD ← tag & $20
        if bit six is clear return
        BC ← byte(BC + 1)
        continue
    if n ≠ low($43) continue
    compare n bytes starting at pointer_4 − n and pointer_10
    on a mismatch continue
    unpack the tag and save the matched address in pointer_6
    read the class into $46, advance pointer_4 and read $44
    B7 ← $46 & 15
    BB ← $80
    return
```

At $2B5F, subtracting one from the length difference tests the low
nibble with W1. At $2B74 the code uses W2 for the whole byte. If the
characters match, their difference is zero and the second subtraction
borrows. Any other difference survives as a nonzero byte before that
subtraction, even when the first subtraction wrapped.

In **jump-in-two** the row at $0E07 is `81 00 B0`. The spelling at
$00AF is $32, the character 2. It matches the byte at $04BD. The tag
has length one. BC has already reached two. In **jump-out-two** BC is
zero at the binding check. The count describes intervening records in
this search. It does not record how many DO statements occur in the
whole program.

## Two times to reject a FORTRAN jump

| Recording | Change | First decisive test | Result |
|---|---|---|---|
| jump-within | Reference and label within the same DO | $2A23, BC zero | 3 |
| jump-past | Skip the loop entirely | $2A23, BC zero | 3 |
| jump-out, jump-out-two | Leave one or two loops | $2A23, BC zero | 3 |
| jump-in, jump-in-two | Target a statement inside one or two loops | $2A27, bit four clear | 0071 at 2A |
| jump-end, computed-end | Use the DO terminator as a target | $31AC, control bit five clear | 0071 at DO 3I |

The [IBM FORTRAN IV reference, p. 4-8](https://www.bitsavers.org/pdf/ibm/series1/GC34-0133-0_FORTRAN_IV_Language_Reference_Feb77.pdf#page=35)
distinguishes leaving a loop from transferring into its range, including
an extended-range exception. This gives test cases. The trainer's code
and the actual keystrokes establish the timing in the table.

In **computed-jump**, `GO TO(2,2),I` reads [the label rule](trainer/1d_selectors.asm#L92)
twice. The first call reads $07 at $1D74 on step 24,598. It reads $82
at $1D75 on step 24,625. At step 24,708 pointer one holds $07:$82.
The ten grammar pages start at $1600, so follow $1D82 in ROM. The
record at $1D7D has argument $02 and calls for a depth check. This
example ends with 0071 during translation. It tells us nothing about
the runtime choice between targets.

## ALGOL blocks and loops

The difference between a compound statement and a block is explicit
in the [Revised Report on ALGOL 60, §4.3.4](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=23).
The trainer accepts a jump from outside into the compound statement.
In **leave-block** and **leave-blocks** the reverse direction also
works. Each closing block reaches $2F79 with BB zero and passes the
reference outwards. Defining L outside then binds the reference.
Both programs skip the assignment of nine and print 2.

[restore_jump_context](trainer/32_expressions.asm#L1416) rebuilds the
runtime stack. The low nibble of $44 becomes A6. Each pass decrements
A6, pushes the low and high bytes of pointer three, then pushes $21.
**enter-two** starts with $44 = 2 and pointer three = $00F1. The
descending stack contains `21 00 F1 21 00 F1` at $0FF3…$0FF8.
The zero test at $3761 then sends pointer six to pointer two. In
**switch-compound** the same code rebuilds one level. In **goto-then**
the jump reaches the assignment of two even though `A<0` is false.
Without that jump, **if-false** prints 1.

A FOR body has another check. Follow [validate_label_crossing](trainer/28_execution.asm#L581)
with **switch-direct**. The translator finds two references to L. Both
cross a loop and have BC = 1. The direct jump has $44 = 0. AND with
$10 sets W1, so $2A27 falls through and reports 0071. After the editor
diagnostic returns, the search continues. The SWITCH entry has $44 =
$10. Now W1 is clear and the same branch binds it without a second
diagnostic.

- **switch-loop** declares the switch and runs the loop normally, giving 3.
- **switch-escape** uses the switch to enter the body, increments A once
  and jumps out to M. It prints 2. [§4.6.6 of the report](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=27)
  leaves entry into a FOR from outside undefined. Keep this result
  specific to the replay.
- **goto-for** defines L inside the body and refers back to it after
  the loop. Here the saved tag bit at $3E selects $3128. The shared
  [diagnostic sequence](trainer/28_execution.asm#L2400) adds $10 to
  the $2A base, giving $3A or octal 0072. Moving L after the loop in
  **goto-after** clears that bit and allows the program to print 3.

## How a jump changes the next listing

In [the block restore recording](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=38ED#machine-code)
choose **edit-cross**. This is **switch-escape** with EDIT and DISPLAY
after STOP. **edit-cross-before** uses the same text without RUN.
**edit-direct** removes `GO TO S[1]` and executes the FOR normally.
Both executed programs print `A=2.00000`. Compare the next listing.

| Program | Entry to L | Text after DO |
|---|---|---|
| edit-cross-before | No execution | BEGIN L:A… |
| edit-direct | First iteration | BEGIN L:A… |
| edit-cross | Through SWITCH | ARRAY :A… |

A translated block starts with $8B and a word pointing to that very
word. In **edit-direct**, the body starts at $00EA. On entry,
[save_block_context](trainer/32_expressions.asm#L1211) writes the stack
pointer $0FF3 at $012E, then replaces the link at $00EB with the new
workspace end $0130. The words are big-endian.

In **edit-cross** the extra jump shifts the corresponding addresses
by eight. At RUN the bytes at $00F1–FE are
`01 8B 00 F3 A2 20 E1 20 4C 87 11 00 F3 3A`. The jump skips the
save. Here is what [restore_block_context](trainer/32_expressions.asm#L1870)
and the following assignment do.

1. L points at $00F3 through the pair at $00FC. Reading the word at
   $00F3 still gives $00F3. This becomes pointer three. Reading backwards
   from there gives $8B then $01. The stack pointer becomes $018B.
   The low digit of $44 is one, so the stack receives a $21 frame.
2. `A:=A+1` now uses part of the program as workspace. At steps
   354,837 and 354,868 $388C appends A's address $0127 over the link.
   $355E appends $10 over $A2. Saving one and its flags replaces
   `20 E1 20 4C 87` with `10 00 00 00 10`. The label's final three
   bytes `11 00 F3` survive.
3. EDIT moves $00F5 to $0DD0. Instead of skipping $A2 as in the
   controls, it treats $10 as the start of a two-byte reference.
   Four pair reads consume `10 10 00 00 00 10 11 00`. At $0DD8 the
   remaining $F3 becomes a token. The [length](trainer/0a_tables.asm#L219)
   and [offset](trainer/0a_tables.asm#L304) select ARRAY.

The [checks](../tools/transfer-algorithms.mjs) predict both saved words
on entry and recover the stack from the two bytes preceding the link.
The [listing guide](../tools/trainer_declarations.py) compares the eight
overwritten bytes, including each old value. This accounts for this
particular listing. A different program layout can change the bytes
that the jump uses as a stack pointer.

## Formal names and comments

[find_declaration_tag](trainer/28_execution.asm#L716) advances one byte
at a time except for tags in $80…$8F. The first subtraction rejects
values below $80. Adding $70 carries for values at least $90. For
$8E the scanner moves three bytes over the COMMENT header before
scanning the text. In **comment-pair** it does so at $00C9 and
$00D0. Both skips end on a space. **plain-heading**, **comment-heading**
and **comment-pair** return the same $80 tag to $3A63 and print 6.

The [formal LABEL path](trainer-arguments.md#a-label-makes-two-bank-crossings-before-the-first-marker)
uses the length of the parameter spelling. Compare **long-formal**
with **long-label**. Calling `P(F)` with `LABEL TARGET` writes six
$A2 markers and takes five back edges at $2F95. Calling `P(TARGET)`
with `LABEL T` writes one. Both reach the assignment of four.

The same display code can have different causes. In **goto-real**,
a REAL parameter has class two and GO TO needs seven. A mismatch
at $2F7F reports 0076 while the procedure is being entered. In
**absent-label** the formal has the right class. The missing definition
of F leads to 0076 only at the end of the enclosing block.

## FORTRAN references between units

Compare [a second body for the same name](trainer-units.md#when-the-same-name-already-has-a-body)
with an unresolved reference. Inside the body, compare a jump to
RETURN after a loop with [RETURN before its end](trainer-return.md).

[match_external_signature](trainer/28_execution.asm#L2030) checks the
class, then the argument count. In **same-arity** two uses of `F(1.)`
give $44 = $11 and $4E = 1. Subtract the saved low nibble and then
one. The result is $FF and W1 is clear. $2FB8 commits the reference.
No unit defines F, so closing the deck still reports 0074.

In **other-arity** the second use is `F(1.,2.)`. Two minus one minus
one yields zero, with W1 set by the final subtraction. Falling through
adds three to $3C and reports 0077 at END, before the final dollar
sign. The comparison sees only the low four bits. Compare the
[parameter limit](trainer-storage.md#nearby-limits-in-the-translator)
before extrapolating beyond fifteen.

**formal-forward** declares EXTERNAL F in the main program. A later
function use encounters class nine. [specialize_external](trainer/28_execution.asm#L2044)
updates $00AD from $89 to $84 and $00AE from $D0 to $D1. These are
the function class and one argument. The declaration still needs a
definition. In **external-function** a FUNCTION and a SUBROUTINE
follow the main program. The function returns its input plus one.
Calling it with one from the subroutine prints 2 in the main program.

## Where does computed GO TO land?

In [index-one](trainer-replays.json), the result is 3 with I set to
one. To follow the redirection, choose **Computed GO TO** in the
[reader](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=366F#machine-code)
and start at **Mode enters the pointer sum**.

```text
PROGRAM
INTEGER I
I=1
GO TO(2,3),I
A=0.
GO TO4
2A=2.
GO TO4
3A=3.
4CONTINUE
WRITE(7,1)A
1FORMAT(E14.6)
STOP
END
```

| List | I | Address copied to pointer two | Value printed | Recordings |
|---|---|---|---:|---|
| 2,3 | 1, 2 or 0 | $00F0 | 3 | index-one, index-two, index-zero |
| 3,2 | 1 or 2 | $00E0 | 2 | index-reverse, index-reversed-two |
| 2,3,2 | 1 or 2 | $00E3 | 2 | index-tail, index-middle |
| 2,3 with REAL I | 1 | $00F0 | 3 | index-real |

The address follows the last list item in these eight decks. Here
is why the selector after the list does not choose the destination
in **index-one**.

1. At step 252,994, $290E saves $86 from $00BC in `execution_code`
   at RAM $0040. Dispatch by class six reaches
   [apply_mode_to_skip](trainer/32_expressions.asm#L1178).
2. $366F adds $80 from $38 to a zero ACC. XOR with zero, a jump
   and two calls preserve the value. At step 253,051,
   [advance_pointer_two](trainer/20_pointers.asm#L23) adds it to
   $BE. The low byte wraps to $3E. The increment at $2002 writes
   $3F and replaces the carry. The high byte stays zero.
3. Another increment reaches $0040, so $2133 reads the saved $86.
   Reading the following byte and advancing leaves $0042 in pointer
   two. At step 253,160 the same arithmetic now leads to $00C4.
   This bypasses the GO TO opcode and opening parenthesis.
4. The execution reader sees `32 00 E0 2C 33 00 F0 29`. The two
   spellings are 2 and 3. Each has a big-endian address. When the
   closing parenthesis has been read, pointer six holds $00F0 and
   pointer two points to the comma at $00CC. The copy at $3771
   replaces pointer two, finishing at step 254,312. The expression
   after the comma has yet to be read on this pass.

In **index-tail**, the final address is itself a link. The last two
bytes of the third entry are `00 C5`. Following them back to the
address of the first label yields `00 E3`. The extra three bytes in
the list moved the destination by three.

### Change just the declaration

Run `python3 -m tools.computed_goto` after building the circuit
libraries. It removes `INTEGER I` from **index-one** and **index-two**.
The low byte starts at $B9 instead of $BE. The two increments write
$3A and $3B. The [link scan](trainer/32_expressions.asm#L17) reaches
$3202 with an address of zero. It reads a zero low byte at $0001 and
then a zero high byte at $0000. That value is below $20, so $3212
takes the repeat path and $323D returns to $3202.

After steps 245,064 and 245,066 respectively, three more passes of
87 instructions match in each deck. The checker compares both models
at each boundary, including the 4 KiB snapshots. It also compares the
events of consecutive passes with only the step numbers adjusted.
These bounded comparisons contribute no completed session to the
audit. Whether other layouts can reach a selector test remains open
in [question 113](../docs/open-questions.md).

### Keep the program and move the operands

[Leading spaces](trainer-cursors.md#moving-the-computed-go-to)
move the next read to the saved execution byte, the last dollar
key or one of the pointer words. Compare **index-stop** with
**index-spaces**. Both use the same dollar key, with and without
the explicit declaration of I.

## Reproduce the checks

Run `make firmware-reader RESTORED=1`. The [stops](../tools/trainer_transfers.py)
select occurrences in order. The [algorithm checks](../tools/transfer-algorithms.mjs)
predict matches from RAM before the backwards search, verify the masks,
and compare each stack write with the frame expected at the destination.
The separate [interpreter checks](../tools/interpreters.py) pair each
grammar head with the next read when it takes an operand. The
[call across $16FF](trainer/16_startup.asm#L302) is a useful check on
page transitions. In **external-list** $16C6 reads $05 and $1744 reads
$96 at $1700. The destination is $1B96.
