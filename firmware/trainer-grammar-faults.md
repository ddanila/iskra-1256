# How COMMON reaches the startup vector

In the trainer reader, choose **Grammar reads after a payload fault**.
Start with the intact copy and the copy with only its checksum changed.
Both receivers accept the next dimension of X. The checksum failure
reports 0145 first. Now change one bit in the saved grammar cursor
instead. The receiver echoes 3, clears the display and reaches the
keyboard wait inside the startup exchange.

The program entered on the sender stops at the comma. Press RECORD
there. On a fresh machine press TAPE and then 3.

```text
PROGRAM
COMMON X(2,
```

The [forward block](trainer-block.md) omits $18…$1F, so RAM $69 is
at offset $61. At that offset change $1E to $5E, leaving the sum
alone. Only the copy of the block changes. The runs start with the
original ROMs, an empty stack and 4 KiB of RAM.

## Which address survives the transfer?

1. [Watch the sender](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2A07&recording=p12-record-grammar-rank&step=14328#machine-code).
   The action at $1BEA is $AB. Adding $60 gives $10B, so $2A07 reads
   slot $2A14 and selects [$2C66](trainer/28_execution.asm#L1155).
   Clear the selector count and trial mode. The packed argument $83
   advances pointer eight by three. Its low byte at $77 changes from
   seven to ten. The high byte at $76 remains $0E.
2. Pass $77 to the stack routine. The stack grows downward. $223F
   writes $0A to $0FEE and then $0E to $0FED. The pair is a workspace
   address. RECORD reads it in ascending order at $1541 and checks
   it at $159B. At offsets $0FE5 and $0FE6 the medium contains
   **$0E $0A** in all copies.
3. On the changed block the third read still fails the checksum.
   [Compare the first lookup](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1F34&recording=p12-grammar-rank-flip&step=4092578&compare=p12-grammar-rank-sum&comparePc=1F34&compareStep=4092578#machine-code)
   after 3. Both receivers set $36, then advance one position.
   The checksum control reaches $81 at $1F1F. It clears $36.
   The changed cursor reaches $C0 at $1F5F and keeps skipping.

## Why some bytes go unread

[The skip path](trainer-skip.md) advances twice for a call or for
action zero. It consumes only the head in either case. Follow
$1F34 through these positions.

| Head at | Byte | Next read | What the skip passes over |
|---|---|---|---|
| $1F61 | $0B | $1F63 | $29, normally the IO instruction at $1F62 |
| $1F65 | $80 | $1F67 | $31, read as an option in the END experiment |
| $1F67 | $0C | $1F69 | $00, read as a call in the FORMAT experiment |
| $1F6A | $80 | $1F6C | $11, read as a call after the quoted letter |
| $1F71 | $00 | $1F73 | $A2, the low byte of a machine CALL |

The [offset for action seven](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=23AB&recording=p12-grammar-rank-flip&step=4093249#machine-code)
at $23B4 is $7F. Here $1F77 supplied $87. $1F7B supplies $88 and
causes the cursor restore. $1F7E clears the skip. The call at $1F7F
reads $03 $6D, saving its return position $0980. Later, the skipped
return at $197D recovers $0980, so $1F81 supplies another $82.
This pop finds the workspace address on top. Watch $2133 at
steps 4096888 and 4096919. Both bytes still come from the last TAPE
stores. $217A and $2183 install $0E0A as pointer one.

## Code across record boundaries

After the advance, B0 gets $0B. The selector in $68 is **$0E**.
[$164C](trainer/16_startup.asm) uses an eight-bit sum on ROM page
$16. $4E + $0E = $5C. The ADD B0 opcode at $165C supplies $80 as
a dispatch offset. ACC clears. Compare the ordinary first lookup
in [the FORTRAN dimension example](reading-paths.md#read-a-grammar-byte)
with [entering it as code](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1680&recording=p12-grammar-rank-flip&step=4096951#machine-code).

| Address | Byte | Ordinary grammar | After the $0E dispatch |
|---|---|---|---|
| $1680 | $91 | action with argument | ADD.L A1 |
| $1681 | $00 | argument | CALL high part |
| $1682 | $B0 | argument and depth test | destination low byte for $00B0 |
| $1683 | $00 | argument | CALL high part |
| $1684 | $00 | page zero | destination low byte for $0000 |
| $1685 | $88 | target offset $88 | saved return address, no fetch here |

A1 holds $69, the **address** of the low cell. Its low digit adds
nine. The first call bypasses the load at $00AF. The same loop
used to [print a wide exponent](trainer-format.md) starts with
a different addend.

```text
at pack_exponent_digits.merge_addend in bank zero
    A2 ← byte(A2 + (ACC & $F8))                $68 + 8 = $70
    q ← high(A2)                              7
    add byte(−2 × q) to A2                    $70 + $F2 → $62
    while the low addition has no carry
        add $FA to A2                         $5C then $56
    return with ACC zero, W1 = W2 = 1
at $1683
    call power_on                             push $1685
    follow slot $0005 to boot_entry
    call boot_keyboard_exchange               send $03 to device five
```

At the last addition $C + $A gives $16, setting W1. $00CB exits.
The [second CALL](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1683&recording=p12-grammar-rank-flip&step=4096977#machine-code)
leaves the hardware stack in use. The power vector clears B0 and
$86. $1607 clears $62 and $5A. The console clears at step 4097036.
The last retirement is $0C05. The next poll at $0C06 still needs
a contact. The recording establishes neither a physical reset nor
a return to $1685.

## Vary the saved pair

For each row, use the same keys after TAPE in all three copies.
A saved return advances once after the pop. The live cursor for
the quoted letter is used directly. The first column identifies
the end of the sender's input, with every earlier key shown in DAC.

| Before RECORD | After TAPE | Pair in RAM | Original → changed | First different read |
|---|---|---|---|---|
| BEGIN then END | X | $0FF0 | $0165 → $0965 | $1766 → $1F66 |
| 1FORMAT(F6. | 1) | $0FE1 | $0927 → $0967 | $1F28 → $1F68 |
| X[1] | := | $0FEB | $097D → $09FD | $1F7E → $1FFE |
| COMMENT SAMP | X | $0068 | $067B → $077B | $1C7C → $1D7C |
| COMMON X(2, | 3 | $0068 | $091E → $095E | $1F1F → $1F5F |
| ВЫВОД('Ъ') | ENTER | $0068 | $016B → $096B | $176B → $1F6B |

**END.** The unchanged $88 restores an alternative. With the new page
[$31 is an option](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1F34&recording=p12-grammar-finish-flip&step=4093688&compare=p12-grammar-finish-sum&comparePc=1744&compareStep=4093688#machine-code).
The final echo X is identical.

**FORMAT.** The return at $1EFF pops the changed offset.
[$1F68 and $1F69](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1F34&recording=p12-grammar-width-flip&step=4093498#machine-code)
supply $00 $3B. $16C6 reads BANK as option $31. The pending right
parenthesis is $29. The failed comparison sets $36, and the skip
passes over $163D. At $16B5 no alternative remains. $26A4 falls
through to $26A6 with $00B5 in pointer one. In octal that is 0265.

**Array assignment.** [$1FFE and $1FFF](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1F34&recording=p12-grammar-array-flip&step=4092838#machine-code)
both supply zero. $258F and $2593 install the zeros. $16C6 reads
$6E at $1600 and passes it to the option decoder.

**COMMENT.** Starting at $1D7C, the skip reads $B4 and $02 with
two advances apiece. It then reads [$26 and $3B](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1D20&recording=p12-grammar-text-flip&step=4092644#machine-code)
consecutively. Those are the bytes for TABLE and RET elsewhere.
Here the next skipped call is at $1D82. $82 at $1D87 leads to
$23F0 and $23F2. The diagnostic uses the popped position **before**
any advance. $0D7B reads $79 and $1117 reads six. Together $0679
prints as 3171.

**Quoted letter.** [$11 $FE](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1F34&recording=p12-grammar-quote-flip&step=4092654#machine-code)
is a call. $164C reads $3B from $165F with B0 first $FE, then $FF.
The RET byte supplies a destination, $163B. BANK enters the copy
helper in П9 with selector zero. It writes both bytes of pointer
zero back to themselves. $163E returns zero to $238B and on the
second visit to $21B6. No TABLE instruction produced those zeros.
The next call uses them to read $1600, exactly as in the array case.

## Reproduce the comparisons

Run `make firmware-reader RESTORED=1` and
`python3 -m tools.trainer_block --jobs 3`. The [guide checks](../tools/trainer_grammar_faults.py)
connect the last payload stores to the first consumer. The
[reader checks](../tools/grammar-evidence.mjs) pair the call fields
with actual fetches. The [layout check](../tools/interpreters.py)
keeps the ordinary records visible across the instruction boundaries.
The [byte audit](../tools/firmware_audit.py) requires all observed
starts and the overlapping table and operand roles. These are
fault-induced uses. The original intent of the bytes outside the
normal grammar remains [open](../docs/open-questions.md).
