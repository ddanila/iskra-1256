# Which Iskra ROM bytes actually ran?

This audit records, for every byte of both ROMs, whether a session executed it
as an instruction, consumed it as an operand or read it as table data, and
which session did so first. [Open the DAC map](https://ddanila.github.io/dac/iskra-1256.html#rom-audit)
to inspect a byte and replay its witness, or [run the investigation](#run-the-investigation)
for the totals in `build/firmware-audit/<image>/report.md`.

The first sections follow individual discoveries. [Source decisions](#source-decisions)
explains how evidence turns into assembly boundaries. The
[trainer ROM investigation](trainer-rom.md) covers bytes that never ran.

## Observations

Count the union of the three roles to measure byte coverage. A new role for a
byte already seen leaves that total unchanged, as at П7 $37C9 and trainer $0808
and $0950. At trainer $0B01 the TABLE instruction can even read its own opcode
as a character.

A retirement proves that this emulator completed the instruction. We infer
the second byte from the instruction width, wrapping within its 256-byte
page. A table observation records the actual slot read. These roles can
overlap. Static targets, failed polls and bytes merely decoded by the
assembler do not count as executed instructions.

The emulator guards missing П7 bytes even when nearby reconstructed
instructions run. The two CPU models share the image, so agreement
cannot recover the historical values of missing bits.

## Store and reload a string

Use a blank virtual cassette and 4 KiB of RAM. This is session
`p7-string-rewind`, also in the [media regression](../tests/test_media.py).

```text
"TEST"=>СА01
ВЫВОДА(,СА01,1)
F04(2)
ВВОДА(,СА02,1)
ПЕЧАТЬ(СА02,)
```

The native run retires 472,953 instructions. The circuit comparison
matches the display, checkpoints, final RAM and both 256-byte zones.
This replay revealed instructions previously marked as data. At $1F70 the
selector 2 reads $1F74 and enters $1F75. The reconstructed calls at
$20E4 and $20DE reach $3677 and $3600. See the [copy loop](../firmware/reading-paths.md#follow-a-cassette-field-in-both-directions).
The string tag $2F bypasses the numeric path at $3610. This example
cannot establish the bytes taken by numeric input or the behavior of
a physical cassette drive.

## Follow the two word lookups

The DAC map shows both pairs under **Compare listings** (П7) and
**Compare PAUSE and STOP** (trainer). Each run starts from reset with 4 KiB.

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
* Every declared П7 text byte now has a witnessed read. Undiscovered strings may still exist.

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

Reproduce both word lookups with `make firmware-words`, or repeat the directed
search with `make firmware-word-search TARGET=pause` or `TARGET=print`.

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
**ВЫПОЛНЕН** and skips the label.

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

Run `make firmware-completion` for all three native checks.
Both the prefix `НЕ ` and the
shared suffix have witnessed reads. Omitting the start number also
exercises the instructions at $059E–05A5. The comparison with $12 succeeds
and $05A5 supplies 2 for A3.H.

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

A complete lookup starts at $0CE7, reads the length via $0B71 and the offset
via $0BBB, then reads each successive byte via $0A07 or $0B01. The editor also
calls the length helper from $25B9 to measure width. Counting those reads or
marking every string overlapping a visited byte would inflate coverage.
`make firmware-dictionary` writes the first complete lookup per entry to
`build/firmware-words/dictionary.md`.

### END OF FILE

Start with 4 KiB and an empty virtual cassette, then press TAPE once
(contact $27). The trainer prints `!0020 TAPE` followed by
`!0022 END OF FILE`. Both CPU models agree through the final keyboard
wait at 1,366,056 retirements. The browser repeats the result in
`dictionary-eof`. With the cassette disconnected, both models print
`!0143 ERROR` after 3,058 retirements.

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
has a 256-byte service inferred from П7. Both processors use that
service in this comparison. The [separate П12 model](../firmware/trainer-block.md)
uses the command and data selection in the [logic-unit manual](logic-unit.md#cassette-interface).
It also reaches END OF FILE after a nonzero, verified block. The
message alone cannot identify the physical end of a recording.

| Additional native control | Observation |
|---|---|
| TAPE twice on empty media | Two EOF messages, 2,732,332 instructions |
| RECORD on empty media | !0145 ERROR after 12,369,059 instructions |
| RECORD then TAPE | Polling at the second contact's 20 million instruction limit |
| One zero zone, a two-zone П7 save, two consecutive saves or a save missing its final zone | Still polling at the limit. The adapter reports busy after 256 bytes |
| Save missing one byte | Host rejects the partial zone before boot |

A П7 save is a format control. No verified trainer recording is available
here, so an exhausted valid trainer file remains untested.

### How the trainer prints PR

[Replay `token-tail-pr`](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=0B94#machine-code)
from entry **$DF · PR**. The final screen ends in `FUNCTION )` and
`!0003 RUN`. PR scrolled past much earlier.

The [input](../tools/token_tail.py) passes a bare parameterless F
and then an unassigned A. After the class mismatch, the [name scan](../firmware/trainer-links.md#a-missing-name-prints-pr)
starts at the end of the name. The equality test comes after a read
and an advance. Only a full 16-bit wrap brings the cursor back.
The firmware treats a byte of an address as the token $DF.

| Step from power on | Event in token-tail-pr |
|---|---|
| 91,138 | $223F stores $DF at $0E1E during translation. |
| 264,041 | $2A7A branches to $2A7F. |
| 705,581 | The name scan reads $DF at $0E1E. |
| 705,589 | $2188 enters the encoded character routine at $0CAE. |
| 705,597 | $0B71 reads length $02 at $0B94. |
| 705,607 | $0BBB reads offset $9C at $0BDE. |
| 705,619 and 705,690 | $0A07 reads $50 and $52 from $0A9C and $0A9D. |
| 705,672 and 705,743 | Device five receives P and R. |
| 8,797,054 | The full replay reaches the keyboard wait. |

The ` PROGRAM ` token $E0 starts at $0A9B and shares these letters.
Contact $63 expands PROGRAM. Contact $DF means shifted $5F and
produces ARRAY ($F3). Neither keyboard plane contains $DF. The
earlier native search with seed 1256 and a 200,000-instruction cap
missed this lookup. The diagnostic itself comes after that limit.

**Beyond the directory.** Add a space after each PROCEDURE contact
and put 28, 29 or 30 spaces after `REAL A;`. This changes the low
address byte at $0E1E to $FD, $FE or $FF respectively. The gate at
$0CAE accepts all three. The length reader adds $B5 modulo 256,
the offset reader subtracts one. Both read on page $0B.

| Replay | Length byte | Offset byte | Text starts at |
|---|---|---|---|
| **token-tail-fd** | $0BB2 → $23 | $0BFC → $31 | $0B31 |
| **token-tail-fe** | $0BB3 → $EE | $0BFD → $01 | $0B01 |
| **token-tail-ff** | $0BB4 → $46 | $0BFE → $30 | $0B30 |

These slots are [instructions and operands](../firmware/trainer/0a_tables.asm).
In **token-tail-fe** even the TABLE and RET at $0B01–02 supply
character bytes. The last ordinary directory entry remains CALL
at $FC. The audit checks the number of reads at $211C, the exit
after the wrap and the actual table accesses. Static range checks
in the reader do not add coverage.

`python3 -m tools.token_tail` compares bus events around these reads, and
`python3 -m tools.argument_scans` the related address-zero scans.

## RECORD and automatic verification

This is the behavior of the logical 256-byte adapter as of
revision `356078b`. It cannot complete a trainer round trip. To save a program
and run it in a fresh machine, use [the П12 experiment](../firmware/trainer-block.md).

| Session | Contact | Last line | Retirements |
|---|---|---|---:|
| dictionary-disconnected | $27 | !0143 ERROR | 3,058 |
| dictionary-eof | $27 | !0022 END OF FILE | 1,366,056 |
| cassette-record | $29 | !0145 ERROR | 12,369,059 |

One press of RECORD produces `!0021 RECORD` and starts three write
and readback attempts. The native and circuit logs agree through the
last keyboard wait, including RAM and the bytes left on the cassette.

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
| $1566, status 0 | $156A | `p12-interface` loses the interface after six answered requests. `p12-drive` loses readiness earlier and bypasses this slot. |
| $1567, status 1 | $155B | `p12-load-fortran` repeats once for every read and completes. |
| $1568, status 2 | $156F | Both adapters reach this slot. Compare IN at $158F with `p12-load-algol`. |
| $1569, status 3 | $156C | `p12-leading` rejects the first frame and `p12-separator` rejects frame 27. |
| $15AF, W2 clear | $15B1 | `p12-record-algol` verifies $60 against $60. |
| $15AF, W2 set | $156C | `p12-checksum` compares the changed $61 against $60. |

[The checksum walk](../firmware/trainer-block.md#why-display-works-after-0145)
explains why the last subtraction sets W2 even when the arithmetic
result is zero. Compare [the drive manual](cassette.md#evidence)
with [the interface table](logic-unit.md#cassette-interface) before
interpreting the media. These trials test a logical stream and
explicit reply sequences. They leave the physical zone format open.

### Reproduce the cassette investigation

`make firmware-cassette-search` explores the short adapter and
`make firmware-cassette-verify` replays the retained controls on the circuit
and runs [the П12 comparison](../firmware/trainer-block.md#reproduce-the-comparison).
No run supplies a PC, patches RAM or forces device replies.

Reading back a trainer-generated zone hits the 20 million instruction limit per
contact. After the first 256 bytes the adapter stays busy, and a queued second
TAPE contact is never consumed. Protected RECORD leaves the medium empty and
first mismatches at RAM $0026. The timed transport gives the same final
diagnostics as the instant adapter.

Each case under `build/firmware-cassette/` has an aggregate `events` file and a
`transfer` trace. The trace columns are:

- PC and successor, in hexadecimal. The rest are decimal.
- Input ACC with W1/W2 in bits 8/9, then output ACC.
- Stack depths, device input and output.
- Last RAM address (65536 if absent) and value, A4, A5 and media position.

Detailed rows stop at 150,000. Rows C, D and T summarize all commands,
dispatches and the final media state.

## Source decisions

The [boundary manifest](../firmware/audit-boundaries.json) records newly
decoded starts. The assembler verifies the remaining boundaries against the
prior hashes, and both images and their validity masks must be unchanged.
Unseen regions also contain plausible static instructions, tables and text.

**A table read alone cannot establish an instruction boundary.** An observed
start needs a retirement, and every such start has an instruction in the
sources. The audit rejects executed data directives and stale uncertainty
markers on witnessed bytes.

One byte can hold several roles. The listing in
`build/firmware-audit/<image>/listing.asm` marks these `executed + table`. The
stock listing and DAC say `audit + table` when only the audit manifest supplies
the width.

| Byte | Roles |
|---|---|
| П7 $37C9 | Operand of the branch at $37C8 in catalog-manual-delimiter, dispatch slot at $37BA in p7-318. Intent unknown |
| Trainer $0808 | Operand of the branch at $0807, and SUB B2 when a [negative ENTIER](../firmware/alternate-paths.md) enters it by the call from $0949 |
| Trainer $0950 | Operand of the jump at $094F, and an instruction entered from $0902 in the [integer-real replay](../firmware/alternate-paths.md#integer-assignment) |
| Trainer $0B01, $0B02, $0BB2, $0BB4, $0BFC, $0BFD | Instructions that also supply [dictionary bytes](#how-the-trainer-prints-pr) |
| Trainer $1680…$1684 | Grammar records, and instructions after a [changed COMMON cursor](../firmware/trainer-grammar-faults.md) |
| Trainer $3935 | A CALL with [both bytes also read as priorities](../firmware/trainer-operands.md#a-call-made-of-priorities) |

Sessions that extended the map elsewhere:

- П7 p7-942 reads two additional slots at $3810–3811 and runs the save and
  shift paths at $382F and $384E. p7-593 reaches the statement setting at $19BE
  and p7-1236 the bank change at $2DFD.
- In the trainer, WRITE(7,1) with 1FORMAT(5HHELLO) exposes the counted field
  loop at $3480. 1FORMAT(2(5HHELLO)) additionally visits the repeat paths at
  $3436 and $3444.
- **array-io** and **format-reversion** reach $31F6 and $0DF6 via the nonzero
  count at $3D6A. **boolean-literal** reaches $2DB1 through an
  [unnamed output field](../firmware/trainer-fields.md).
- **power-within** reaches [$07AA](../firmware/trainer-scales.md),
  **pass-label** $1F6E and **short-argument** [$33D3](../firmware/trainer-arguments.md)
  before RUN restarts.
- [The short read](../firmware/alternate-paths.md#when-the-cassette-runs-out-of-fields)
  explains the zero reply slot at $328A. The cassette runs also read $1552 and
  $1F1F. The grammar ranges have observed readers, but individual field
  meanings remain open.

An input may contribute coverage even if it ends in a diagnostic. Bounded runs
and directed register checks stay outside the totals, including the computed
jump and capacity checks and **repeat-below**, which reaches the decimal guard
after 153,461 matching instructions.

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
  [$0F00](../firmware/trainer/0d_editor.asm#L317). The call there and
  [power entry $1642](../firmware/trainer/16_startup.asm#L90) both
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
leaves W1 clear. $0C20 then takes $0C3B, clearing printer_state at $86
and printer_echo at $62. The immediate $62 sent to the diagnostic routine
is a separate number, octal 0142. The CRT displays the error twice.
$0C43 clears console_mode and $0C45 returns to $09FB both times.

### Busy and fault replies

The [015-30 comparison](../firmware/printer.md) reaches $0C28 in
**paper-report-fault** and $0C29 in **paper-report-busy**. The optional `daro`
field supplies two counts of busy polls and a paper fault flag. In the terminal,
attach a printer file and set `ISKRA_DARO=2,2,0`. Omit it for the original
always-ready device.

### Bounded circuit recordings

Some programs enter a repeatable loop, and others reach a new table slot just
before a long scan. Neither returns to a keyboard wait, so the completed-session
audit cannot count them. A bounded recording keeps the evidence anyway:

- [The case generator](../tools/trainer_prefixes.py) holds the exact contacts,
  the read step, reader, slot, next PC, final step and, for TABLE, the loaded
  byte including zero.
- The native recorder stops at that boundary from the same power-on state and
  4 KiB as the circuit. A missing key, early wait, unexpected dispatch or
  mismatched state rejects the case.
- The native recording includes every instruction. The detailed circuit
  comparison begins before the selected operation.
- For a repeated state the boundary includes two complete passes and the first
  retirement of the next.
- For a guard, both models also attempt the next fetch. Its opcode and address
  identify where the evidence ends.

DAC shows these under the **Bounded recordings** filter, apart from the audit
edges, counts and flags. Branch exits seen only here are in `prefixOutcomes`.
For example, [RETURN in an open DO](../firmware/trainer-return.md) reaches $2DAA
from a branch that also occurs in completed sessions. Every bounded retirement
must still match a source width in
[bounded-boundaries.json](../firmware/bounded-boundaries.json).

A selected destination can be unlisted even when the dispatch itself retired
correctly. At [$3501](../firmware/trainer-tags.md) the listing contains PAGE
under the CALL operand although no completed session enters it.

## Run the investigation

Prepare the [restored inputs](../README.md#native-firmware-research). The
commands need native C and Node, but no DAC checkout or WASI SDK.

```sh
make firmware-audit          # baseline
make firmware-search FIRMWARE_SEED=1256 FIRMWARE_COUNT=2048
cmp firmware/audit-runs.json build/firmware-audit/audit-runs.json
make firmware-audit-report   # verified union, keeps the baseline per byte
make test firmware-expanded RESTORED=1
```

The search mutates the catalog and trainer programs on the fast C core and
writes a candidate corpus under `build/` without changing the reviewed sessions.
It keeps new retirements, transfers and indexed reads, prefers shorter inputs
and tries bounded chunk deletion. It does not guarantee a global minimum.

The first search excluded 117 П7 inputs that did not finish at a keyboard wait.
The circuit runner supports 4 and 8 KiB, so searches at larger RAM sizes must
reproduce a gain at 8 KiB to qualify. No promoted input forces a PC, patches
memory or bypasses startup. Verification replays the retained contacts on the
functional and circuit models and compares the digest and retirement count.
After a mismatch, inspect the first divergent trace in `build/circuit/library`.

In `bytes.csv` the role bits are 1 for a start, 2 for an operand and 4 for a
table read. The address column is hexadecimal, but reference arrays contain
decimal ROM offsets. Edges exclude ordinary sequential execution. Witnesses use
corpus order.

## From audit events to the instruction reader

`make firmware-reader RESTORED=1` joins the semantic recordings, listings and
native audit. Each image's `effects.json` under `build/firmware-audit/` retains
read and write masks, device commands and an entry per conditional PC, flag
writer and tested bit. The last two fields of each flag row are a hit count and
a zero-based witness index in the audit run list. A store, call or return can
separate a writer from its test.

A byte map by itself carries no machine state. The
[reader guide](../firmware/reading-paths.md) describes the instruction replay.

## Publish to DAC

From a committed checkout with the [browser toolchain](../README.md#museum-browser-build),
run `make firmware-export WASI_CC=/path/to/wasi-sdk/bin/clang`. It replays the
retained contacts in WebAssembly and checks the catalog, revision and module
digest before writing DAC copies of the maps.

Copy these to DAC’s `public/iskra-1256/`:

- `roles-p7.json` and `roles-trainer.json` from `build/browser/`. Both must
  identify the same WebAssembly binary.
- `iskra.wasm` from the same directory, renamed `audit.wasm`. Keep the
  historical exhibit and its measured module intact.
- The two enriched semantic JSON files with their matching audit maps, and the
  path and RAM files whose hashes those reports reference.

## Regenerating keyboard traces in DAC

`make browser-trace WASI_CC=/path/to/wasi-sdk/bin/clang` produces
`build/browser/trace.wasm` and [compares it](../tools/check-browser-trace.mjs)
with the native terminal, row by row, on both ROM sets. Copy it to DAC's
`public/iskra-1256/` when refreshing the recorder. The exhibit and the audit
retain their own modules.

The [adapter](../cosim/browser_trace.c) starts a fresh functional CPU and stops
at keyboard waits. It shares its [instruction row](../cosim/journey_row.h) with
the terminal. The shadow RAM also tracks successive writes during one decimal
instruction.

DAC's Pages build replays candidate keyboard inputs against the original
exported paths, and only an exact match can replace the rows with a recipe. A
browser replay reproduces a recorded functional run. Circuit agreement still
comes from the independent audit.
