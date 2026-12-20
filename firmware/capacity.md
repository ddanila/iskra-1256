# Which byte was written before the error?

Changing `DIMENSION X(952)` to `DIMENSION X(953)` in the FORTRAN program
below changes the result from 7 to `0013 TOO BIG`. Look at the last two
stores before the test. The failing program has already written an
address. In a third run the same message appears **between** the low
and high bytes of a different address.

```text
PROGRAM
DIMENSION X(952)
X(1)=7.
A=X(1)
WRITE(7,1)A
1FORMAT(E14.6)
STOP
END
```

The corresponding ALGOL input also uses only the first element.

```text
BEGIN
REAL A;ARRAY X[1:955];
X[1]:=7;A:=X[1];
ВЫВОД(A)
END
```

## Three checks on the same pair of pointers

Use a 4 KiB trainer. Pointer zero at $66:$67 is the descending stack
in RAM. Pointer three at $6C:$6D is the next space for a byte growing
in the opposite direction. Both use the high byte first. The CPU
also has a separate return stack for CALL and RET.

[compare_workspace_to_stack](trainer/20_pointers.asm#L654) subtracts
zero's page from three's. XOR with zero tests equality of all eight
bits but destroys the carry. With different pages $220C repeats the
subtraction to restore W2. Equal pages need the offset comparison at
$2213 instead. A borrow clears W2 and means space remains. The order
of operations in each caller determines what survives on failure.

| Caller | Operations before testing W2 | If W2 is clear |
|---|---|---|
| [push_byte](trainer/20_pointers.asm#L279), $20C1 | Save ACC in B0 and decrement pointer zero | Store B0 at the new top |
| [push_pair](trainer/20_pointers.asm#L464), $2168 | Decrement zero, store the low byte, decrement zero again | Store the high byte |
| [append_byte](trainer/20_pointers.asm#L748), $225A | Store ACC at pointer three and advance three | Return with the byte in place |

The table shows a particular comparison in each recording, with both
pointers **at the test**. For the two successful runs it is the push
of $0B. The remaining rows identify the first failed comparison. The
limits depend on the complete program and its temporary storage.

| Recording | Language | Elements | Test | Zero | Three | Effect |
|---|---|---:|---|---|---|---|
| layout-fit | FORTRAN | 952 | $20C1 | $0FF1 | $0FEF | Write $0B at $0FF1 |
| layout-first | FORTRAN | 953 | $225A | $0FF3 | $0FF3 | $01 and $00 already at $0FF1 and $0FF2 |
| layout-pair | FORTRAN | 955 | $2168 | $0FF6 | $0FF6 | Only $08 at $0FF7 |
| layout-byte | FORTRAN | 956 | $20C1 | $0FFA | $0FFA | Skip the store |
| layout-full | FORTRAN | 957 | $225A | $0FFB | $0FFC | $02 already at $0FFB |
| layout-algol | ALGOL | 955 | $20C1 | $0FEF | $0FEC | Write $0B at $0FEF |
| layout-algol-byte | ALGOL | 956 | $20C1 | $0FF0 | $0FF0 | Skip the store |
| layout-algol-pair | ALGOL | 959 | $2168 | $0FF6 | $0FF7 | Only $B9 at $0FF7 |

For the first two runs, compare the **same** return from $2200 to
$225A at steps 317,609 and 317,749. Pointer zero stays at $0FF3.
The extra element moves three from $0FEF to $0FF3, a distance of
four bytes. The subtraction now gives zero. W2 is set on equality.
Both successful programs reach STOP. The other six report TOO BIG
and RUN.

## Why the editor says RECALL

[relocate_edit_buffer](trainer/23_workspace.asm#L1094) starts with
the end of the source at pointer fourteen ($82:$83). The first source
cell is $00A8. After EDIT, TRAN proposes to move the text four pages
higher. Adding $F2 to the proposed page carries for pages $0E and
above. The two stores at $26F8 and $26FA then replace **both** bytes.
[finish_buffer_relocation](trainer/23_workspace.asm#L1129) saves that
upper bound, copies backwards and leaves pointer two at the first
unread character.

| Recording | Key sequence after power on | End | Proposed | Used | New start |
|---|---|---|---|---|---|
| layout-before-clamp | EDIT, 2,391 letters A, TRAN | $09FF | $0DFF | $0DFF | $04A8 |
| layout-clamp | EDIT, 2,392 letters A, TRAN | $0A00 | $0E00 | $0E00 | $04A8 |
| layout-recall | EDIT, source below, TRAN, DISPLAY | $0DFF | $11FF | $0E00 | $00A9 |

For **layout-recall**, use `BEGIN`, a newline, `COMMENT `, 3,407 Latin
A characters and `;END$$`. Keywords take one key contact each. The
3,415 source contacts leave exactly one free cell after the move.
At step 1,041,505 [append_translation_byte](trainer/20_pointers.asm#L632)
receives $8B for BEGIN. At 1,041,520 the store at $223F puts it at
$00A8. Advancing pointer nine brings it to $00A9. The comparison with
pointer two now fails the strict order test at $21F8. The branch
clears ACC. Adding one at $21FA changes the diagnostic from $0B to
$0C. The operator never pressed a RECALL key.

**layout-edit-full** stays in EDIT and types a 3,416th A. That
increment takes pointer fourteen to $0E00. XOR with $0E sets W1.
The branch at [$2637](trainer/23_workspace.asm#L937) falls through
to $2639 before any store of this letter. The diagnostic uses zero
as its bias.

[report_pointer_limit](trainer/20_pointers.asm#L330) adds $0B and
selects П10 $0D89. The display prints the code in octal, so $0B
gives 0013 and $0C gives 0014. The test at $20F5 reads the result of
subtracting two from the interpreter state in $31.

- In state two, the six failing array programs reach $28D9 and print
  `0003 RUN`.
- In state one (full editor) and zero (translation), $20F7 clears
  $60 and $20FA writes one at $5E. The banked call at $2294 reaches
  the keyboard poll in П10. Compare [DELETE and RECALL after the error](trainer-waits.md#the-increment-survives-too-big).
  In **p12-wait-reject** a [one-bit cassette error](trainer-waits.md#how-tape-reaches-2296)
  makes the next digit return through $2296. The caller at $20FE
  now reaches RUN by popping two words, bypassing the test at $20F5.

## П7 allows a write at equality

In П7 the writer at $2C26 and the [quoted text loop](p7/2a_translation.asm#L845)
compare **before** storing. [compare_cursor_and_destination](p7/2a_translation.asm#L12)
returns when BD:A7 is greater than or equal to BB:A2. A lower page
would call cleanup at $2A04. The example below reaches the other
call at $2A0F by crossing a boundary within page one.

On an 8 KiB П7, type `Н=>А01` and ПУСК. At the numeric prompt type
`#ПЕЧАТЬ("ТОЧТАМ")` and ПУСК, followed by a single #. Use the other
words below to shorten this deliberately malformed response. The
earlier **p7-1932** discovery used seven letters.

| Recording | Word between quotes | Characters dropped at $0C28 | Writes at $2C9F | Error |
|---|---|---|---:|---:|
| quote-close | ТОЧТ | None | 4 | 1 |
| quote-short | ТОЧТА | Right parenthesis | 5 | 1 |
| quote-limit | ТОЧТАМ | Closing quote and right parenthesis | 180 | 2 |

The [prompt](p7/09_program.asm#L687) subtracts A1 from editor_origin,
then subtracts one from that byte. Only equality makes the second
subtraction borrow. A1 is $EF for both dropped characters. A different
[editor writer](p7/03_editor.asm#L463) has B2 = 0 and still appends
`=>A01` and $1F. The arrow comes from the expansion at $0302.
The [page-one store](p7/09_program.asm#L186) writes $3D at $01EF
and $3E at $01EE on steps 26,904 and 26,935.

The first input letter sits at $01F5. Its copy goes to $01E0. Both
cursors descend one byte per iteration. The closing quote never
reaches this loop, so after six letters the reader consumes the arrow
and the rest of the buffer. The first 21 source bytes are

```text
54 4F FE 54 41 4D   3D 3E 41 30 31 1F   20 20 20 20 20 20   09 1F 20
```

The 22nd read at step 33,273 takes $54 from $01E0, the first byte
written by the loop. Each new read now sees the write 21 iterations
earlier. There is no $22 in the repeating sequence. This predicts
every byte up to the address limit, including the last one.

At step 39,936 $2C9F writes $1F at $012D, exactly BB:A2. The next
comparison gives $2C − $2D = $FF with W2 clear. At step 39,974
$2A0F calls [compiler_cleanup](p7.asm#L337) before $012C can be
written. Restoring the saved state at $3400 and taking $0713 yields
error 2 and a new prompt at $01CC.

## Reproduce the comparisons

The [trainer inputs](trainer-replays.json) and [П7 contacts](../tools/p7_quotes.py)
are part of `make firmware-reader RESTORED=1`. The [guided stops](../tools/trainer_capacity.py)
check the actual stores and the subsequent diagnostic. The
[algorithm checks](../tools/capacity-algorithms.mjs) predict branch
destinations from the incoming RAM, including on earlier visits to
the same routine. The П7 guide also compares all 180 writes with
the 21-byte period. Each input starts at power on. No edited RAM
or forced program counter is needed.
