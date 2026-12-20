# How a rounded digit changes the next instruction

In **operand-pair**, the display says STOP without printing A.
The first unexpected write happens long before STOP. Open
[the low digit at $094C](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=094C&recording=operand-pair&step=189117#machine-code).
Its destination is $00FF, where the program saved the low byte of
a reference to A. Changing $EE to $E0 sends the assignment into
the program itself.

Use 4 KiB from a cold start. In the program below **␣ means one
space**. Use D-RUN and then DISPLAY. [The inputs](trainer-replays.json)
preserve the space and the line breaks. Removing the space changes
the addresses.

```text
BEGIN
REAL A,X;␣
X:=1+2;A:=ENTIER(-12345.082);
ВЫВОД(A)
END
```

## Why the address changes

The [ordinary negative fraction](alternate-paths.md#what-entier-does-with-a-negative-fraction)
explains the entry at $0808. The first fractional digit is zero but
a later pair is nonzero. Here B2 = $84. The low digit of 4 − B2
is zero. The earlier addition left one in the high digit at $0F.
BE starts at one, so the first decrement exits the product loop.
Compare [the case with zero in that digit](trainer-products.md).

B1 is zero at the call to $0700. The fill writes through offset
zero, then decrements A0 to $FF. The return through $0835 leaves that
offset intact. $094B clears A3 and $094C clears the low digit at $FF.
Adding seven to its high digit E carries, so $0979 calls $0707.
Incrementing $FF reaches offset zero. The carry writes one there.

The first digit pairs of the result survive. The assignment reads
the changed reference. Follow $3E55 and $3E83 in the recording.
After six pair writes and the signed scale the bytes are

```text
address   00E0 00E1 00E2 00E3 00E4 00E5 00E6
value       12   34   50   82   00   00   84
```

The execution cursor uses $82 as a token. Changing only the final
digit of the literal can change which operand of a ROM instruction
will be entered next.

| Recording | Fourth pair | Later event | Final display |
|---|---|---|---|
| **operand-pair** | $82 | Extra copy from $00FE through $0103 leaves A2 = $04 | STOP |
| **operand-direct** | $85 | No extra copy, A2 stays $E6 | STOP |
| **operand-link** | $81 | Follow a link to BEGIN and push zero | TOO BIG, RUN |

## A second comparison without a pop

After the first two programs reach END at $00E9, pointer zero
exposes $99 at $0FFC. The recording links this byte to the earlier
read of pointer one at $0069 and the push at $223F.

1. TABLE at $3957 takes $99 as an operator index. The priority
   comes from the DISPATCH opcode at $3999. Its value $30 beats
   the incoming zero.
2. $399D reads slot $399F + 9 = $39A8. This same offset $51
   normally selects $3A51 through $39A4. This time the page
   is $39. [The new entry at $3951](trainer/32_expressions.asm#L1972)
   is the operand of the CALL at $3950.
3. With ACC zero, $3951 subtracts A2.low. At $3952 the result
   becomes a replacement operator. The stack has not moved.

| Subtraction | New operator | Priority from $3957 | Class |
|---|---|---|---|
| [0 − 4](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3951&recording=operand-pair&step=190340#machine-code) | $FC | $C3, the operand at $39FC | fifteen |
| [0 − 6](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3951&recording=operand-direct&step=190029#machine-code) | $FA | $3B, the RET at $39FA | fifteen |

Both class lookups read $5B from $39AE. The path through $395B
restores the stack cursor. The reader reaches the dollar at $00EA.
The output statement has been overwritten.

**operand-label** changes the layout. There are 23 spaces after the
declaration, a label L before the assignment and a following X:=A.
The result goes to $0110. The changed byte at $00FF now takes a
different reference from $B7 to $B0. The pair at $00B2 leads to
$1001, outside installed RAM. Zero reads lead to $0000, where the
carry left $01 $00. At $0100 the tag $DD selects $354E through
$3513. The pair push wraps to $FF, putting $B0 on the stack.
$3957 reads $93 from $39B0. Class eleven reads $5B from $39AA.
The later write at $B13B misses installed RAM and the saved value
still prints as −12345.0820000.

## A CALL made of priorities

For **operand-name** use the single space again. Replace the last
two lines before END by the following lines.

```text
X:=1+3;A:=ENTIER(-12345.081);
A:=1
```

The $81 token leads through $0084 to $00A8. BEGIN there supplies
tag $8B. At $3504 index eleven reads $1A from $3511, an instruction
operand. $351A reads RAM[$3A]. In **operand-link** that byte was
zero. Here it is $80. The push to $0FF6 survives until the next
operator comparison. Its priority comes from $3980. Class eight
reads $35 from $39A7.

[Step 198649](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3935&recording=operand-name&step=198649#machine-code) executes priorities
$03 and $04 as CALL $2304 in bank one. This lands in the middle of
[the hundreds table](trainer/23_workspace.asm#L19). The usual
DIMENSION reader still combines the low and high columns to give
100 times each digit. The alternate route uses the very same bytes
as follows.

| Start | Original meaning | Effect in this recording |
|---|---|---|
| $2304…$2308 | Low bytes for 500…900 | Set A4 to $FF, load $E0 and XOR with $84 |
| $2309 | High bytes for 100 and 200 | Call $2000 with $64. The low cursor byte $EA wraps to $4E. Only the subsequent increment to $4F controls the page carry. |
| $230B | High bytes for 300 and 400 | Call $2101. The operand of ADD [$84] is ADD B4, with B4 zero. |
| $230D | High bytes for 500 and 600 | Call $2102 to print again, entering after the load |
| $230F | High bytes for 700 and 800 | Call $2203 to compare pages. Zero minus $73 gives $8D. |
| $2311 | High byte for 900 and first opcode of the size decoder | CALL $2382 with $8D still in ACC |

### Why both calls return

Pointer six is $00A8. The byte before it is already a delimiter.
The backwards search and the compensating increment therefore bring
pointer fifteen to **the address at which printing must stop**.
[The printing loop](trainer/20_pointers.asm#L385) checks for equality
after emitting and advancing.

```text
repeat
    emit the character read through pointer fifteen
    increment pointer fifteen modulo 65536
until pointer fifteen equals pointer six
restore the saved pointer and return
```

Read addresses $00A8…$FFFF, then $0000…$00A7. The range above
$0FFF reads as zero with the installed memory in this run. The
[first return](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2126&recording=operand-name&step=8728959#machine-code) reaches $230D.
The [second return](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2126&recording=operand-name&step=17258735#machine-code) reaches
$230F. The [checks](../tools/trainer_operands.py) inspect the
source address and memory response for every character of both
walks. The console digest in the retained example covers all
133801 output bytes, including echo and controls. The final visible
lines are only the end of that stream.

## Back into the grammar

[The CALL at $2311](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2311&recording=operand-name&step=17258744#machine-code) crosses
the last column. At $2382 the operand $5E of ADD [$5E] is itself
ADDK.ST 3. It writes $90 to A0, the last register read in the
comparison. The store clears ACC. Subtracting one borrows, so $2384
skips the keyboard poll and continues at $2388.

Pointer one still holds $0087. The [grammar reader](trainer/16_startup.asm#L70)
uses $00 at $1687 and $3F at $1688 as a call to $163F. Compare
[the interrupted bound](trainer-waits.md#how-tape-reaches-2296).
Here the program uses only the keyboard. It reaches the grammar
read without the cassette or the return through $2296.

[At step 17259012](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=16C6&recording=operand-name&step=17259012#machine-code) the skip
after the $38 option treats the CALL opcode at $1640 as a record
head. $16 consumes two bytes. So does $80 at $1658, skipping
the CALL opcode at $1659. Its operand at $165A is a head in turn.
$3B at $167F consumes one byte, bringing the cursor back to $1680.
The [cursor check](../tools/operand-algorithms.mjs) predicts each
head from the ROM. The machine announces RECALL, then RUN and
waits for input.

Run [the firmware audit](../docs/firmware-audit.md#run-the-investigation)
to reproduce the circuit comparison. The [boundary file](audit-boundaries.json)
records instruction widths. Table readers, branch destinations and
alternate entries are checked separately so a data read alone cannot
create an instruction.

## What moves under the rounding instruction?

Keep the space after `REAL A,X;`, the call `A:=ENTIER(-12345.081)`
and D-RUN. Vary just the sum assigned to X and the final statement.
The translated sum uses $B2 for two but `8D 33` for three, starting
at $00C7. Changing the final output to an assignment saves one byte.
The shifts cancel in the middle two cases.

| Recording | Sum | Final statement | Saved page, offset, type | Position of $00FF |
|---|---|---|---|---|
| **operand-one** | 1+2 | `A:=1` | $00FD · `00 ED 10` | Type |
| **operand-name** | 1+3 | `A:=1` | $00FE · `00 EE 10` | Offset |
| **operand-link** | 1+2 | `ВЫВОД(A)` | $00FE · `00 EE 10` | Offset |
| **operand-sum** | 1+3 | `ВЫВОД(A)` | $00FF · `00 EF 10` | Page |

In **operand-one**, [the low digit](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=094C&recording=operand-one&step=197110#machine-code)
is already zero. $0975 makes the type $20. The descending fill at
$0725 clears the two address bytes. [Bit five](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3F7E&recording=operand-one&step=197342#machine-code)
selects a Boolean store. $223F writes zero from $42 to address zero.
[The final assignment](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=operand-one&step=198668#machine-code)
still writes the leading pair $10 at $00ED and reaches STOP.

In **operand-sum**, $0975 changes the page from $00 to $10. The
offset and the original type survive above $00FF. The numeric store
sends [the first pair](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=operand-sum&step=189363#machine-code) to $10EF
and [the scale](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E83&recording=operand-sum&step=189463#machine-code) to $10F5.
All seven writes miss the installed 4 KiB.
[Reading A](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E9A&recording=operand-sum&step=190918#machine-code) at $00EF
still finds $FF. The result is 0102 and 0.0.

### Why the middle two runs disagree

In both cases $094C changes $EE to $E0. What makes the later push
at $351A different? The last statement has left a flag behind even
before it executes. $1E5E reads $82 from $1EC0 for the assignment,
or $02 from $1ED9 for output. Both index $38 by two.
[The store at $251C](trainer/23_workspace.asm#L654) places their high
digit at $3A. Follow [the assignment tag](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1E5E&recording=operand-one&step=160675#machine-code)
through [the push to $0FF7](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=operand-one&step=194843#machine-code)
and [the pop at $3A37](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3A37&recording=operand-one&step=196899#machine-code).

[The same checks](../tools/trainer_operands.py) follow all four runs.
When execution comes back through the altered link to BEGIN,
**operand-link** reads zero and eventually reports TOO BIG.
**operand-name** reads $80 and reaches [the CALL made of priorities](#a-call-made-of-priorities).
Separate this push to $0FF6 from the earlier save at $0FF7.
