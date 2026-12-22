# From a keypress to 12

One small calculation, followed from the keyboard through translation,
arithmetic and display in both ROMs. In DAC, **Follow execution** opens the
same milestones for [П7](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=0375#machine-code)
and [the trainer](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=0640#machine-code).
The [replay builder](../tools/journeys.py) checks the observations below.
RAM addresses hold for the indicated programs.

## П7

The probe enters these two lines, then presses СЧЕТ.

```text
1 9+3=>А00
2 ПЕЧАТЬ(А00,)
```

```mermaid
flowchart LR
  key["Keyboard"] --> pool["Expand key"]
  pool --> grammar["Translate line"]
  grammar --> store["Program in RAM"]
  store --> eval["Decimal arithmetic"]
  eval --> var["А00"]
  var --> format["ПЕЧАТЬ"]
  format --> crt["Device 5"]
  eval -->|zero divisor| error["ОШИБКА 25"]
  error --> crt
```

1. **Input.** The [keyboard map](p7/02_keyboard.asm) at $0200 mixes single
   characters with expansion codes. The [editor](p7/03_editor.asm) uses $0400
   to find the start of each multi-character expansion at $0300. At $0375,
   ACC is zero. B4 indexes the pool and A5 receives the character. The caller
   at $04AF decrements B5. The next-character path increments B4 at $0447.
   In this recording the only pool reads are $0302–03 for `=>`, $0366–6B for
   ПЕЧАТЬ and $033A–3E for СЧЕТ followed by a space.
2. **Translation.** [The grammar](p7/2a_translation.asm) uses $2A20 to select a
   table page. The writer at $2C26 checks bounds, stores B5 through BD:A7
   at $2C2B and retreats. Watch the writes to $0FFF, $0FFE and $0FFD on the
   4 KiB machine. The two digits give $29 and $23. Changing only the operator
   changes the middle token as shown below. This observation covers the tested
   single digits. For a string, follow $2C95 and $2C9F in `manual-strings`.
3. **Evaluation.** [The interpreter](p7/14_interpreter.asm) dispatches at $1590.
   The addition reaches BCDADD at $167B. [The result path](p7/16_arithmetic.asm)
   writes five bytes through $1791. А00 begins at $049B in this configuration.
4. **Output.** The entry at [$20ED](p7.asm) selects [the formatter](p7/34_format.asm)
   at $3416. The result digits in this run pass through $3148 to device 5,
   command 9. The CRT reads `12.000000`. The prompt returns to the keyboard loop.

|Input|Grammar destination from $2B1F|Token|Destination from $1590|А00 in increasing RAM order|
|---|---|---|---|---|
|9+3|2BCE|14|159A|01 00 00 00 12|
|9−3|2BCB|15|159E|00 00 00 00 60|
|9×3|2BC8|16|15A2|01 00 00 00 27|
|9/3|2BC5|17|15A6|00 00 00 00 30|

**Number layout.** Compare `3−9` with `9−3`. Only the first byte changes,
from $00 to $80. For `9.1+3` the bytes are `01 00 00 10 12`. These examples
support a sign and exponent followed by packed digit pairs, least significant
pair first. The indexed π program writes `00 26 59 41 31` eleven times.
Each successive variable starts five bytes lower. А10, А15 and А20 start at
$0469, $0450 and $0437. This formula depends on the selected workspace.

**Errors.** [Table 16 on printed pp. 145–146](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
names the conditions. The [increment ladder](p7/10_decimal.asm) shares tails.
An empty ВЫВОД П enters $13DC from $00BC with ACC zero. Sixteen increments
and the five at $0710 give 21, meaning no program in memory. Division by zero
enters at $13D8 and crosses $13DC with four already in ACC. Read BE after
$0715 to distinguish the two. A visit to an intermediate label alone cannot
identify the error. The manual errors recording produces 1, 25, 28 and 28.

**Temporary RAM.** In `manual-convert`, [$00C9](p7/00_startup.asm) saves A2
and B3 through [$3DA0](p7/39_scientific.asm), keeps A1 in B3, reads the count
minus one into A6 and calls $3DAD to restore the saved pair. $72 and $73
belong to this operation only until the restore. Other paths use $72 for a
device number, an operand selector or a transfer limit.

## Trainer · FORTRAN IV and ALGOL 60

These are two front ends in the same П10 + П9 image. Compare `f-add` with
`a-add` at **Arithmetic** and **Assignment**.

|Stage|FORTRAN IV|ALGOL 60|
|---|---|---|
|Statement|A=9+3|A:=9+3|
|Output request|WRITE(7,1)A and FORMAT(F8.1)|ВЫВОД(A)|
|Arithmetic dispatch|$0854 → $038A|$0854 → $038A|
|Packed decimal addition|$03CE|$03CE|
|Destination|$00DC–DF|$00D0–D3|
|Bytes|12 00 00 01|12 00 00 01|
|Display|12.0|A=12.0000|

- **Translation.** The [translation cursor](trainer/16_startup.asm) at $68/$69
  selects a page and byte via $1647. Follow [pointer nine](trainer/20_pointers.asm)
  at $21EB and [expression token lookup](trainer/32_expressions.asm) at $3949.
- **Arithmetic.** A0's upper nibble at [$0854](trainer/06_arithmetic.asm)
  selects [$038A](trainer/01_runtime.asm) for both addition and subtraction,
  $0302 for multiplication and $0334 for division. In the 9−3 recording
  BCDSUB at $03EA leads through $03F7 to $0640. The loop skips leading zero
  bytes by subtracting two from B2 and one from A0. When just the high digit
  is zero, it subtracts one from B2 and copies the low digit to a high position.
- **Assignment.** [The copy loop](trainer/3d_translator.asm) at $3E4F writes
  through A1:A2 at $3E55. The final store at $3E83 appends B1. These two
  declarations use three digit bytes and one trailing exponent byte.
  Decimal storage order and size differ from the П7 examples.
- **Output.** The trainer sends characters through [$0C38](trainer/0c_console.asm).
  The destination addresses above are observations for these exact declarations.

## Reading offsets and text

|Use|How the target is formed|
|---|---|
|П7 expansion descriptor|Low seven bits of the directory byte select a character in page $03. Bit seven adds one character to the base length.|
|Trainer console token|For $BE–$FC the length comes from $0B73–B1 and the full offset from $0BBD–FB. Tokens through $EE select page $0A. Higher tokens select $0B.|
|Indexed jump|The instruction supplies the destination page. The selected byte in its own page supplies the low address.|

The [console dictionary](trainer/0a_tables.asm) packs overlapping words.
EDIT begins on the final E of TRACE and TRAN begins on the final T of EDIT.
The length and offset entries show the entire spelling. The text pool stores
only the additional characters. [Function names](trainer/28_execution.asm)
form a separate pool at $2B00. The low nibbles of the following 15 bytes
give their lengths. The meaning of the upper flag is still open.

See [Unicode directives](../docs/assembly.md#encoding-text) for the distinction
between visible characters and stored bytes.

## Four shorter paths

### Message calls

[ЛИСТ](p7/1a_prompts_math.asm#L36), ОСТАНОВ and ОШИБКА share
[message builders](p7/03_editor.asm#L521) with several entries. The entry
address selects the length and offset, so the first instruction alone cannot
tell you the length.

|Caller|Length entry|A4|Offset entry|B4|Text starts at|
|---|---|---:|---|---|---|
|ЛИСТ|$052A|17|$0534|$12|$0512|
|ОСТАНОВ|$052E|7|$0532|$23|$0523|
|ОШИБКА|$052E|7|$0539|$00|$0500|

With ACC zero, `set_free_memory_message_length` adds 6, 3 and 1 before
falling into `set_short_message_length`, which adds another 7. Both paths
store through the local role of A4, `message_length`. ОСТАНОВ skips the
17 characters of the free-memory message before adding the shared 18-byte
prefix. The [jump messages](../docs/firmware-audit.md#reproduce-both-jump-messages)
use the same builders. Trainer [diagnostic digits](trainer/0d_editor.asm#L81)
are octal.

### Initialization into the prompt

[start_next_numbered_line](p7/00_startup.asm) at $01C1 calls
[initialize_program_cursor](p7/1e_display_adc.asm) at $1E90, where BANK selects
the reconstructed $23E3 helper. The shared entry at $1E93 accepts direct calls
too. It takes A7 from ACC and BD from `ram_limit`. ST clears ACC, so $1E97 calls
[set_line_number](p7/02_keyboard.asm) with zero. The same setter is also reached
by falling through $02F5 with one. The return through $1E99 allows $01C3 to
increment the line number. The caller then falls through to `enter_prompt`.
There is no paired return for $01C1 in these runs.

### A name recovered from two runs

In ЛИСТ the call at $1A33 enters [binary_to_packed_decimal](p7/1a_prompts_math.asm).
With no stored line BF:BE contains $0B60 (2912) and the returning A2:A0 contains
$2912. Adding one four-byte line changes those values to $0B5C and $2908. The
loop at $1A57 counts down the binary pair, incrementing packed decimal nibbles
and carrying at ten. The same helper also receives the line number at $1A95.

### The operator ladder

In [operators](p7/38_operators.asm) the four instructions 3865–3868 execute once
each in a program without arithmetic. Adding 9+3 adds one visit to all four. With
9-3, 9*3 and 9/3 the extra visits start at 3866, 3867 and 3868 respectively. The
final store uses cell 06, which also serves the editor. 16BD in the
[interpreter](p7/14_interpreter.asm) is a shared arithmetic tail, and 15A6 calls
[division](p7/10_decimal.asm) at 100E.

Under both [trainer languages](trainer/32_expressions.asm), 32F4 distinguishes
multiplication and 38FA division in these probes. 32F8 also runs for
multiplication. Watch 00D5 and П7 1C00 for the matching sign isolation on B3.
