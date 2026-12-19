# Which Iskra ROM bytes actually ran?

[Open the DAC map](https://ddanila.github.io/dac/iskra-1256.html#rom-audit).
Select a byte to inspect the assembled line, its provenance and the first
session that witnessed each role. Replay a discovery in a separate emulator.
The older machine-code lab and trainer panel retain their original corpora.

## Observations

| Image and sessions | Starts | Operands | Table reads | Distinct bytes | Unseen | Coverage |
|---|---:|---:|---:|---:|---:|---:|
| П7 baseline, 108 | 7,495 | 3,343 | 2,417 | 13,255 | 3,129 | 80.90% |
| П7 audit, 253 | 7,964 | 3,595 | 2,605 | 14,163 | 2,221 | 86.44% |
| Trainer baseline, 604 | 6,718 | 4,056 | 3,870 | 14,644 | 1,740 | 89.38% |
| Trainer audit, 849 | 7,292 | 4,428 | 4,058 | 15,776 | 608 | 96.29% |

The 37 original trainer sessions are included in the 604. The search
added 908 and 1,132 distinct bytes. DAC shows 909 and 1,134 changed
roles because П7 $37C9 and trainer $0808 and $0950 each gained a second use.
The trainer has crossed the 95% byte exploration target. The П7 target
of 90% remains open. Of the visited conditional sites, 201 and 52 still
have a distinct second successor that the audit did not see.

A retirement proves that this emulator completed the instruction. We infer
the second byte from the instruction width, wrapping within its 256-byte
page. A table observation records the actual slot read. These roles can
overlap. Static targets, failed polls and bytes merely decoded by the
assembler do not count as executed instructions.

On П7, 303 reconstructed instruction starts and 144 reconstructed operands
were reached. Eight experimental bytes remain unseen. All 57 missing
bytes remain guarded. The two CPU models share the image, so agreement
cannot recover the historical values of missing bits.

## Store and reload a string

Use a blank virtual cassette and 4 KiB of RAM. Select `p7-string-rewind`
in the DAC audit or enter the [media regression](../tests/test_media.py)
one line at a time.

```text
"TEST"=>СА01
ВЫВОДА(,СА01,1)
F04(2)
ВВОДА(,СА02,1)
ПЕЧАТЬ(СА02,)
```

The native run retires 472,953 instructions. The circuit comparison
matches the display, checkpoints, final RAM and both 256-byte zones.
The browser test checks the printed TEST and the complete tape digest.
The additional session contributes 147 starts, 72 operands and 35 table
reads. Of the starts, 44 previously appeared as raw data. At $1F70 the
selector 2 reads $1F74 and enters $1F75. The reconstructed calls at
$20E4 and $20DE reach $3677 and $3600. See the [copy loop](../firmware/reading-paths.md#follow-a-cassette-field-in-both-directions).
The string tag $2F bypasses the numeric path at $3610. This example
cannot establish the bytes taken by numeric input or the behavior of
a physical cassette drive.

## Follow the two word lookups

On the [DAC map](https://ddanila.github.io/dac/iskra-1256.html#rom-audit),
choose **Compare listings** for П7 or select the trainer and choose
**Compare PAUSE and STOP**. Each pair starts from reset with 4 KiB.
The buttons above the comparison open the corresponding ROM bytes.

### П7 lists the remaining statements

Enter each line with ПУСК. The two СТОП statements make the extent of
the listing visible without running a program.

```text
#СТОП
#СТОП
ПРОГР 1 ПЕЧАТЬ
```

The [programming appendix](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
§5.6.9 (scan 32) describes this listing command. With the default
screen selected, `word-print` lists lines 1 and 2. Omit ПЕЧАТЬ and
`word-line` displays only line 1. Both reach the colon prompt.
The factory-04 recording had already tested ПРОГР 2.

* The keyboard expands ПЕЧАТЬ from $0366 via $0376. The separate
  [grammar spelling](../firmware/p7/24_grammar.asm) is read on ПУСК.
  Both runs reach $28A3 via $2A42 and $28DE. With the suffix present,
  A0 advances from $A3 through $AA as B9 counts down from 8 to 1.
  Grammar state is 1 and B4 holds $AB. Six letters occupy $28A3–28A8,
  followed by $80 and $09. Without the suffix the parser leaves this
  record after the first letter.
* At $06F3 the listing branches to $06FB and calls
  [the output routine](../firmware/p7/00_startup.asm) at $01D3.
  It saves and restores the device and width. The first pass reaches
  $01F4 → $01CF for another line. The second takes $01F2 → $01F6
  and returns to the prompt via $01F8. The control goes to $06F5.
* The two runs retire 38,622 and 34,397 instructions respectively.
  The listing adds 24 starts and 22 operands from existing static
  disassembly plus seven table bytes. Every declared П7 text byte now
  has a witnessed read. Undiscovered strings may still exist.

### Trainer reports a key during CHAR

Enter this FORTRAN program, terminate it with two dollar signs and
press CHAR after `!0003 RUN`.

```text
PROGRAM
A=2**3.
END$$
```

In `word-stop` the trainer finishes with `!0017 STOP` after 98,718
retirements. In `word-pause`, a second key during calculation produces
`!0015 PAUSE` after 98,699 retirements. The word is a console diagnostic
in this experiment. Typing PAUSE as FORTRAN source did not establish
a language statement. The [007-30 manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=5)
appendix I, execution 3, identifies S83 as CHAR and S79 as DEBUG.

* In the recording, `52@6000` means contact $52 followed by $4E after
  6,000 retired instructions, one paced browser slice. Both models
  accept CHAR after retirement 63,201 and show $4E pending at 69,202.
  The delay measures emulated work. Physical keyboard timing is unknown.
  Removing both line breaks also works. The compact pair retires 97,775
  and 97,794 instructions respectively for PAUSE and STOP. DAC keeps
  the line breaks so the source is easy to read.
* $10C9 sets console mode 1. With a pending key,
  [the poll handler](../firmware/trainer/0d_editor.asm) takes
  $0F47 → $0F1C before the normal key lookup at $0F4A. The sum
  1 + 2 + 2 + 8 is 13 (octal 15). $0F21 calls $0D89 and the $BD bias
  produces $CA in B6 at $0D8E. BUST enters one byte earlier at $0F1B.
* $0DAF calls $0CE7. The [dictionary](../firmware/trainer/0a_tables.asm)
  supplies length 5 at $0B7F via $0B71 and offset $29 at $0BC9 via
  $0BBB. The five ordered $0A07 reads cover $0A29–0A2D. These seven
  bytes are newly witnessed data. The control selects token $CC.

### Native reproduction

```sh
make firmware-word-search TARGET=pause
make firmware-word-search TARGET=print
make firmware-words
```

The directed searches score matching table slots and the selecting
branch. Both succeeded before broad mutation was needed. Search results
and chronological traces go in `build/firmware-words/`. The paired checks
verify the final contact separately from keyboard echo. The full audit
also compares circuit digests and tests the WebAssembly display.

## Reproduce both jump messages

The [programming instructions](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
§§5.6.3 and 5.6.6 (scans 30–31) describe start-stop execution. The
machine reports whether it took each jump. From a cold 4 KiB П7, enter
each line with ПУСК. The first two lines store a jump and a valid target.

```text
#1=2ПЕРЕХ М01
#М01
СЧЕТ 1 СТОП
```

The display shows **НЕ ВЫПОЛНЕН**, then statement 2. Repeat from reset
with just the 2 in the comparison changed to 1. The display shows
**ВЫПОЛНЕН** and skips the label. Select **Replay both jumps** on the
[DAC map](https://ddanila.github.io/dac/iskra-1256.html#rom-audit) to
compare the two 18-contact recordings.

| Recording | Retirements | B4 at $1827 | W2 after SUB | Call | Reads by $0548 |
|---|---:|---:|---:|---|---|
| jump-skipped | 72,358 | 1 | 0 | $182A → $1A45 | $0507–0511 |
| jump-taken | 69,103 | 0 | 1 | $182E → $1A3A | $050A–0511 |
| jump-short | 67,397 | 1 | 0 | $182A → $1A45 | $0507–0511 |

1. In both paired traces, $1510 last writes B4. A3 is $23 and A4 is
   $91 at [the selector](../firmware/p7/18_input.asm). Dispatch at
   $181D uses slot $1820 and enters $1827 with ACC zero.
2. Subtracting 1 borrows. BW2 at $1828 falls through to $182A.
   [The routine at $1A45](../firmware/p7/1a_prompts_math.asm) calls
   $0540, then $052C for 3 + 1 + 7 characters and $0537 for offset 7.
   Subtracting zero sets W2 and selects $182E instead. Its routine
   enters $052D for 1 + 7 characters and $0536 for offset 3 + 7.
3. Both paths use [the copier at $054B](../firmware/p7/03_editor.asm)
   and emit via $0762. The longer path returns at $1A4F to $182C and
   jumps to $1830. The shorter path returns at $1A44 directly to $1830.
   The paired calls advance the stack slot from 3 to 4 and restore 3.

Removing the label line and the start number gives a 12-contact example.
The false condition skips the jump, so the target can be absent.

```text
#1=2ПЕРЕХ М01
СЧЕТ СТОП
```

Run `make firmware-completion` for all three native checks. They use the
fast C core and verify the display, selector state, stack, transfers and
ordered reads. The [audit corpus](../firmware/audit-runs.json) includes
the circuit-checked contacts and digests. The pair adds 18 observed bytes,
including eight instruction starts, seven operands and the three-byte
prefix `НЕ `. Omitting the start number also exercises five previously
decoded instructions at $059E–05A5. The comparison with $12 succeeds
and $05A5 supplies 2 for A3.H. These eight bytes bring the total gain
to 26. The assembler produces the same ROM and validity mask.

### Separate F01 example

The earlier `trap-1` recording also displays ВЫПОЛНЕН through $1A3A.
Here $0722 clears B4 during error handling. The final input alone gives
error 1, so this message does not establish that the expression succeeded.

```text
#1=>И01
#F01(И01,М05)
#М05
СЧЕТ
1
```

## Trainer dictionary

Open **Trainer dictionary** on the trainer map. A complete lookup starts
at $0CE7, reads the length via $0B71 and the offset via $0BBB, then
reads each successive byte via $0A07 or $0B01. The editor also calls
the length helper from $25B9 to measure width. Counting those reads or
marking every string overlapping a visited byte would inflate coverage.

The 849 sessions demonstrate **62 of 63** entries. The native batch
probe checks the retirement total for each session against the audit.
It records the first session for each caller, the text ranges shared by
entries and which of the verified extra sessions can be replayed in DAC.

### END OF FILE

Start with 4 KiB and an empty virtual cassette, then press TAPE once
(contact $27). The trainer prints `!0020 TAPE` followed by
`!0022 END OF FILE`. Both CPU models agree through the final keyboard
wait at 1,366,056 retirements. The browser repeats the result in
`dictionary-eof`. The control with the cassette disconnected prints
`!0143 ERROR` after 3,058 retirements. Both models reproduce that
control too. The audit worker explicitly disconnects the drive for this control.

1. $1506 calls $1572, which calls $1F36. Command $0F at $1F53 queries
   **device 8**. A disconnected device gives a zero low bit and $1F59
   falls through to $1F5B. The attached drive supplies 1, returning
   via $1F5D. Execution continues at $1F3A.
2. On the empty adapter, command $0C fails to open a zone. Command $04
   still returns 2, so the dispatch at $1564 reads $1568 and goes to
   $156F. Command $0D at $158A supplies zero on 4,089 reads. The
   first 4,088 bytes reach $0000–0017 and $0020–0FFF via $15A5.
   The final byte, the accumulated sum and the subtraction of one
   produce $FF. $15AF falls through to the return at $15B1.
3. $1508 calls $15B2. W1 is clear, so $15B4 loads $12 and $15B6
   calls $0D89. Adding $BD selects $CF. $0DAF calls $0CE7, which
   reads length 11 at $0B84 and offset $2D at $0BCE. $0A07 reads
   $0A2D–0A37 in order. The first E also ends PAUSE and the last E
   begins ERASE. $0DE9 returns to $15B8 with stack depth restored.

The [logical cassette adapter](../third_party/dac-emulation/machines/iskra1256/cassette.h)
models 256-byte zones inferred from П7. Both processors use that adapter.
The [drive documentation](cassette.md) leaves the trainer controller
protocol unresolved. This experiment establishes execution of 97 new
instruction starts under synthetic conditions. A capture from the
original controller is needed to identify the physical EOF condition.

| Additional native control | Observation |
|---|---|
| TAPE twice on empty media | Two EOF messages, 2,732,332 instructions |
| RECORD on empty media | !0145 ERROR after 12,369,059 instructions |
| RECORD then TAPE | Polling at the second contact's 20 million instruction limit |
| One zero zone, a two-zone П7 save, two consecutive saves or a save missing its final zone | Still polling at the limit. The adapter reports busy after 256 bytes |
| Save missing one byte | Host rejects the partial zone before boot |

A П7 save is a format control. No verified trainer recording is available
here, so an exhausted valid trainer file remains untested.

### PR remains open

Token $DF needs the length at $0B94 and offset at $0BDE. Neither slot
was read. The ` PROGRAM ` token $E0 starts at $0A9B and includes the
same P and R at $0A9C–0A9D in all 391 complete lookups. Contact $63
alone reaches that expansion from $2188. Contact $DF means shifted
$5F and produces ARRAY ($F3). Neither 107-contact keyboard plane
contains $DF. Contact $20 maps to $5F on both planes.

The native search tried 100,000 distinct inputs from reset with 4 KiB.
It covered all singles and ordered pairs on both planes, then mutated
FORTRAN, ALGOL, editing, printer, listing and diagnostic sequences with
seed 1256. Of these, 89,561 reached idle and 10,439 reached the
200,000-instruction cap. No trace selected $DF or read either slot.
The last five batches of 10,000 added no caller/input or dictionary
events, so the search stopped there. Longer runs remain possible.

The encoded output path needs $DF at $0CAE. The diagnostic path would
need $22 at $0D89 before the $BD bias. The variable BF inputs observed
in this search were $03–07 at $0F9F, $09 at $0FBD and $10–11 at $1611.
Next, trace writes to BF and the stored editor byte feeding $2188
during line replacement and recall. Check whether a high bit can
survive on $5F. The expansion gate at $0CAE accepts bytes from $D0 up.

Reproduce with the fast C core from the repository root.

```sh
make firmware-word-search TARGET=eof
make firmware-word-search TARGET=pr
make firmware-words
make firmware-dictionary
```

See `build/firmware-words/` for the two TAPE traces, media comparisons,
PR controls and first inputs per observed event, and the complete
`dictionary.md` and `dictionary.json`. Run the full audit below to
verify the retained inputs independently.

## RECORD and automatic verification

Select the trainer on the [DAC map](https://ddanila.github.io/dac/iskra-1256.html#rom-audit)
and choose **Replay all three**. The first column shows disconnected TAPE,
the second shows TAPE with an empty drive, and the third records to a new
empty drive. Each worker starts with its own 4 KiB RAM and media. Expand
**Recorded zone** to inspect the bytes from the third worker.

| Session | Contact | Last line | Retirements |
|---|---|---|---:|
| dictionary-disconnected | $27 | !0143 ERROR | 3,058 |
| dictionary-eof | $27 | !0022 END OF FILE | 1,366,056 |
| cassette-record | $29 | !0145 ERROR | 12,369,059 |

One press of RECORD produces `!0021 RECORD` and starts three write
and readback attempts. The native and circuit logs agree through the
last keyboard wait, including RAM and the bytes left on the cassette.
This run adds 66 instruction starts and 33 operands to the audit.

1. **Write.** The [transfer loop](../firmware/trainer/10_translation.asm)
   sends RAM $0000–0017 and $0020–0FFF in order. It skips A0–A7 at
   $0018–001F. $1535 sends the first byte with command $08.
   [The helper at $09E8](../firmware/trainer/06_arithmetic.asm) sends
   the remaining bytes with $09. $154A reads A5, the sum of all 4,088
   bytes modulo 256, and $154B sends it as byte 4,089. The cold sum is
   $23. Entering the FORTRAN and ALGOL examples changes it to $DA and
   $C7 respectively. The transfer length stays the same with 8 KiB RAM.
2. **Media.** On each cold attempt the logical adapter accepts 256
   bytes, then returns zero for 3,833 more writes including the sum.
   Its command $04 still returns 2, sending $1564 to $156F. The saved
   zone matches the first 256 RAM reads byte for byte. Its sum is $9E.
3. **Compare.** The call at $1553 sets up readback with A2 = 1.
   $1599 falls through to the comparison at $159B. The first 24 bytes
   are zero. On byte 25 command $0D at $158A actually returns $02 from
   zone offset $18, matching RAM $0020. However the status query at
   $1F53 and poll at $1561 replace the adapter input before $158F
   exchanges it. A4 therefore holds zero. Subtracting zero and then
   one from $02 leaves $01 with W2 set. $159E branches to $156C.
4. **Retry.** $15B2 takes $15BA with W1 set. A3 is zero. $15C0 tests
   A0 against 2. At 0 and 1, $15C3 increments A0 and $1557 restarts at
   $150F. At 2, $15C6 calls $15A8 to finish the transfer. $15CA calls
   $0D82 with ACC = $65 (octal 0145), increasing stack depth from 3 to
   4. $0DE9 returns to $15CC at depth 3. The last $1557 falls through.

### Reachable cassette branches

| Selector | Destination | Evidence |
|---|---|---|
| $1566, status 0 | $156A | Unseen. A disconnected device exits earlier. The ready adapter returns 1 or 2 for command $04. |
| $1567, status 1 | $155B | Observed busy loop after 256 reads, only in bounded runs. Excluded from the published byte map. |
| $1568, status 2 | $156F | Verified with empty TAPE and RECORD. |
| $1569, status 3 | $156C | No implementation of this command $04 reply in the current adapter. |
| $15AF, W2 clear | $15B1 | Verified for EOF and final RECORD cleanup. |
| $15AF, W2 set | $156C | Unseen at this branch. RECORD reaches $156C from $159E and $15C4. |

At $15AC the firmware computes the byte difference A4 − A5, then
subtracts one. A nonzero difference would set W2 on that last subtraction
and reach $156C. Both EOF and the third mismatch enter this test with
A4 = A5 = 0. A genuine nonzero checksum mismatch remains unobserved.

The [drive manual and controller evidence](cassette.md#evidence) describe
physical framing, transport and write protection. They leave the timing
of the trainer input latch unresolved. The 256-byte adapter comes from
П7 observations. The trainer sends a continuous block with a final sum.
This alone cannot establish the physical zone format. Both CPU models
share the same adapter. A hardware capture of device 8 commands $0D,
$0F and $04 with nonzero data is needed before changing it.

### Reproduce the cassette investigation

```sh
make firmware-cassette-search
make firmware-cassette-verify
```

The first target runs 32 native cases. Of these, 25 reach keyboard
waits. Seven hit the 20 million instruction limit per contact, including
the attempt to read a trainer-generated zone. After the first 256 bytes
the adapter stays busy. A queued second TAPE contact is never consumed.
Protected RECORD leaves the medium empty and first mismatches at RAM
$0026. The timed transport gives the same final diagnostics as the
instant adapter. No successful trainer round trip has been demonstrated.

Under `build/firmware-cassette/`, `matrix.json` records each case,
command/status counts in decimal, dispatch counts in slot order and
checksum successors. Each case has an aggregate `events` file and a
`transfer` trace. The first two columns are hexadecimal PC and successor.
The remaining decimal columns give input ACC with W1/W2 in bits 8/9,
output ACC, stack depths, device input and output, last RAM address
(65536 if absent) and value, A4, A5 and media position. Detailed rows
stop at 150,000. C, D and T summarize all commands, dispatches and final
media state. `record.tap` contains the single captured zone.

The second target checks the three retained runs against circuit digests.
The full audit additionally checks the browser screen and zone SHA-256.
No run supplies a PC, patches RAM or forces device replies.

## Source decisions

The [boundary manifest](../firmware/audit-boundaries.json) checks 113 newly
decoded starts in П7 and 308 in the trainer. The assembler verifies the
remaining boundaries against the prior hashes. Both 16 KiB images and
their validity masks must be unchanged. The sources still contain 790 and
418 bytes marked unclassified. Unseen regions also contain plausible
static instructions, tables and text.

* At П7 $37C9 the branch at $37C8 owns the operand in
  catalog-manual-delimiter. Session p7-318 also uses that byte as a
  dispatch slot at $37BA. Preserve both observations. Intent is unknown.
* П7 p7-942 reads two additional slots at $3810–3811 and runs the
  save and shift paths at $382F and $384E. Session p7-593 reaches the
  statement setting at $19BE and p7-1236 reaches the bank change at $2DFD.
* In the trainer, compare WRITE(7,1) followed by 1FORMAT(5HHELLO)
  with 1FORMAT(2(5HHELLO)). The first exposes the counted field loop at
  $3480. The second additionally visits the repeat paths at $3436 and
  $3444. The new names describe these examples. An input may contribute
  coverage even if it ends in a diagnostic.
* Every observed start has an instruction in the reviewed sources. The
  trainer branch at $0807 uses the byte at $0808 as its operand. The
  [negative ENTIER case](../firmware/alternate-paths.md) also enters
  that byte as SUB B2. The role value is 3. The audit requires both
  uses and checks the call from $0949 and the full-byte read of B2.
  At $094F the jump to $0922 still owns $0950. The [integer-real replay](../firmware/alternate-paths.md#integer-assignment)
  enters $0950 from $0902 and fetches the immediate at $0951. The audit rejects executed data directives and stale
  uncertainty markers on witnessed instructions and table reads.
* [The short read](../firmware/alternate-paths.md#when-the-cassette-runs-out-of-fields)
  exposes 11 П7 instructions and explains the zero reply slot at $328A.
  The four cassette recordings identify 41 previously unclassified
  table bytes, including $1552, $1F1F and $328A. The grammar ranges
  have observed readers. Their individual field meanings remain open.

The [typed program cases](../firmware/trainer-fields.md) add 36 sessions,
84 retired starts, 61 operand roles and 12 table reads at distinct new
slots. Five of those starts were still raw bytes in the previous source.
The remaining 79 confirm previously declared instructions. **array-io**
and **format-reversion** reach $31F6 and $0DF6 via the nonzero count at
$3D6A. **boolean-literal** reaches $2DB1 through an unnamed output field.
The source for each example, subsequent keys and expected output are in
[trainer-replays.json](../firmware/trainer-replays.json).

The [argument](../firmware/trainer-arguments.md) and
[scale](../firmware/trainer-scales.md) cases add 61 recordings to that
checkpoint, with 154 new instruction starts, 100 operand addresses and
51 table slots. Of the starts, 52 previously appeared as raw bytes. The
rest were static decodes. **power-within** calls $07AA, **pass-label**
enters $1F6E and **short-argument** calls $33D3 before restarting RUN.
Run `python3 -m tools.trainer_limits` to reproduce three excluded cases
that hit the invalid decimal input guard. Run `make firmware-digits`
for the separate register tests.

The [storage comparisons](../firmware/trainer-storage.md) and device
controls add another 32 trainer sessions, 18 retired starts, 16 operands
and ten table slots. Seven of the starts previously appeared as raw data.
All eight candidate entries from the 604-session comparison now have
witnesses. Other static instructions remain unvisited.

The [source editor](../firmware/trainer-editor.md) adds 22 sessions,
45 retired starts, 32 operand bytes and 39 table slots. Forty starts
were previously raw data. The length and character tables have separate
[checks](../tools/editor-algorithms.mjs) for masked selectors without
a read. Those checks add no audit coverage. Four DELETE examples verify
both the raw cursor sequence and the final text in the browser.

The [label and procedure comparisons](../firmware/trainer-transfers.md)
add 50 sessions. They reach 34 more declared instructions, 27 operands
and 18 table slots. To inspect the two decks that repeat the link scan,
run `python3 -m tools.computed_goto`. It checks matching circuit and
reference events and three cycles of 87 instructions in each deck. No
bounded run contributes to the totals above.

The [capacity checks](../firmware/capacity.md) add 12 trainer sessions
and three П7 sessions. The trainer reaches 12 more declared starts and
ten operand bytes. The last three instructions at $26F6–26FA replace
an out-of-range upper bound with $0E00. The П7 recordings add no new
instruction starts. They show how the closing quote can disappear
and predict the 180 writes in **quote-limit**.

### Keyboard Reset after a run

Open [the Reset dispatch in DAC](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=0100#machine-code).
Compare **reset-rerun** and **reset-read**. Both enter the ALGOL 9+3
program at power and reach STOP. The first run writes 12 00 00 01 at
$00D0. Both sessions then pulse S108 after the idle loop. The
[007-30 manual](https://djvu.online/file/7erjlkQ0PFdIe) identifies this
switch in appendix 1. The [logic-unit manual](logic-unit.md#hardware-and-execution)
distinguishes power at page zero from Reset at page one.

The circuit runner closes S108, checks a held-reset tick and releases
the switch. The native runner models the same page preset from the
keyboard contact. Both use a rebased trainer image. Offset $0100 here
corresponds to $4100 in the [combined 32 KiB fetch test](fetch.md).
The socket selection on a particular machine remains open.

* $0F16 still branches to $0F10. The switch intervenes before another
  POLL retires. There is no branch edge to $0100. The independent
  replay rejects an invented jump, a missing pulse or a pulse outside
  the idle loop.
* ACC zero indexes $0102. Its zero offset selects
  [$0F00](../firmware/trainer/0d_editor.asm#L300). The call there and
  [power entry $1642](../firmware/trainer/16_startup.asm#L75) both
  reach $1600. This clears the screen with $03. After Reset, command
  four at $0C06 waits for a new key.
* The first RUN supplies $4D. $1605 saves that byte in B0 and returns
  with ACC zero. $0F02 goes to $0F0E to clear console_mode. The
  initialization following the power call is skipped.
* In **reset-read**, DISPLAY now produces STOP, with no second assignment
  through $3F8E. In **reset-rerun**, a second RUN followed by DISPLAY
  executes the saved program and writes the same four bytes at $00D0.
  The totals are 113,323 and 121,312 retirements respectively.

These are modeled idle-boundary results. They establish neither reset
timing during an active transfer nor the routing of the front panel control.

### Printer selection without a reply

**printer-offline** uses the same 29 contacts as **f-printer**. Only
the reply from device 12 changes. The connected printer accepts
`WRITE(6,1)A` for A = 2 and prints `0.200000E+01`. With it disconnected,
the newline call at $09F9 tries a carriage return and a line feed
separately. Each selection at [$0C1F](../firmware/trainer/0c_console.asm#L50)
leaves W1 clear. $0C20 then takes $0C3B, clearing console_state at $86
and printer_echo at $62. The immediate $62 sent to the diagnostic routine
is a separate number, octal 0142. The CRT displays the error twice.
$0C43 clears console_mode and $0C45 returns to $09FB both times.

This run reaches the missing-device path before the ready poll.
It provides no evidence for slots $0C28 or $0C29 of that later dispatch.

## Run the investigation

Use the [restored build prerequisites](../firmware/README.md#reproduce-the-review)
and WASI SDK 34. If the restored workbook inputs are absent, this example
recovers them from a sibling DAC checkout. The browser build checks all
three expected SHA-256 digests before tracing.

```sh
python3 - <<'PY'
import json
from pathlib import Path
root = Path("build/compatibility")
root.mkdir(parents=True, exist_ok=True)
data = json.loads(Path("../dac/public/iskra-1256/machine.json").read_text())
for item in data["programs"]:
    if item["id"] in {"workbook-error", "workbook-fit", "bottles-adapted"}:
        path = root / (item["id"] + ".txt")
        if not path.exists():
            path.write_text("\n".join(item["lines"]) + "\n")
PY
export WASI_CC=/path/to/wasi-sdk/bin/clang
make firmware-audit
make firmware-search FIRMWARE_SEED=1256 FIRMWARE_COUNT=2048
cmp firmware/audit-runs.json build/firmware-audit/audit-runs.json
make firmware-audit-report
make test firmware-expanded RESTORED=1
```

The audit target writes baseline results. The report target replaces them
with the verified union and preserves the baseline in each byte record.
The search writes a candidate corpus under build without changing the
reviewed sessions. The default search profiles 2,048 inputs per image,
including both keyboard planes, arithmetic limits, editing, stored programs,
device commands, and mutations of the catalog and trainer programs.
It keeps new retirements, transfers and indexed reads, prefers shorter
inputs, and tries bounded chunk deletion. Operand coverage follows the
retired instruction. This procedure does not guarantee a global minimum.

The first search excluded 117 П7 inputs that did not finish at a keyboard
wait. The circuit runner supports 4 and 8 KiB. Searches at larger RAM
sizes must reproduce a gain at 8 KiB to qualify. Handwritten F01, jump, word, cassette, ENTIER and
FORTRAN probes supplement the search. Keep both jump outcomes and the
short example even when they share coverage. No promoted input forces a PC,
patches memory or bypasses startup. The verification target replays the
retained contacts on the functional and circuit models, checks the recorded
digest and retirement count, and exercises the browser build. A mismatch
fails verification. Inspect the first divergent trace in build/circuit/library.

Under build/firmware-audit, each image has bytes.csv, bytes.json, map.svg
and report.md. The latter lists next experiments for each unseen interval.
The role bits are 1 for a start, 2 for an operand and 4 for a table read.
Addresses in the address column are hexadecimal. Reference arrays contain
decimal ROM offsets. Edges cover observed control transfers, excluding
ordinary sequential execution. Witnesses use corpus order.

For DAC, publish the verified p7.json and trainer.json from this directory
as roles-p7.json and roles-trainer.json alongside the existing exhibit.
Copy the same build’s `build/browser/iskra.wasm` to `audit.wasm`.
The historical exhibit retains its original module and measurement reports.
Generate them from a committed checkout for permanent source links.
The panel verifies their digests and requires the same WebAssembly hash.

## From audit events to the instruction reader

Run `make firmware-reader RESTORED=1` with the same toolchain as the audit.
It regenerates the semantic recordings, listings, audit and browser replay
checks before joining them. The search keeps its smaller event set.
Each image's `effects.json` under `build/firmware-audit/` retains physical
read and write masks, device commands and an entry per conditional PC,
flag writer and tested bit. The last two fields of each flag row are a hit
count and a zero-based witness index in the audit run list. A store,
call or return can separate a writer from its test. The builder checks
counts against visits and each decision against the recorded successors.

The [reader guide](../firmware/reading-paths.md) describes the separate
instruction replay. Publish the two enriched semantic JSON files with
their matching audit maps. Keep the path and RAM files whose hashes those
reports reference. A byte map by itself carries no machine state.
