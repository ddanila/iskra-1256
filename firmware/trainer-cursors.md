# When an address becomes an instruction

The trainer has two instruction streams. The processor fetches machine
instructions from ROM. The interpreter also uses pointer two to fetch
translated program bytes from RAM. An address field can become the
next *program byte* without ever being a machine instruction. This
distinction explains both the changing result of a FORTRAN jump and
the effect of printing a local variable in ALGOL.

Use [DAC at $360D](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=360D#machine-code).
Compare **Resuming a local call** with **Computed GO TO and the cursor**.
The [recordings](trainer-replays.json) start from keyboard contacts.
The experiments that do not return to the keyboard have separate
checks below.

## Why printing W changes a call

In **revisit-two**, enter this source and press DISPLAY twice.

```text
BEGIN
REAL A;
BEGIN REAL Z;REAL W;REAL PROCEDURE F;F:=3;PROCEDURE P(T);VALUE T;REAL T;A:=T;Z:=4;W:=7;P(F);ВЫВОД(Z,W) END;
ВЫВОД(A)
END
```

Keep the spacing. The address of the first free slot matters.
The first DISPLAY reports 0102. A bare F reaches $3BDC and P starts
before T has been bound. [The class-four result test](trainer-links.md#where-00a9-comes-from)
reads an unset value. The next DISPLAY continues the assignment and
prints `Z=4.00000 W=7.00000`. It then reports 0013 TOO BIG and returns
to RUN. The source contains no loop.

In **revisit-group**, `P((F))` obtains three before binding T.
In **revisit-no-output**, keep `P(F)` but omit the display of Z and W.
The second DISPLAY prints zero for A and reaches STOP. In both of
these controls the search after binding starts at $00F6 and reaches
the body at $0100.

In **revisit-two** the marker $05 still requests a body. The last
reference in the output statement has left **pointer four at $00CA**,
the high byte of W’s address. $3C96 performs the delayed binding.
[$3A61](trainer/32_expressions.asm) then calls [find_declaration_tag](trainer/28_execution.asm)
with that pointer. It only needs a byte in the range $80 through $8F.
It skips $8E and its two-byte link. $3A63 copies the address where
the search stopped to pointer two.

| Step at $3A61 | Start | Accepted address and byte | Consequence |
|---:|---|---|---|
| 403,617 | $00CA | $00D2, $84 | Enter F’s declaration |
| 404,630 | $00E5 | $00E9, $85 | Enter P’s declaration |
| 405,261 | $010B | $010C, $8B | Enter a block |
| 407,135 | $00C2 | $00C8, $82 | Declare W again |

In **revisit-reverse**, print W before Z. The **first** search after
the binding now starts at $00C2. **revisit-first** prints only Z
and makes the same initial choice.

### The low byte at $00CB

$223F first installs $0146 for W. The next slot assigned to W is
$015D. Successive passes add ten bytes, giving $0167, $0171, $017B
and $0185. Now a search from $00CA reads $01 and accepts $85
at $00CB. It copies **$00CB**, the address of the low byte, to
pointer two. It never follows the address $0185 on this path.

At step 429,263 the new low byte is $8F. The scan reads it at
429,610. At 429,726, [$360D](trainer/32_expressions.asm) uses its
low digit to index the last offset at $361E. The following prediction
also distinguishes the two paths at $3603.

```text
digit ← tag AND $0F
if digit ≤ 9                         W1 from 9 minus digit
    current_byte ← digit
    control_flags ← RAM[pointer_2]
    advance pointer_2 by one with page carry
jump to $3600 + ROM[$360F + digit]
```

For $8F the control read is skipped. The offset $DA selects $36DA.
$203B adds three to the cursor after the tag. $00CC becomes $00CF.
For $88 the reader consumes a control byte first. The offset $4F
then skips two more bytes.

**revisit-zero** inserts five spaces before the final `ВЫВОД(A)`.
The first accepted low address byte becomes $80. This path reaches
the bare call again and reports another 0102. In **revisit-pair**
the declaration `REAL Z,W;` moves W’s low byte to $00C9. In
**revisit-late** the declarations follow the procedure bodies,
moving that byte to $010A. Follow $3B21 there. The two words being
compared as sizes are $0000 and $2058. Because the pages differ,
$2088 returns $20 with both carries. $3B23 uses the **low-digit**
carry and takes $3B25. For the [ordinary array controls](trainer-arguments.md)
the pages agree and the final comparison uses the full offsets.

### Reaching the class-one entry

In **revisit-two**, change `REAL W;` to `REAL W,X;` and insert a
semicolon after `ВЫВОД(Z,W)`. Keep both DISPLAY keys. The bounded
[revisit-with-X check](../tools/argument_scans.py) sees $88 written
at $00CB on step 443,911. It is read once by the scan and again by
the interpreter. The comma $95 at $00CC becomes a control byte.
The skip passes X and its $82 tag. The next byte is X’s control
$10 at $00CF.

At step 444,477, $2919 reads **$291C** and enters $29BE.
The next byte is $01. The resulting link $1001 lies outside the
installed 4 KiB. Reads at $1001 and $1002 supply zero. The execution
reader enters the repeating scan at zero after 444,691 instructions.
The [DEBUG listing slot](trainer-debug.md#two-tables-for-the-same-byte)
at $2942 is a separate question.

## Where the extra returns come from

`python3 -m tools.argument_scans` also removes the parentheses around
F in **formal-eval-first**, **formal-eval-next** and **formal-eval-both**.
The paths into the same scan differ.

* In `P(F,4)` the two addresses at $0FEC and $0FEE both equal $012B
  when $3C96 binds the argument. The next byte at $0FF0 is zero.
  $39A4 dispatches to $3A00. The [seven-byte return](trainer-calls.md)
  reads `0C 00 DB 28 05 01 28` from $0FF1 and resumes at $00DA,
  on T. The next zero at $0FF8 selects another return. This one
  consumes `21 01 1B 99 00 85 00` at $0FF9 and resumes at $011A.
  The bytes there are `FC FF 00 00`. The zero link is reached after
  282,433 steps for `A:=T` or 282,059 for `A:=U`.
* In `P(F,F)`, step 247,009 writes $84 to $0FE8 as part of the
  grammar position $0584 saved by $258B. Neither subsequent call
  overwrites it. At step 264,819 the search at $3A61 starts at
  $0132. It reaches $0FE8 at 404,338 and accepts the **grammar
  offset** as its tag. The following byte $04 supplies the control.
  The interpreter rewrites $0FEA–EB with $012F and reads $000C
  from $0FEC–ED. The word at $000C is zero. After 404,999 steps
  even the pointer writes have settled into the repeating sequence.

Each check compares the preceding transfers and three consecutive
87-instruction iterations, including events and complete RAM snapshots,
on both models. It demonstrates repetition over that window. These
runs do not contribute a completed session to the audit.

## Moving the computed GO TO

Start with [index-one](trainer-transfers.md#where-does-computed-go-to-land).
Remove the line `INTEGER I` and place the indicated spaces before
`I=1`. The class-six handler at $366F uses $80 from $38. The ADD
at $2000 wraps the **low** byte. The increment at $2002 overwrites
the carry before $2003 tests it. A second increment follows. For
these inputs the starting low byte is $B9 plus the space count and
the destination is $003B plus that count.

| Spaces | Destination | What the next read does |
|---:|---|---|
| 0 | $003B | A zero link reaches the repeated $3202 scan. |
| 5 | $0040 | Read the saved $86. Another class-six skip reaches the spelling of 2. |
| 14 | $0049 | Read $00 and $B1. The space at $00B1 has low digit zero. |
| 21 | $0050 | Read the last dollar key, $24. Execute STOP immediately. |
| 52 | $006F | Read $01, then reach $E5 in the low byte of pointer five. |
| 54 | $0071 | Read $E7 and select unit seven. |
| 56 | $0073 | Read $E7 one pointer later. |
| 68 | $007F | Read $1D, dispatch through $291C and follow an unmapped link at $1D00. |

With five spaces **index-shift** reaches the same last target as
**index-one**. A missing line in the input changes the CRT position.
The first DISPLAY stops at row fifteen. **index-resume** presses
DISPLAY again and prints three. Compare [LIST before and during the wait](printer.md#why-the-number-waits-on-the-last-row).

With 21 spaces **index-spaces** reads the byte written by $0F61
when the operator terminated entry. DISPLAY left that byte intact.
Keeping `INTEGER I` and using 16 spaces gives the same stop in
**index-stop**. The first jump to $35A5 retreats the cursor to
$0050. The STOP in the stored program has yet to execute.

In **index-input**, selecting unit five is insufficient to start
a numeric field. $3D37 never runs. **index-key** types `1` and
a space during the wait and gets 0032 twice. Compare **index-other-key**
for unit seven and [a genuine typed field](#interrupting-a-number).

`python3 -m tools.computed_goto` checks the bounded cases for both
I = 1 and I = 2. With 14 spaces the $20 at $00B1 has a second
space for its control. $324A stores zero, $3504 reads $29 at
**$3506** and enters $3529. The next pair at $004B is zero.
With 68 spaces the $1D00 link reads zero outside installed RAM.
The same 87-instruction scan follows both paths. These observations
explain the dependence on layout. They do not establish an intended
FORTRAN rule for this trainer.

Another layout starts a reference at $007B. It reads through two
different saved words to reach the input buffer. [Vary the final
letter](trainer-tags.md#vary-just-the-letter) to predict the slot at
$3504. With O this leads to the PAGE loop, which has no RAM write.
With a [period in the assignment](trainer-tags.md#which-zero-did-the-firmware-read)
the cursor returns to the same byte in a different role.

## Interrupting a number

In **input-a-tape-next** enter `ВВОД(A)`. Compare
**input-f-record-next** with `READ(5)A`. At $3D30 the interpreter
stores state three. $3D37 calls the [П10 field reader](trainer/10_translation.asm).
Type 1, press TAPE or RECORD, type 2 and finish with a space.

* $11F0 writes $10 to $0007. The field is waiting for its second digit.
* $10F9 selects $1014 in state three. The increment of four there
  contributes to diagnostic $1D, octal 0035. The cassette operation
  is skipped. The reader is still waiting.
* The next digit returns from $1114 to $11CF. $11E6 changes $10
  to $12. Only the space returns to $3D39. Both programs print twelve.

The **empty** and **digit** recordings stop at the two waits.
The **done** recordings put the space *before* the command. The
number is one. Now the key starts the ordinary TAPE or RECORD command,
announces 0020 or 0021 and reports 0143 for the disconnected drive.

Run `make firmware-reader RESTORED=1`, then the bounded commands
above. The [cursor stops](../tools/trainer_cursors.py) check which
addresses supply the next byte. The [reader](../tools/link-algorithms.mjs)
predicts both the destination and the extra control read. To follow
the $81 alternative, see [the decimal guard](trainer-arguments.md#where-the-circuit-model-stops).
