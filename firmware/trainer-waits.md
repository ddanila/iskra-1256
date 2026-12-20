# Which caller gets the next key?

A digit normally leaves a typed field through $1114. The same key can
take the RET at $2296, which has no incoming JMP. Start with the
[two consecutive returns](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2296&recording=p12-wait-cold#machine-code).
The state byte decides **whether** to return. The hardware stack
decides **where** to go.

Follow [keyboard_poll](trainer/0d_editor.asm#L353). With no request and
the low digit of console_mode zero, $0F10…$0F16 simply repeat. Pressing
a character takes the [first dispatch](trainer/0d_editor.asm#L426).
On acceptance $0F61 writes BF to key_code at $50. The dispatch at
$0F18 enters $15F0 with ACC zero. Read the tables together.

| RAM $31 | Character at $0F54 | Continuation at $15F2 |
|---|---|---|
| 0, translating | $0F5B checks pointer_flag | $15FA → $25A5 |
| 1, editing | Same check | $15FA → $25A5 |
| 2, executing | $0F07 reports 0032 | DISPLAY can take $15FD → $290A |
| 3, field input | $0F60 accepts | $15F9 returns on the stack |
| 4, restored output state | $0F07 reports 0032 via $0F5A | Character rejected before the second dispatch |

Source input tests the low digit of pointer_flag by subtracting one.
A nonzero digit sets W1 and rejects the character. In execution the
character itself never reaches the second table. DISPLAY is a command,
so it can resume [the execution cursor](trainer-calls.md#after-error-0104).
[A changed payload](trainer-offsets.md) supplies four at the poll.
During ordinary output the example returns to state two first.

The [circuit stack](../cosim/stack_check.sv#L54) holds the address of
the **operand** of CALL. RET increments the low byte, with no carry
to the page. The [functional core](../third_party/dac-emulation/machines/iskra1256/functional.c#L191)
keeps the resulting PC directly. Thus a CALL at $1112 writes $1113
on the circuit and resumes at $1114 in both models. A sixteenth
additional nested CALL reuses this slot. A dispatch writes no slot.

## Interrupt a number

In **wait-trace** run the ALGOL program below, enter `1`, press TRACE,
then type `2` and a space. The display prints `A=12.0000`.

```text
BEGIN
REAL A;
ВВОД(A);
ВЫВОД(A)
END
```

FORTRAN **wait-f-trace** uses `READ(5)A`. Selectors four and five at
$39D1 both reach [read_named_fields](trainer/3d_translator.asm#L72).
A5 is $24 in FORTRAN and $25 in ALGOL. The prompt routine at $3385
saves it in BE and emits $3D (`=`) or $DD (`:=`). Only after printing
does $3D30 switch the interpreter to three. $1133 now reuses BE for
that state. This lets [the character fetch](trainer/10_translation.asm#L256)
choose the keyboard in place of the ordinary pointer-two source.

| Step in **wait-trace** | What to inspect |
|---|---|
| 86,895…86,896 | $15F9 returns to $1114. The second RET goes to $1173 to classify the initial character |
| 87,031 | $11F0 writes the high digit at $07, leaving $10 |
| 87,045 | [The next CALL](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1112&recording=wait-trace#machine-code) uses slot seven again |
| 88,093 | $0FB3 stores mode one. TRACE goes back to POLL without consuming the pending word |
| 88,148…88,149 | The two RETs now reach $1114 and **$11CF**, the next digit test |
| 88,257 | $11E6 writes just the low digit. $07 now holds $12 |
| 88,468 | The space completed the field. П9 calls the value store at $3F7C |

In **wait-enter** the ENTER contact supplies $21, the line
terminator. The scanner completes one. In **wait-delete** the command
reports 0026, polls again and accepts the second digit. Boolean input
returns from $1114 to $1144 to echo and test its token.

### Restarting reuses the slot

**wait-wrap** starts from the same second CALL at step 87,045. RUN
now selects state two. DISPLAY reaches $290A by dispatch. At step
88,763 [$222E calls the byte reader](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=222E&recording=wait-wrap#machine-code),
writing $222F over $1113 in slot seven. No return to the old scanner
occurred. When the slot comes round again the new read has its own
return word. The second RET reaches $1173. The next `2` starts the
number two.

For the first character after each restart the slots run 7, 8, 9,
…, 15, 0, …, 7. In **wait-f-wrap**, FORTRAN with D-RUN gives 1,
10, 3, …, 1. Adding nine modulo sixteen visits every slot before
coming back. The two programs have different sequences of calls.
Seeing the same stack index twice says nothing about whether the
first word survived.

## How TAPE reaches $2296

[RECORD](trainer-block.md#what-record-saves) the ALGOL 9+3 program.
Send the block to a fresh trainer, with no CPU or keyboard state from
the recording machine. In **p12-wait-cold** invert bit zero of
**block offset $29** on a copy of the medium. Keep the recorded sum
unchanged. This is a modeled media error. No RAM, stack, PC or ROM
was patched. The same experiment on an intact block is
**p12-wait-valid-cold**.

1. Before TAPE, $25A3 calls [the wrapper](trainer/20_pointers.asm#L820)
   in П9. Slot one holds $25A4. The wrapper selects П10. At step 735
   $2294 saves $2295 in slot two and calls $0F10.
2. At $10F5 the state is zero so TAPE is allowed. During an ordinary
   typed field the test would instead report 0035. The same guard
   excludes RECORD in that state.
3. [The store at $15A5](trainer/10_translation.asm#L1441) skips the
   A register window $18…$1F, mapping block offset $29 to RAM $31.
   Each attempt now puts three there in place of two. $15AF compares
   the original $60 against $61. At the retry limit the program
   reports 0145. No rollback occurs.
4. $150C dispatches to POLL. Press `1`. Both keyboard tables see
   state three. At step 4,091,314 $15F9 pops the word in slot two
   and reaches $2296. [That RET](trainer/20_pointers.asm#L828) pops
   slot one and reaches $25A5. The digit becomes the first source byte.

Compare the same medium and last contact with a different caller
waiting when TAPE arrives. Each row has an intact control with the
same keys. Each control rejects the digit with 0032.

| Waiting CALL | PC after $2296 | Result with the one-bit error |
|---|---|---|
| $25A3, cold start | $25A5 | [Insert the digit](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2296&recording=p12-wait-cold#machine-code) at $00A8 and echo it |
| $20FC, TOO BIG | $20FE | [Announce RUN](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2296&recording=p12-wait-reject#machine-code) and restore state two |
| $2386, incomplete array bound | $2388 | [Start a grammar call](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2296&recording=p12-wait-bound#machine-code) at $1687 using the loaded pointer one |
| $2908, translated FORTRAN | $290A | [Fetch $8B](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2296&recording=p12-wait-run#machine-code) at $00A8 from the loaded ALGOL program |

**p12-wait-sum** changes just the recorded sum. The display reports
0145 and then 0032. **p12-wait-display** changes the payload but
presses DISPLAY. State three reports 0031 for the command and leaves
both returns pending. The bit change and the kind of input both matter.
Whether an intact source alone can produce this path remains open.

In **p12-wait-bound**, the restored cursor lands on the argument of
[$1686](trainer/16_startup.asm#L233). Read $00 as a descriptor and
the next option $3F becomes its offset. The grammar call saves the
position on $1688 and installs $003F in pointer one. The TABLE at
$16C6 consequently reads [$38 just before boot_entry](trainer/16_startup.asm#L80).
The decoder takes the option path. The branch at $256E clears ACC,
so $2597 writes zero to $5B. Pointers two and fifteen match and
$25A3 calls the keyboard wrapper again. The instruction fetch
for TABLE is at $16C6. $163F is data on this path.

In [the keyboard-only comparison](trainer-operands.md#back-into-the-grammar)
an alternate CALL reaches $2382 and skips the poll. The same
descriptor starts at $1687, but after the option at $163F the
skip reader walks the startup code. Keep the two arrivals at
$2388 separate when tracing the return through $2296.

## The increment survives TOO BIG

The [capacity example](capacity.md#why-the-editor-says-recall) types
a 3,416th A in EDIT. The end advances to $0E00 and the letter is
rejected. DISPLAY now reports 0025. DELETE clears the lock and steps
back to $0DFF. Trying Z in **wait-full** advances to $0E00 again
and fails. Two DELETEs in **wait-two** leave enough room for the
same key.

**wait-bump** presses RECALL instead. The editor restores the start
of the current line at $0DE8, leaving the end at $0E00. [The shift](trainer/23_workspace.asm#L918)
starts by copying $0E00 to $0E01, then moves backwards through
$0DE8. [The capacity test](trainer/23_workspace.asm#L945) takes place
**after** that copy and after the increment. The error leaves the
shifted suffix in RAM and the new end at $0E01.

In [**wait-through**](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2635&recording=wait-through#machine-code)
repeat RECALL and Z. After 255 rejected Z attempts the end is $0EFF.
The next increment reaches $0F00. $0F XOR $0E gives one, so W1 is
clear and Z reaches $0DE8. The comparison rejects one specific page.

The longer boundary trial tests RECALL and Z 513 times after the first
TOO BIG. At step 14,434,844 the shift writes a zero at $1000. The
4 KiB model drops the write and the 8 KiB model stores it. The next
insertion makes the **same decision** on both machines. For unequal
pages $2087 subtracts $10 from $0D. The byte difference $FD gives W2
clear. The low digit subtraction $D minus zero sets W1. RET preserves
it, so $2614 skips the entire shift. The end advances to $1001 and
the only source store is Z at $0DE8.

## Reproduce the comparisons

```sh
make functional trainer circuit-library-tools RESTORED=1
python3 -m tools.trainer_waits --jobs 6
python3 -m tools.trainer_editor_limits
make firmware-cassette-verify RESTORED=1
make firmware-reader RESTORED=1
```

[The contact sweep](../tools/trainer_waits.py) applies every ordinary
contact in both registers to ALGOL and FORTRAN numeric input and to a
Boolean field. `build/firmware-waits/fields.json` records translated
codes, return slots, keys and circuit transcript digests.
[The boundary check](../tools/trainer_editor_limits.py) compares every
destination on both machines. Open `build/firmware-waits/editor.json`
for the different memory events and the final flag writers.
[The media stops](../tools/trainer_wait_media.py) check each
continuation. [The reader](../tools/wait-algorithms.mjs) follows the
writer of the actual slot and tests the branches against the RAM
contents before each instruction.
