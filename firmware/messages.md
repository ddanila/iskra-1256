# Which routine spells a message?

Both ROMs store their words as separate strings and join them when needed.
These recordings follow a word from the key that asks for it to the bytes
that spell it. Each starts from reset with 4 KiB. The
[audit](../docs/firmware-audit.md) explains what counts as an observed read.

## Two word lookups

The DAC map shows both pairs under **Compare listings** (П7) and
**Compare PAUSE and STOP** (trainer).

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
  [grammar spelling](p7/24_grammar.asm) is read on ПУСК.
  Both runs reach $28A3 via $2A42 and $28DE. With the suffix present,
  A0 advances from $A3 through $AA as B9 counts down from 8 to 1.
  Grammar state is 1 and B4 holds $AB. Six letters occupy $28A3–28A8,
  followed by $80 and $09. Without the suffix the parser leaves this
  record after the first letter.
* At $06F3 the listing branches to $06FB and calls
  [the output routine](p7/00_startup.asm) at $01D3.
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
  [the poll handler](trainer/0d_editor.asm) takes
  $0F47 → $0F1C before the normal key lookup at $0F4A. The sum
  1 + 2 + 2 + 8 is 13 (octal 15). $0F21 calls $0D89 and the $BD bias
  produces $CA in B6 at $0D8E. BUST enters one byte earlier at $0F1B.
* $0DAF calls $0CE7. The [dictionary](trainer/0a_tables.asm)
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
   $91 at [the selector](p7/18_input.asm). Dispatch at
   $181D uses slot $1820 and enters $1827 with ACC zero.
2. Subtracting 1 borrows. BW2 at $1828 falls through to $182A.
   [The routine at $1A45](p7/1a_prompts_math.asm) calls
   $0540, then $052C for 3 + 1 + 7 characters and $0537 for offset 7.
   Subtracting zero sets W2 and selects $182E instead. Its routine
   enters $052D for 1 + 7 characters and $0536 for offset 3 + 7.
3. Both paths use [the copier at $054B](p7/03_editor.asm)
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

### How the trainer prints PR

[Replay `token-tail-pr`](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=0B94#machine-code)
from entry **$DF · PR**. The final screen ends in `FUNCTION )` and
`!0003 RUN`. PR scrolled past much earlier.

The [input](../tools/token_tail.py) passes a bare parameterless F
and then an unassigned A. After the class mismatch, the [name scan](trainer-links.md#a-missing-name-prints-pr)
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

These slots are [instructions and operands](trainer/0a_tables.asm).
In **token-tail-fe** even the TABLE and RET at $0B01–02 supply
character bytes. The last ordinary directory entry remains CALL
at $FC. The audit checks the number of reads at $211C, the exit
after the wrap and the actual table accesses. Static range checks
in the reader do not add coverage.

`python3 -m tools.token_tail` compares bus events around these reads, and
`python3 -m tools.argument_scans` the related address-zero scans.
