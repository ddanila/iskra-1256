# How EDIT rebuilds a program

Start with [the first EDIT decision](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=22F2#machine-code).
Choose **Follow execution**, then **edit-display**. This program fits on
two lines.

```text
BEGIN
END
```

The [recorded inputs](trainer-replays.json) add the two end markers,
press DISPLAY to run, then EDIT and DISPLAY. The first DISPLAY gives
RUN and STOP. The second prints the recovered source. Compare **edit-line**
to see only BEGIN. The [007-30 keyboard manual, appendix 1](https://djvu.online/file/7erjlkQ0PFdIe)
identifies the keys on execution 3. The control flow, widths and memory
addresses below come from the trainer ROMs and their replays.

## From STOP to source

In [enter_source_editor](trainer/20_pointers.asm#L919), XOR with one
tests the whole state. After STOP it is two. A second EDIT while already
in state one bypasses reconstruction, as **repeat-edit** shows after
typing A.

[initialize_workspace_scan](trainer/23_workspace.asm#L1204) uses two
different address spaces within RAM. It moves the encoded program out
of the way, then writes the listing from $00A8 up. In **edit-display**
the encoded program ends at $00B1, one past the last byte.

| Pair | Initial job | After moving the nine bytes |
|---|---|---|
| 1 at $68 | Upper bound of the relocated code | $0E00 |
| 2 at $6A | Destination end $0E00 | $0DF7, now the input cursor |
| 9 at $78 | Original end $00B1 | $00A8, now the output cursor |
| 14 at $82 | Saved end | Receives $00AD after reconstruction |

[move_source_backwards](trainer/23_workspace.asm#L1074) decrements both
pointers before copying each byte. It tests the high byte before the low
byte. **edit-copy** starts with $010C and copies 100 bytes. Reaching
$00FF is the first opportunity to compare the low byte with $A8.

[Classify a byte](trainer/23_workspace.asm#L1262) by its upper nibble.
The $8B record occupies three input bytes and contributes no printable
character. The resulting listing in this example occupies five bytes.

| Address | Code | Meaning in this listing |
|---|---|---|
| $00A8 | $E1 | BEGIN, seven columns including its surrounding spaces |
| $00A9 | $21 | Source line break |
| $00AA | $D4 | END, five columns |
| $00AB–AC | $24 $24 | End markers, shown as currency signs by the display |

The [end test](trainer/23_workspace.asm#L985) inherits W1 from a
comparison of pointers two and fourteen in П9. DISPLAY clears mode three
only after passing the second $24 in this example. [The console](trainer/0c_console.asm#L220)
can stop it earlier at row fifteen. LINE uses mode two and stops when the
column returns to zero. A token that wraps before emission has a separate
[LINE exit](trainer/0d_editor.asm#L38).

## Why 23A becomes two spellings

Open [the forward scan](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=2889#machine-code).
In **edit-label-pair**, the label and variable touch on the first
assignment. The condition is false, so this program reaches STOP.

```text
PROGRAM
23A=1.
IF(A>2.)GO TO23
STOP
END
```

The editor needs the spelling of A in the condition and of 23 after
GO TO. It keeps two addresses per name, high byte first, starting at
$0E00. [remember_record_spelling](trainer/23_workspace.asm#L1143)
subtracts the relocation offset at $8C:$8D from pointer two. When the low
subtraction borrows, it adds one to the high byte being subtracted. Here
$0DDD − $0D2D gives $00B0.

| Map location | Original record | Start in the listing | Bytes at that start |
|---|---|---|---|
| $0E00 | $00B0 | $00AA | $32 $33 $41 $3D … |
| $0E04 | $00B5 | $00AC | $41 $3D … |

1. Scan left over 3 and 2. Neither is a letter, so
   [each digit extends the label](trainer/23_workspace.asm#L1188).
   The preceding line break ends the scan at $00AA.
2. Scan left again after A. This time the letter sets $64. The same
   digits no longer move the start. The next row points at $00AC.
3. [Search the map](trainer/28_execution.asm#L93) for $00B5. The first
   address differs, so skip its spelling pair. The second matches. Copy
   A up to the equals sign.
4. For $00B0 the first row matches. [Read forwards](trainer/28_execution.asm#L125)
   from $00AA. The first digit sets B5. B4 says a character has already
   been copied when [the next digit arrives](trainer/28_execution.asm#L162).
   A letter after a numeric prefix ends the copy. The result is GO TO 23.

**edit-label** omits the second digit. **edit-if** refers three times to
the same target before its definition. A miss at $286F creates a row,
then the next two references find it. Each class-nine record restores
a comma. The same search recovers array names, procedures and switches.

**keys-edit** restores the comment ЙУ. Unlike a label reference,
each letter goes through the single-byte copy at $27C7. High digits
six and seven read $27BA and $27BB. **keys-restore** uses the same
two slots for a variable name. Compare [how DEBUG lists these
letters](trainer-debug.md#two-tables-for-the-same-byte).

## How many bytes make one character?

[restore_listing_character](trainer/23_workspace.asm#L1324) gets a code
between $C0 and $CF. Adding $50 modulo 256 selects indices 16–31 in
the [length table](trainer/28_execution.asm#L57). Advance pointer two
by that many bytes, including the code. Then mask the original code with
$0F, read [one character](trainer/28_execution.asm#L383), and write it at
pointer nine. The normal single-byte input increment must be skipped.

| Recording | Record | Length slot → bytes | Character slot → text |
|---|---|---|---|
| edit-format | $C0 | $2844 → 2 | $2983 → ( |
| edit-initializer | $C2 | $2846 → 2 | $2985 → * |
| edit-format | $C9 | $284D → 3 | $298C → I |
| edit-format | $C3 | $2847 → 1 | $2986 → / |
| edit-switch | $CA | $284E → 1 | $298D → [ |
| edit-array | $CB | $284F → 5 | $298E → [ |
| edit-dimension | $CC | $2850 → 5 | $298F → ( |
| edit-dimension | $CD | $2851 → 1 | $2990 → ( |
| edit-if | $CE | $2852 → 1 | $2991 → ( |
| edit-loop | $CF | $2853 → 1 | $2992 → ( |

Compare the slash between I4 and F6.2 in **edit-format** with the leading
slash in **format-slash**. The second case reads [the $C3 argument](trainer/1d_selectors.asm#L236)
but stops during entry with 4075 at the closing parenthesis.

The [table checks](../tools/editor-algorithms.mjs) cover the mask, bias
and contents of all slots. All 32 lengths and all 16 characters now
have recorded reads. In **edit-initializer**, $C2 replaces the asterisk
and the following byte holds the [binary repetition count](trainer-declarations.md).
The digit before $C2 survives. In `READ(5)(X(I),I=1,2)`, the opening
parenthesis after the unit number uses [the $CF record](trainer/1d_selectors.asm#L200).
**edit-stride** adds the optional step and reaches the same slot.

Stop typing after `PROGRAM` and a line containing `X(I)` without
submitting that second line. Press EDIT then DISPLAY. **edit-header**
indexes $88 for X and takes [the $8F exception](trainer/28_execution.asm#L174)
for I. Both records have length four. In **edit-function-short** the
completed definition `F(T)=T` uses $88 then $82, of lengths four and
three. In **edit-pending** the declaration `EXTERNAL F` contributes
$89, the upper endpoint of the usual registration range.

The separate [high-nibble dispatch](trainer/23_workspace.asm#L1271)
has two slots with no read, $27BA and $27BB. **edit-cross** reaches
$27B5 twice [after a jump into a loop](trainer-transfers.md#how-a-jump-changes-the-next-listing).

## Why DELETE removes both characters in :=

Open [the erasure width decision](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=1053#machine-code).
Select **delete-assign** and compare **delete-letter** at **Spelling width**.

[DELETE](trainer/10_translation.asm#L98) backs up one source byte.
Adding $30 to $DD carries, so the dictionary length at
$0B00 + byte($DD + $B5) = $0B92 supplies two. From column three subtract
two, position the cursor at column one, write two spaces, then restore
that position. A remains. An ordinary A has no carry and needs one space.

| Recording | Before DELETE | Row, column after the move | Spaces sent |
|---|---|---|---:|
| delete-letter | A | 7, 0 | 1 |
| delete-assign | A:= | 7, 1 | 2 |
| delete-break | 2 followed by LINE | 7, 8 | 0 |
| delete-empty | Left margin just after EDIT | 6, 63 | 1 |

A [line break](trainer/10_translation.asm#L130) restores the saved column
and subtracts one from the row. At the left margin, a different path
first borrows a row and sets the column to 64. In **delete-empty** the
saved boundary is $04AA and the live cursor is $00A8, so the equality
test allows a read at $00A7. The following LINE must wrap to show BEGIN.
This describes that saved state. A matched boundary reports 0024.

[restore_crt_position](trainer/0d_editor.asm#L46) sends SOH, then a line
feed for each row and a tab for each column. The native audit checks the
control sequence including trailing tabs. The browser independently
checks the visible rows after overwriting. **edit-recall** takes a
[separate route](trainer/0d_editor.asm#L551) through П9 to restore
$04AA to pointers fifteen and two before announcing 0014 RECALL.

Run `make firmware-reader RESTORED=1` for the CPU comparison and
[checked reading stops](../tools/trainer_editor.py). Use `make firmware-export`
for the browser replay.
