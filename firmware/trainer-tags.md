# How a FORTRAN letter becomes an expression tag

[Open **scan-page** at $3504](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3504&bounded=scan-page#machine-code).
The instruction reads $01 at $3515. Step once. The $3F byte just after
the CALL at $3500 now executes as PAGE. The [assembly](trainer/32_expressions.asm#L801)
shows both uses.

This is a consequence of the [computed GO TO cursor](trainer-cursors.md#moving-the-computed-go-to).
It happens with keyboard entry from power on. No part of the experiment
sets a processor register, patches the program in RAM or changes the ROM.

## Reaching the operand

Enter the following program and press DISPLAY. The [recording generator](../tools/trainer_prefixes.py)
adds the normal end markers.

```
PROGRAM
B=22
I=1
GO TO(2),I
2A=1
END
```

* At $366F the class-six path uses $80 from $38. The cursor low byte
  is $C3. Adding $80 wraps to $43. The increments give $44 and $45.
  The first carry has already been replaced. The high byte stays zero.
* Starting at $0045, the two bytes 00 82 point to $0082. There 00 E1
  points to $00E1. Its $FF terminates the search. [The tag store](trainer/32_expressions.asm#L73)
  retains only the low four bits, $0F, at $47.
* $3504 adds that digit to the first slot $3506, reaching $3515.
  At this address the immediate operand of XORI supplies $01. Dispatch
  clears ACC and sets PC to $3501. It performs no CALL.
* PAGE selects page zero, ADD reloads $0F and DISPATCH selects $3501
  again. No write can change $47. No instruction here polls the keyboard,
  changes bank or moves the return stack. With no external intervention the
  loop repeats.

[The comparison](../tools/computed_goto.py) changes the last assignment
to `2A=I`, changes the opening declaration of **index-one** to `B=1+2`
and follows **scan-tag-b** beyond its first dispatch. All reach the same
loop. It checks every retirement and access over six turns. The scan of a
zero link at $3202 has a different period and reads different addresses.

## Vary just the letter

For **letter-s**, enter `PROGRAM`, then **63 spaces** before `I=3`
on the next line. Follow it with these lines.

```
GO TO(3,3,3),I
2S=I
3A=+S
STOP
END
```

Replace the two occurrences of the variable S together. Leave STOP alone.
The spaces matter because they put the execution cursor at $007B. The
last character of the assignment is still at $0501 in the keyboard buffer.
The program never requested a reference to that address. Here is how the
firmware constructs it.

[Save the cursors](trainer/23_workspace.asm#L504) copies pointer nine
to eleven, then pointer two to ten. [The copy routine](trainer/20_pointers.asm#L249)
stores the high byte first. In **letter-s** and **letter-l** the resulting
words are $0505 and $012C.

| RAM byte | $007A | $007B | $007C | $007D |
|---|---|---|---|---|
| Saved pointer | Ten, high | Ten, low | Eleven, high | Eleven, low |
| Value | $05 | **$05** | **$01** | $2C |

Reading a word at the odd address picks up the middle pair. Its high
digit is zero, so the execution reader follows $0501. The letter there
ends the search. The digit used by $3504 is the low half of that letter.
If the program instead reached $007A it would read a different word.

| Digit | Letter | Slot | Next PC | The slot also supplies |
|---|---|---|---|---|
| 0 | P | $3506 | $3529 | Ordinary offset |
| 1 | Q | $3507 | $350F | Ordinary offset |
| 2 | R | $3508 | $3560 | Ordinary offset |
| 3 | S | $3509 | $3524 | Ordinary offset |
| 4 | T | $350A | $352C | Ordinary offset |
| 5 | U | $350B | $353A | Ordinary offset |
| 6 | V | $350C | $355A | Ordinary offset |
| 7 | W | $350D | $3564 | Ordinary offset |
| 8 | X | $350E | $353A | Ordinary offset |
| 9 | I | $350F | $354A | SUB opcode |
| A | J | $3510 | $352E | BW2 opcode |
| B | K | $3511 | $351A | Branch operand |
| C | L | $3512 | $3524 | ADD opcode |
| D | M | $3513 | $354E | RAM address operand |
| E | N | $3514 | $3520 | XORI opcode |
| F | O | $3515 | $3501 | Immediate operand |

S and L reach $3524 by different slots. Both give 0017 STOP. I gives
0105 ERROR. For the other letters the comparison stops at a chosen
boundary after the first dispatch. O gives the PAGE loop just described.
The other bounded recordings do not establish whether the machine
eventually reaches the keyboard.

## Which zero did the firmware read?

In **letter-i**, [the packed reader](trainer/3d_translator.asm#L476)
starts at $0FFF. The first pair is an installed byte containing zero.
At $3E9A the next pair comes from $1000. The carry into the page was
real. This second zero comes from an **absent** byte. The input field
and header extend beyond 4 KiB.

Compare **buffer-nine** and **buffer-dot**. Keep the 63 spaces and
replace the two assignments by `2A=I` followed by `3A=19` or `3A=1.`.
Now $007D holds $29. The nine takes the same tag slot as I. The point
takes tag E and enters $3520. Both subsequently use action nine for
the $29. Only the point example takes the following route to STOP.

1. [Restore the jump context](trainer/32_expressions.asm#L1438).
   Pointer zero, the descending stack, and pointer three are both zero.
   The low digit of $21 at $44 asks for one frame.
2. The attempted stores of 00 00 21 go to $FFFF, $FFFE, $FFFD in that
   order. Each [retreat](trainer/20_pointers.asm#L470) changes the
   pointer. No target byte is installed. Memory contains no saved frame.
3. At $376F copy pointer six to two. The cursor is back at $0501.
   The period $2E now selects [action fourteen](trainer/32_expressions.asm#L928)
   at $3582. That offset gives $3529. The next read advances beyond
   the period.

In **scan-percent**, the digit three at $0501 supplies tag three and
the low byte of $0125 supplies action five. Compare **scan-debug** to
see the percent character in the execution listing.

## How a bracket produces 0062

Compare **scan-arity** and **scan-reverse**. Each declares `DIMENSION X(2)`
and places 35 spaces before `I=1`. Reversing the targets of GO TO
leaves the message unchanged. Here are the values that determine it.

* $2CFD writes zero to the selector count at $4E. Reading $02 at $00EA
  supplies the control byte at $44. The cursor reaches $006D, the low
  byte of pointer three. The pointer is $015B. The byte $5B looks like a
  left bracket, so class five receives digit B.
* [The check at $35CC](trainer/32_expressions.asm#L1031) uses BA.low = 3.
  This enables [the argument comparison](trainer/3d_translator.asm#L789).
  [Zero minus two](trainer/28_execution.asm#L537) gives $FE. Subtract
  one more to test whether the low digit was nonzero. E needs no borrow,
  so W1 is set. Both returns preserve it.
* $35CE branches with ACC cleared. Adding $32 at $3553 starts the
  diagnostic at octal 0062. With equal digits or BA.low zero the branch
  falls through to save the reference context.
* Pointer six still contains $00E1. $2100 walks back over I at $00E0 to
  the delimiter $A2 at $00DF. It prints I after the error number. This
  is the last saved name, independent of the order of the numbered lines.

## Other readers that consume code

The [selector checks](../tools/link-algorithms.mjs) predict both the slot
and the transfer. When a byte doubles as an instruction the processor
fetches only its value on this step.

| Recording | Input to the class handler | Dispatch | Read | Next PC |
|---|---|---|---|---|
| **scan-operator** | $3F minus the class and eleven gives four | $35B8 | $35BE, last offset | $3529 |
| **scan-priority** | $AF gives digit F | $3788 | $3799, page of DISPATCH | $3735 |
| **scan-bank** | $BF saves $2F but indexes with F | $37C8 | $37D9, BANK | $3731 |
| **scan-wrap** | $C1 gives byte(1 − 10) = $F7 | $3816 | $380F, ORI | $3822 |

For [class C](trainer/32_expressions.asm#L1636) $18 + $F7 wraps to $0F
within page $38. Digit two takes the repetition path at $3805 first.
It cannot select $3810 through this entry.

Now [vary the low byte of pointer three](trainer-position.md).
With $C8 the same calculation reads the DISPATCH opcode. $C0 and
$C5 instead read two different ADD instructions with the same
encoding. Both enter the operand at $38B4.

## How to verify the boundary

After `make firmware-reader RESTORED=1` run the following commands.
The [completed programs](trainer-replays.json) and the [bounded cases](../tools/trainer_prefixes.py)
keep their exact spaces and keys.

```
python3 -m tools.trainer_prefixes
python3 -m tools.trainer_position
python3 -m tools.computed_goto
python3 -m tools.trainer_limits
python3 -m tools.readability --check
```

A bounded recording preserves every instruction from power on through
its stated end. Both native and circuit runs start from the same
contacts. The detailed circuit comparison covers the window around the
dispatch. The independent [instruction replay](../tools/reader.mjs)
checks every recorded step. These observations stay outside completed
session totals, including branch and table coverage.

**buffer-count** has a different limit. $3504 reads the offset for A.
Later $FB moves from $009B through $0E to $06, and $0F reaches $07.
At $07A1 the next decimal subtraction has invalid packed digits. The
circuit guard stops **before** that operation. See the [earlier invalid
fields](trainer-arguments.md#where-the-invalid-digits-come-from).
The native result beyond the guard supplies no instruction evidence here.
