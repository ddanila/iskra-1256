# Where things are in the two interpreters

A map from questions to source modules, followed by two worked examples
(expression priority and a three-digit array bound) and the entry points
whose role is easy to mistake. Names are modern interpretations. “Observed”
describes an emulator run.

## Find a subsystem

|Question|П7|П10 + П9 trainer|
|---|---|---|
|How does execution begin?|[RAM test and prompt](p7/00_startup.asm) at 0000|[Reset dispatch](trainer/00_decimal.asm) to [boot](trainer/16_startup.asm) at 1640|
|Where does a key become text?|[Contacts](p7/02_keyboard.asm) at 0200, [expansions](p7/03_editor.asm) at 0400|[Contact maps](trainer/0d_editor.asm) at 0E00 and 0E80, [console spellings](trainer/0a_tables.asm)|
|How does the parser advance?|[Grammar](p7/24_grammar.asm) and [program emission](p7/2a_translation.asm)|[Input translation](trainer/10_translation.asm) and [page selection](trainer/16_startup.asm)|
|What holds a program position?|[Descending cursor](p7/09_program.asm) and [statement window](p7/14_interpreter.asm)|[Pointer pairs and stack](trainer/20_pointers.asm)|
|How is a variable addressed?|[Target and operand handling](p7/1a_prompts_math.asm)|[Array bound](trainer/23_workspace.asm), [pair transfers](trainer/28_execution.asm)|
|How are numbers represented?|[Decimal helpers](p7/10_decimal.asm), [arithmetic](p7/16_arithmetic.asm) and [functions](p7/39_scientific.asm)|[Runtime](trainer/01_runtime.asm), [normalization](trainer/06_arithmetic.asm), [expressions](trainer/32_expressions.asm) and [result transfer](trainer/3d_translator.asm)|
|What reaches the CRT or printer?|[Input](p7/18_input.asm), [display](p7/1e_display_adc.asm), [output](p7/30_output.asm) and [ПЕЧАТЬ](p7/34_format.asm)|[Printer gate, CRT and token expansion](trainer/0c_console.asm)|
|How does a tape transfer work?|[Statements](p7/20_statements.asm), [commands](p7/32_tape.asm), [variable transfer](p7/36_media.asm) and [program transfer](p7/3f_cassette.asm)|[Block transfer](trainer/10_translation.asm), a separate protocol [described here](trainer-block.md)|

A register name applies within one routine. A1 is `tens_units` in the array
example below and the source pointer in `copy_pointer`. Direct RAM offsets
need the same care. In П7 the pair $31/$32 holds a scan position at $1400,
while at $0A20 $31 saves B5 across a helper call. Follow the
[П7](p7/memory.inc) or [trainer](trainer/memory.inc) aliases to their
instructions before assigning a lifetime.

## Trace an expression from the keyboard

Set B to 9 and compare four programs. In П7 the variable is А01 and the
answer goes to А00. The trainer versions use real constants and print A.
In DAC open **Compare program paths**.

|Expression|Output|What changes|
|---|---:|---|
|(B+3)×2|24|Baseline grouping|
|(B−3)×2|12|Only the sign changes|
|B+3×2|15|Multiplication takes precedence|
|(B+3.5)×2|25|Same operators with a fractional literal|

### П7 turns signs into tokens

The reader at $25FD scans the [grammar records](p7/24_grammar.asm) from
$2530. It encounters the spelling at offset 3. The byte at offset 5 is the
token. For minus it can leave the first record after $2533, then read
$2537–$253D.

|Spelling|Record|Token|Last byte|
|---|---|---|---|
|+|$2530|$14|$AC|
|−|$2537|$15|$AB|
|×|$253E|$16|$AA|
|÷|$2545|$17|$A9|

In the grouped sign pair, $2C2B writes $14 or $15 to RAM $0FFB. Later
[the interpreter](p7/14_interpreter.asm) dispatches at $1590, to $159A for
addition or $159E for the sign change. The four final record bytes sum with
their respective tokens to $C0. Their purpose remains open.

### The trainer compares two priorities

In [the expression reader](trainer/32_expressions.asm) the input lookup at
$394D saves the incoming priority in A6. A5 holds the stacked selector.
$3957 looks up the stack priority and $3958 subtracts A6. $3959 takes the
stacked path at $399C on greater **or equal**. Otherwise $395B restores the
pointer.

|Operation|Slot|Priority|
|---|---|---:|
|+ and −|$392B and $392D|9|
|× and ÷|$392A and $390F|10|

Division uses selector $0F here. Indexing the table by the printable slash
would give $392F and the wrong priority. Both trainer languages use the same
reader. The Euclidean algorithm for 48 and 18, which prints 6, and 20
bisections for √2, which print 1.41422, repeat the comparison in loops.
In the grouped example the sign byte, $2B or $2D, is written by
$223F at $0FF6 in ALGOL and $0FF8 in FORTRAN. These addresses move with the
program.

### Pointer pairs in the trainer

Pointer pairs from $66 upward hold the high byte first. At $2038 the high nibble
of a selector chooses an offset from `pointer_0_low` and the low nibble advances
the selected byte. A carry increments the preceding byte. $2049 is the borrow
counterpart. Program layout changes with the input, so an address such as $0FF6
that a pointer reaches should not get a global variable name.

## Follow a three-digit array bound

The [decoder at $2300](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=2300#machine-code)
turns a packed bound into a binary pair at $7E:$7F. Compare 257 with 123 in
this FORTRAN program. Both store 12 in the final array element and print it.

```text
PROGRAM
DIMENSION X(257)
X(257)=9+3
WRITE(7,1)X(257)
1FORMAT(F8.1)
STOP
END
```

At $2312, B2 holds the digit count minus one. The routine clears the high
result byte and dispatches by B2. With one digit, $231E takes the high
nibble of RAM[$07]. With two, $2325 takes the entire byte. With three,
$2332 forms a new pair from the low digit of $07 and the high digit of $06.

The six repeated subtractions at $2329–232E are the key. Packed $57 has
the integer value 87. Subtracting the high digit six times gives 57.
The two parallel rows at $2300 and $2309 hold the low and high bytes of
100 through 900. The hundreds digit minus one selects the column.

|Bound|Packed pair|High / low slots|Addition in hex|Result at $7E / $7F|
|---|---|---|---|---|
|123|$23|$2309 / $2300|$64 + $17|$00 / $7B|
|257|$57|$230A / $2301|$C8 + $39|$01 / $01|

Only the second example takes the carry branch to $234E. The tests cover
every column. On the 4 KiB configuration the tested bounds through 899
print 12.0. The 999 case reaches TOO BIG and 1000 takes the four-digit
error path. These samples do not locate the exact memory limit.

## Compare translation and arithmetic

- П7 $2A20 subtracts 14 from the page code. A0 supplies the offset.
  [9^2 and 9^3](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=2E07#machine-code)
  both read $2E07–08. The square continues through $2E13. The cube takes
  $2E14–16. The EXP probe reads $2E28–2C.
- In the trainer, $1647 uses $68/$69 to select the table and byte.
  [Pages $17–19](trainer/17_algol_tables.asm) were used by the ALGOL probes,
  [page $1C](trainer/1c_fortran_tables.asm) by FORTRAN. Both use
  [pages $1A–1B](trainer/1a_shared_tables.asm) and
  [pages $1D–1F](trainer/1d_selectors.asm). Readers are interleaved with
  data. The full grammar record format remains open.
- [П7 $39F0](p7/39_scientific.asm) corresponds to trainer $01F3 and $0930.
  B5 indexes packed bytes. A4.H alternates the selected nibble. Only the
  low path advances B5. Of the 240 bytes, the first 18 and last 205 agree.
  The [constant columns](algorithms.md#why-π-looks-scrambled-in-the-dump)
  match too.

## Follow the newly recovered paths

### RECORD inside a selector table

The [selector stream](trainer/01_runtime.asm#L13) has a 17-byte interruption.
In `cold-record`, the device reply test at $1F59 falls through to a call
at $1F5B. The [routine at $0115](trainer/01_runtime.asm#L22) exchanges $08
and $0F through $1F5E, then supplies $63 to the diagnostic reporter.
The screen prints 0143 in octal. A different run, `a-double-cos-0`,
reads $0126 as data. This establishes the boundary.
[Table 10](../docs/logic-unit.md#cassette-interface) identifies the two
motion codes as stop playback and rewind. The [timeout slot at
$1566](trainer-block.md#what-the-drive-reports) also reaches $0115. An
attached empty cassette takes the other branch at $1F59 to the transfer
loop at $1588 and
[reaches END OF FILE](../docs/firmware-audit.md#end-of-file).

### Editor, token lookup and diagnostics

The last token offset in [the directory](trainer/0a_tables.asm#L313)
belongs to CALL. In `cold-editor-1`, $103F calls $0BFC, which selects the
opposite bank, reads through a pointer and returns at $0BFF. That four-byte
tail is executable.

[The editor error ladder](trainer/0d_editor.asm#L325) is entered at $0F07,
$0F08 or $0F09 before the shared addition of $15. Starting at zero, the
sums are 26, 24 and 23 decimal. The [octal formatter](trainer/0d_editor.asm#L81)
prints 0032, 0030 and 0027. A caller that already supplied a bias can obtain
a different code.

### Numeric input, execution and display

- [The number scanner](trainer/10_translation.asm) starts at $11F8. The
  caller supplies the precision.
- [RUN and D-RUN](trainer/28_execution.asm#L208) enter at $28DD and $28E3,
  setting $5B to six and twelve. Both continue at $28E7. The execution path
  also reuses $45 as a counter at $2D4E and $2D53. Other callers use $45 for
  device selection or a saved code.
- For both languages, `(12.5+3.5)*2.0` reaches $32F4 and returns 32.
  `1.0/8.0` reaches $38FA. Powers reach that path too, so a visit alone
  cannot identify the original operator. See [why `0**(-1)` differs between
  the languages](../docs/w2.md).
- On П7, [the decimal emitter](p7/1e_display_adc.asm#L8) visits A4.L, A2.H,
  A2.L, A0.H and A0.L in order. ЛИСТ with `9+3=>А00` stored shows 2908
  instead of 2912. Both paths emit the tens place, even when it contains
  zero. The flag suppresses leading zeroes only.

The [boundary manifest](trainer-recovery.json) records instruction widths.
A byte can play different roles in different runs, as at
[$0950](alternate-paths.md#integer-assignment). A gap between dispatch slots
alone does not establish that the intervening bytes are offsets. Byte
identity cannot establish the original values of lost П7 bits.
