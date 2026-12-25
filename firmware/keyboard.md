# From a switch to an editor action

Press the plus sign on the numeric keypad. On the trainer the firmware
receives $0C, looks up $2B and treats it as text. Shift S17 on the number
row and it receives $90 instead. The next lookup returns the same $2B.
In П7 the two keys also agree, but finding the second plus sign requires
a subtraction. Compare [the trainer reader](trainer/0d_editor.asm#L266)
and [the П7 index calculation](p7/03_editor.asm#L320).

## What the switch numbers mean

Use the numbers in [the 007-30 manual, appendix 1](https://retro-computer.ru/Lists/DocumentList/Attachments/5/ISKRA-1256%281982%29_Keyboard-007-30.pdf#page=10).
After command D arms the model, S1 through S107 return the switch number
minus one. In [§6.2.10](https://djvu.online/file/7erjlkQ0PFdIe) the two
keyboard registers differ in the eighth bit. The model sets $80 while
SHIFT is held or the register is locked. Releasing SHIFT clears the latch.
The manual gives the same rule for ФИКСАЦИЯ in execution 1 and SHIFT LOCK
in executions 2–4. LOCK only sets the latch, so pressing it again
does not unlock the register. Reset also clears it.
Changing a modifier alone supplies no character.

Keep the numbering of the special contacts separate from their signals.

| Function | Manual switch | [Matrix drawing 3.040.261 Э3](https://github.com/ddanila/iskra-1256-schematics/blob/6749c4c3f8a7d5751302bee5dd6a17efa2816667/%D0%9A%D0%BB%D0%B0%D0%B2%D0%B8%D0%B0%D1%82%D1%83%D1%80%D0%B0%20%28%D0%A3%D1%81%D1%82%D1%80%D0%BE%D0%B9%D1%81%D1%82%D0%B2%D0%BE%20%D0%BA%D0%BB%D0%B0%D0%B2%D0%B8%D1%88%D0%BD%D0%BE%D0%B5%29/3.040.261%20%D0%AD3%20%D0%A3%D1%81%D1%82%D1%80%D0%BE%D0%B9%D1%81%D1%82%D0%B2%D0%BE%20%D0%BA%D0%BB%D0%B0%D0%B2%D0%B8%D1%88%D0%BD%D0%BE%D0%B5%20007-30.jpg) | Connector |
|---|---|---|---|
| Reset | S108 | S111, net 25 RS | X1 pin 28 |
| Shift | S109 | S109, net 24 | X1 pin 25 |
| Lock | S110 | S110, net 23 | X1 pin 12 |
| Рус/лат | S111 | S108, net 26 | X1 pin 29 |

On [assembly drawing 3.040.259 Э3](https://github.com/ddanila/iskra-1256-schematics/blob/6749c4c3f8a7d5751302bee5dd6a17efa2816667/%D0%9A%D0%BB%D0%B0%D0%B2%D0%B8%D0%B0%D1%82%D1%83%D1%80%D0%B0%20%28%D0%A3%D1%81%D1%82%D1%80%D0%BE%D0%B9%D1%81%D1%82%D0%B2%D0%BE%20%D0%BA%D0%BB%D0%B0%D0%B2%D0%B8%D1%88%D0%BD%D0%BE%D0%B5%29/3.040.259%20%D0%AD3%20%D0%A3%D1%81%D1%82%D1%80%D0%BE%D0%B9%D1%81%D1%82%D0%B2%D0%BE%20%D0%BA%D0%BB%D0%B0%D0%B2%D0%B8%D1%88%D0%BD%D0%BE%D0%B5%20007-30.jpg) follow RS to contact 3
and Рус/лат to contact 30 on A1 (3.055.149). Both lie outside the ordinary
matrix. The appendix also prints 1101011 ($6B) for RESET. At just that
position in **both** trainer rows, $0E6B and $0EEB contain $12. The button
does not send that code. Manual §6.3 makes RESET a separate microswitch
and figure 1 gives it its own output for all executions. The
[processor](../docs/logic-unit.md#reset-and-missing-answers) receives it on
the НУ line.

The [keyboard model](https://github.com/ddanila/dac-emulation/blob/50910b8f/machines/iskra1256/keyboard.c)
uses the manual switch numbers. S108 asserts a separate reset. The
[reset example](../docs/firmware-audit.md#keyboard-reset-after-a-run)
therefore enters $0100 without fetching a keyboard byte. A run that
injected $6B directly would test another assumption.

## Two keyboards in photographs

[Close-up photographs](../docs/museum.md#keyboards-of-an-early-and-a-later-1256)
show an Искра 007-30 dated 1982 and an Искра 007-30М1 dated May 1989.
The contributor saw the first on an early 1256 and the second on a later one.
The manual describes the first. We have no manual or drawing for the М1.

| Feature | 007-30, 1982 | 007-30М1, 1989 |
|---|---|---|
| Legends | П7 only, as in execution 1 | Trainer names from execution 3 and П7 names on the same caps |
| Long strip | Operators 16–30 over 1–15, ВСТАВКА and six arrows | Language words only, from SUBROUTINE/PROCEDURE to WRITE(/ВЫВОД( |
| Left of the number row | Blanked opening | Slide switch. Т shows in one position, В in the other |
| RESET | Small recessed button on a white plate | Full-width red key above a white plate |
| Two or more legends | Second register small in the lower right corner, words centred | Centred stack, commands divided by a line |
| S24, second register | Solid triangle | Same |
| S33 | Long bar at the top edge | Short dash in the middle |
| Between ФИКСАЦИЯ and НИЖНИЙ РЕГИСТР | Small round part | Same |

The round part is the register lamp. Manual §6.2.10, p. 9, says it lights
while НИЖНИЙ РЕГИСТР is held and stays lit after ФИКСАЦИЯ until that key is
pressed and released or the machine is reset. Section 6.3 lists the diode
as АЛ102ВМ. The photographs do not show it lit.

The strips support one contact order for both keyboards. Read the last seven
keys of each from left to right:

| Contact | S107 | S86 | S87 | S88 | S91 | S90 | S89 |
|---|---|---|---|---|---|---|---|
| 007-30 | ВСТАВКА | ↑ | ⇠ | ← | → | ⇢ | ↓ |
| 007-30М1 | STEP | UNTIL | DO | CALL/WHILE | GO TO | READ(/ВВОД( | WRITE(/ВЫВОД( |

Appendix 1 assigns each pair to the same contact in executions 1 and 3.
The numbers S86–S91 do not run in order along the strip, and S92 is at its
left end. A trainer picture that starts the strip with UNTIL is wrong for the М1.
This is an inference from legends. Nobody has read codes from the М1.

On a divided М1 cap the trainer command is above the line and the П7 command
below it, for example RUN over СБРОС on S78. The letter and digit caps stack
the main character, the trainer legend and the П7 legend, as in П, P and
ПЕРЕХ on S60. П7 users lose the printed operator numbers, ВСТАВКА and arrows.

Two caps say more than the ROMs do. S25 and S26 carry square brackets as well
as the round ones for 8 and 9. Both firmware tables give only `(` and `)` there
in the second register. The 8 cap in the photograph is fitted upside down.

The slide switch selects between П7 and the trainer, as the project owner
reports. The [factory specification](../docs/museum.md#keyboards-of-an-early-and-a-later-1256)
agrees. It pairs the М1 with a processor that has a trainer mode and a
calculator mode, and removes both from the export version. The Cyrillic letters
Т and В fit its words ТРЕНАЖЕР and ВЫЧИСЛИТЕЛЬ. The specification does not
mention the letters, so the expansion is an inference.

The В is easily read as R. The edge of the opening shades its bottom stroke, which the
[close-up](../captures/keyboards/007-30m1-switch-v-detail.jpg) shows joining
both sides below the shadow line.

The switch occupies the opening that is blanked on the 007-30. Manual §6.3,
p. 13, puts the ЛАТ switch of executions 2–4 on the left side of the key field,
although appendix 1 gives execution 3 a dash for S111. The М1 may therefore
reuse the S111 wire, or run a separate line to the ROM selection. Neither
[route](../docs/open-questions.md#circuit-unknowns) has been traced.

The 007-30 strip also exposes a disagreement. It prints 16 above 1 on S92,
appendix 1 lists 16/1, and its note gives the upper register a clear eighth
bit. П7 makes operator **1** from that code, as shown below. Either the strip
follows another convention or the register bit is inverted for these keys.

## Where the raw contact disappears

A [question mark at power on](trainer-startup.md#question-mark-starts-a-keyboard-test)
starts a test that prints the original contacts in octal, including the
register bit.

Open the [trainer at $0F49](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0F49#machine-code).
Under **Follow execution**, put **pad-primary** beside **pad-ops**.
The program prints `0123456789.-+/* @Ъ()`. At **Look up +**, compare
$0E0C with $0E90. The number row also has its own zero after nine.
Compare **pad-top** with **pad-same** for S27 and shifted S1.

1. [Read the device](trainer/0c_console.asm#L10). IO at $0C06 and XCHG
   put the reply into B1. [Key handling](trainer/0d_editor.asm#L387)
   copies it to BF at $0F27. A zero here is S1.
2. On normal entry pass BF unchanged to TABLE at $0E6C. Its page is
   $0E. The whole reply selects the offset, including the register bit.
   At $0F4C BF changes meaning. It now holds the translated byte.
3. Subtract BF from $1F. W2 is clear on a borrow, so both plus signs go
   through $0F52. States zero and one test the pointer flag before
   storing text at $50. State three accepts typed input directly.
   State two takes a diagnostic path.
4. With W2 set, [compare BF with RECALL](trainer/0d_editor.asm#L449).
   Values 1 through 11 use the table at $0F70 with no bias. For 12 through
   17, [subtract twelve](trainer/10_translation.asm#L20) and use $100E.
   No ordinary switch selects the zero slot at $0F70. ENTER gives $21,
   outside both command ranges.

The [contact comparison](../tools/keyboard-algorithms.mjs) checks the
entire instruction stream, including accesses and flags. Even after BF
agrees, B1 may still contain the original reply. The store at $0C46 can
therefore have different **old** bytes and identical new ones. The CRT
shows Ъ at $5F, represented by an underscore in the ASCII transcript.
See the [character generator](../docs/bosgi.md).

The two rows are language controls too. S100 supplies PROGRAM in one
register and BEGIN in the other. S104 gives CONTINUE or ELSE. Both
registers agree on END, IF, THEN, FOR, assignment and STEP. Changing
the register on every key of a program would change its translation.

## Why П7 can skip the table

Start at [$044B](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=044B#machine-code).
A5 keeps the raw reply. A0 keeps its low seven bits. The order of the
tests matters. The equality at $0459 intercepts S107 before the range
check for S92. The table [starts at $0200](p7/02_keyboard.asm#L7)
and [TABLE at $02DF](p7/02_keyboard.asm#L92) uses B4.

| Switches | First register | Second register |
|---|---|---|
| S1–S16 | $0200–$020F | Same |
| S17–S75 | $0210–$024A | $025C–$0296 |
| S76–S91 | $024B–$025A | Same |
| S92–S106 | Operator 1–15 | Operator 16–30 |
| S107 | $025B | Same |

For shifted S17 the two additions at $046E and $0470 together add $CC
modulo 256. That removes $34 from $90 and gives the compact index $5C.
For S107, subtract fifteen from $6A to skip the operator keys. The
resulting $5B selects zero. The same contact selects STEP in the trainer.

For [an operator key](p7/03_editor.asm#L431), adding $80 to A5 tests the
register in W2. Load $A6 or $35. BANK sends the call to
[$36EA](p7/36_media.asm#L216) with that bias still in ACC.
Unshifted S92 gives byte($5B + $A6) = 1. Shifted S106 gives
byte($E9 + $35) = 30. The store at $36EB saves the operator number
at $10 and clears ACC. Subtracting one now returns $FF in **both**
cases. The caller writes F to A3.low and starts a line. On the empty
machine both examples print ОШИБКА 13. The identical diagnostic conceals
the different operator number.

## Reproduce the comparison

Run `make keyprobe` to test arming, SHIFT, the latch and the special
lines against the device model. Run `make firmware-reader RESTORED=1`
and `python3 -m tools.p7_keys` for the lookups. The [single-key
experiment](../tools/p7_keys.py) writes the observed slot or operator for
each П7 key to `build/firmware-audit/p7/keyboard.csv`. The trainer uses
[recorded inputs](trainer-replays.json) with explicit raw substitutions.
Neither experiment measures debounce or physical switch timing.
