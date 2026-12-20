# Saving a translation before the next key

RECORD can save the grammar stack in the middle of a statement.
Load that block with TAPE in a fresh trainer, then type the next key.
The sender contributes the RAM bytes in the [block](trainer-block.md).
The receiver supplies the two return words on the hardware stack.

Two tests distinguish a damaged field from a bad checksum. A change to
the saved class lets an invalid assignment run. A change to the page
of the grammar cursor adds a failed test but leaves the result intact.
Both cases report 0145. The third read has already written the changed
field when the comparison fails. Neither test establishes that an
undamaged translation can produce the same state.

## Where the semicolon gets its class

Type this much and press RECORD immediately after the digit. Do not
complete the statement before saving.

```text
BEGIN
REAL A;BOOLEAN B,C;B:=FALSE;C:=TRUE;B:=1
```

[Compare the stack reads](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=p12-pause-live&step=4096848&compare=p12-pause-class&comparePc=2133&compareStep=4096848#machine-code).
Each receiver types a semicolon after TAPE. The calculated checksum
changes by $20 in both copies. RECORD skipped $18…$1F, so subtract
eight from a RAM address above this gap to get the payload offset.

| Replay after `p12-pause-` | Change to the copy | $3C before → after $24E0 | $24D5 result | W1, W2 | $24D6 next |
|---|---|---|---|---|---|
| clean | None | 00 → 00 | FF | 0, 0 | 24D8 |
| sum | Checksum alone + 1 | 00 → 00 | FF | 0, 0 | 24D8 |
| live | Bit 5 at $34 | 20 → 00 | FF | 0, 0 | 24D8 |
| class | Bit 5 at $FD8 | 00 → 20 | 1F | 0, 1 | 2411 |
| low | Bit 0 at $FD8 | 00 → 01 | 00 | 1, 1 | 2411 |

1. [Restore the expression](trainer/23_workspace.asm). The pop at
   $24DA gets zero from $0FDF for the marker at $3B. The pop at $24DE
   gets the class from $0FE0. Its store at $24E0 replaces $3C.
   Subsequent pushes can reuse $0FE0 without changing the result.
2. [Check the assignment](trainer-debug.md#why-a-mixed-assignment-fails-at-the-second-sign).
   Grammar action $0D at $19C0 encounters the clear marker and takes
   $24B6 to $24C7. This time the popped marker is B’s $80 at $0FE5.
   Skip the older class, then test the restored marker at $24D1.
   Only nonzero reaches the subtraction at $24D5.
3. [Compare the two accepted classes](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=24D6&recording=p12-pause-class&step=4101354&compare=p12-pause-low&comparePc=24D6&compareStep=4101354#machine-code).
   `SUBK 1` tests the low digit in W1 and the full byte in W2.
   Only the latter selects $2411. A zero class goes through $24C4
   to $269C. Mode and depth zero lead to position $03C0, octal 1700.

## Why B gets C’s value

After the accepted semicolon, type the rest and press DISPLAY.

```text
A:=IF B THEN 1 ELSE 0;ВЫВОД(A)
END$$
```

[Compare the third Boolean store](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3F80&recording=p12-pause-class&step=4211855&compare=p12-pause-reverse&comparePc=3F80&compareStep=4211855#machine-code).
**p12-pause-reverse** swaps the two literals before RECORD. The digit
in `B:=1` and the bit flipped after RECORD are unchanged.

| Step | class | reverse |
|---|---|---|
| $38D8 → $42 for B, store at $00FC | 0 | 1 |
| $38D8 → $42 for C, store at $00FD | 1 | 0 |
| $37DC clears class $3C after the digit, $42 still holds | 1 | 0 |
| $3F7E selects Boolean store, $3F80 reads $42 for B | 1 | 0 |
| $3883 after reading B | Skip three bytes at $36DA | Take the jump via $3869 |
| A at $00F8…FB | 10 00 00 00 | 00 00 00 40 |
| Display | A=1.00000 | A=0.0 |

At execution, [evaluate_true_literal](trainer/32_expressions.asm)
increments ACC from zero. FALSE enters at the following store.
A number uses the decimal group instead. At
[store_typed_value](trainer/3d_translator.asm), bit five of the
**destination** control at $44 decides what to copy. No new Boolean
was produced by the digit. The last writer of $42 is the literal
assigned to C. The third store through $223F overwrites B and returns
via $3F87. At $2133 the IF reads that same byte. To investigate a
change to assignment compatibility, begin at $24B2. To change the
data used by an already accepted assignment, follow $3F7C.

## A wrong page inside a trial

Use FORTRAN. Press RECORD immediately after the closing parenthesis
in the heading.

```text
PROGRAM
A=F(2.)
WRITE(7,1)A
1FORMAT(E14.6)
STOP
END$
FUNCTION F(X)
```

Press TAPE on the receiver, start a new line, enter the function body
and press DISPLAY.

```text
F=X+1.
RETURN
END$
```

[Compare the first lookup after the new line](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1BDD&recording=p12-pause-check&step=4092675&compare=p12-pause-cursor&comparePc=1AC5&compareStep=4092675#machine-code).
Both loads have reported 0145. **p12-pause-check** increments only
the checksum. Its cursor still reads $05A8 at $68:$69, as in the
intact **p12-pause-heading**. Add $16 to the page. Option $EE at
$1BA8 fails on F. The grammar tries the next option.

**p12-pause-cursor** inverts bit zero of payload $60, changing the
page byte to $04. [The other page](trainer/1a_shared_tables.asm)
has the pair `B8 06` at $1AA8. The argument selects $38 + 6 = $3E.
The original heading left $10 there. The high digit one differs
from the requested zero.

```text
compare_grammar_attribute at $2EE0
    A6 = argument
    A5 = $38 + low_digit(A6)
    page = 0
    W1 = high_digit(RAM[A5]) == high_digit(A6)
    if W1 continue at $2E7C
    W2 = RAM[$35] >= 1
    if W2
        RAM[$36] = 1
        continue at $2E7C
    call $213C to report the position
    if it returns continue at $2E7C
```

[Compare the branch with a rejected formal assignment](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2EF3&recording=p12-pause-cursor&step=4092741&compare=bridge-sub-change&comparePc=2EF3&compareStep=202028#machine-code).
In **bridge-sub-change** the argument is seven, $35 is zero and
[the report is 4304](trainer-units.md#where-a-rejected-heading-stops).
The restored trial still has one at $35. Subtracting one sets W2.
$2EF9 supplies one for the store at $2EFA. Follow the flag at $36.

* $23AB selects $23F5 for action five. The failed match scans through
  the parenthesis rule to $86. At $1ABA, $82 selects $23CA.
* $217A and $2183 pop $05 and $98. The next grammar action is $84
  at $1B99, on the original page. $2418 and $241A clear the mode
  and failure flag. Another alternative starts at $1B9A.
* The later attribute arguments are $07, $16 and $04 in all three
  runs. The middle one asks for **one** at $3E and succeeds.
  F stores `30 00 00 00` at $0109. After the return through $3A00,
  A gets the same field at $0110. WRITE prints `0.300000E+01`.

## Verify the two experiments

Run `make firmware-reader RESTORED=1` and
`python3 -m tools.trainer_block`. The [source programs](../tools/trainer_block.py)
stop before their next key. The [receivers](trainer-replays.json)
supply only TAPE and the new contacts. The [step checks](../tools/trainer_pause.py)
follow the loaded bytes, flag writers, stores and returns. Compare
the [assignment](../tools/debug-algorithms.mjs) and
[attribute](../tools/parameter-algorithms.mjs) predictions with the
instruction replays. The circuit comparison starts at reset for both
the writer and each receiver. There is no injected RAM or PC state.
