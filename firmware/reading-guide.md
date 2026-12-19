# Reading the two Iskra interpreters

Start with [the П7 keyboard reader](p7/03_editor.asm) for a four-instruction
example or [the trainer's array bound](trainer/23_workspace.asm) for a complete
conversion. A word like “observed” describes an emulator run. The names are
modern interpretations. They may change as new programs exercise the code.

## Trace an expression from the keyboard

Set B to 9 and compare four programs. In П7 the variable is А01 and the
answer goes to А00. The trainer versions use real constants and print A.
In DAC open **Compare program paths** in the firmware browser. Each row
reports the first step and total occurrences of one event, so repeated
visits can occur between rows. Click a ROM address to see the instruction
or table. A RAM watch refers to the current lab machine.

|Expression|Output|What changes|
|---|---:|---|
|(B+3)×2|24|Baseline grouping|
|(B−3)×2|12|Only the sign changes|
|B+3×2|15|Multiplication takes precedence|
|(B+3.5)×2|25|Same operators with a fractional literal|

### П7 turns signs into tokens

Open [the grammar records](p7/24_grammar.asm) at $2530. The reader at
$25FD encounters the spelling at offset 3. In the plus run it reads
$2530–$2536. For minus it can leave the first record after $2533, then
read $2537–$253D. The byte at offset 5 is the token.

|Spelling|Record|Token|Last byte|
|---|---|---|---|
|+|$2530|$14|$AC|
|−|$2537|$15|$AB|
|×|$253E|$16|$AA|
|÷|$2545|$17|$A9|

In the grouped sign pair, $2C2B writes $14 or $15 to RAM $0FFB.
Later [the interpreter](p7/14_interpreter.asm) dispatches at $1590.
Follow $159A to addition or $159E to the sign change. The four final
record bytes sum with their respective tokens to $C0. Their purpose
remains open.

### The trainer compares two priorities

Open [the expression reader](trainer/32_expressions.asm) at $3949.
The input lookup at $394D saves the priority in expression_state.
After the stack pop, A5 holds the stacked selector and A6 the incoming
priority. $3957 looks up the stack priority. $3958 subtracts A6.
$3959 takes the stacked path at $399C on greater **or equal**, otherwise
$395B restores the pointer. The replay checks each decision against
the operands, W2 and successor.

|Operation|Slot|Priority|
|---|---|---:|
|+ and −|$392B and $392D|9|
|× and ÷|$392A and $390F|10|

Division uses selector $0F here. Indexing the table by the printable
slash would give $392F and the wrong priority. Both trainer languages
use the same reader. Try the Euclidean algorithm for 48 and 18, then
20 bisections for √2. Look for repeated stack comparisons as the loops
run. The printed answers are 6 and 1.41422.

### Read the workspace in context

|RAM|Lifetime or role|Evidence|
|---|---|---|
|Trainer $1E|A6, incoming priority during the comparison|Read by $3958|
|Trainer $66–$67|Descending stack pointer|[Pointer routines](trainer/20_pointers.asm)|
|Trainer $68–$69 and $6A–$6B|Pointer pairs one and two, high byte first|$200A and $2000|
|Trainer $0FF6 or $0FF8|Sign byte in the grouped ALGOL or FORTRAN example|$223F writes $2B or $2D|
|П7 $0FFB|Sign token in the grouped example|$2C2B|

Program layout changes with the input. Avoid assigning the last two
rows global variable names. At $2038, the high nibble selects an offset
from pointer_0_low and the low nibble advances the selected byte. A carry
increments the preceding byte. Look at $2049 for the borrow counterpart.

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
|How does a tape transfer work?|[Statements](p7/20_statements.asm), [commands](p7/32_tape.asm), [variable transfer](p7/36_media.asm) and [program transfer](p7/3f_cassette.asm)|The П7 tape probes establish no trainer protocol.|

## Follow a three-digit array bound

Open [the trainer at $2300](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=2300#machine-code).
Expand **Table accesses** and follow a recording. Compare the two FORTRAN
programs at **Carry**. Both store 12 in the final array element and print it.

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

## Read a contract

A register name applies within the indicated routine. In the example above
A1 becomes `tens_units`. The same physical A1 selects the source pointer
in `copy_pointer`. A CALL carries 13 bits and takes its bank from the latch.
The standalone [П7 fragments](p7.asm) declare their external destinations
with a `rom_` prefix. The full build checks those names and addresses.

Direct offsets require page context. Follow [П7 aliases](p7/memory.inc) or
[trainer aliases](trainer/memory.inc) to their instructions before assigning
a lifetime. In П7 the pair $31/$32 holds a scan position at $1400. At $0A20
$31 saves B5 across a helper call. The same offset can acquire a different
role even on the same physical page.

In DAC, search for `RAM 007F` and open **readers and writers**. The access
list combines all workloads. A linked recording opens at a matching
instruction. The selected session still filters the routine list.
**Register use** combines paired calls in the detailed recordings only.
Input marks bits read before a write, Written marks bits written, and Changed
marks bits differing at return. A written register may be restored. An
unchanged sample cannot guarantee preservation on every path.

## Compare translation and arithmetic

- П7 $2A20 subtracts 14 from the page code. A0 supplies the offset. Follow
  [9^2 and 9^3](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=2E07#machine-code)
  at **Exponent**. Both read $2E07–08. The square continues through $2E13.
  The cube takes $2E14–16. The EXP probe reads $2E28–2C.
- In the trainer, $1647 uses $68/$69 to select the table and byte.
  [Pages $17–19](trainer/17_algol_tables.asm) were used by the ALGOL probes,
  [page $1C](trainer/1c_fortran_tables.asm) by FORTRAN. Both sets use
  [pages $1A–1B](trainer/1a_shared_tables.asm) and
  [pages $1D–1F](trainer/1d_selectors.asm). Readers are interleaved with
  data. The full grammar record format remains open.
- Compare [П7 $39F0](p7/39_scientific.asm) with trainer $01F3 and $0930.
  B5 indexes packed bytes. A4.H alternates the selected nibble. Only the
  low path advances B5. Of the 240 bytes, the first 18 and last 205 agree.
  The copy tables at П7 $3D00 and trainer $0500 agree for 146 bytes.
  Their readers use A1 and store through A0. See [the row strides, constants and tests](algorithms.md).
- Follow [9+3](walkthroughs.md) for the different decimal layouts.
  П7 writes 01 00 00 00 12 at $049B in this example. The trainer writes
  12 00 00 01 at $00DC for FORTRAN and $00D0 for ALGOL.
- A jump into the П7 error ladder adds to ACC. With zero, $13D5 produces
  error 28 for a negative square root. Passing through $13D8 on the same
  path with ACC three still gives 28. Division by zero enters $13D8 with
  zero and gives 25.

## Follow the newly recovered paths

Start in [the DAC browser](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0115#machine-code).
Choose **Firmware evidence** to switch between baseline routines, additional
entries, recovered instructions, table bytes, remaining gaps and overlaps.
The recorded session selector refers to the original corpus. Extended
examples have their own program and key sequence. Click a run name to see
the corresponding byte on the coverage map.

### RECORD inside a selector table

The [selector stream](trainer/01_runtime.asm#L12) has a 17-byte interruption.
In `cold-record`, the device reply test at $1F59 falls through to a call
at $1F5B. The [routine at $0115](trainer/01_runtime.asm#L24) exchanges $08
and $0F through $1F5E, then supplies $63 to the diagnostic reporter.
The screen prints 0143 in octal. A different run, `a-double-cos-0`,
reads $0126 as data. This establishes the boundary. The recording path
still needs hardware evidence before assigning physical tape operations
to those device values. In [dictionary-eof](../docs/firmware-audit.md#end-of-file),
$1F53 sends command $0F to device 8. An attached empty virtual cassette
takes the other branch at $1F59, reaching the transfer loop at $1588
and the END OF FILE diagnostic call at $15B6.

With RECORD and an attached drive, follow [the three attempts](../docs/firmware-audit.md#record-and-automatic-verification)
from $1513 through $154A, $159E and $15C0. Compare the adapter byte at
$158A with A4 at $159B before interpreting the error at $15CA.

### Editor, token lookup and diagnostics

The last token offset in [the directory](trainer/0a_tables.asm#L308)
belongs to CALL. In `cold-editor-1`, $103F calls $0BFC, which selects the
opposite bank, reads through a pointer and returns at $0BFF. That four-byte
tail is executable. Follow [the editor error ladder](trainer/0d_editor.asm#L298)
from $0F07, $0F08 and $0F09 to the shared addition of $15. Starting at zero,
the respective sums are 26, 24 and 23 decimal. The [octal formatter](trainer/0d_editor.asm#L73)
prints 0032, 0030 and 0027. These are entry-dependent results. A caller that
already supplied a bias can obtain a different code.

### Numeric input, execution and display

1. Read [the number scanner](trainer/10_translation.asm) at $11F8.
   The caller supplies the precision. Follow `source_character` through the
   sign, mantissa and exponent checks to see how text becomes a number.
2. Compare [RUN and D-RUN](trainer/28_execution.asm#L186). The entries at
   $28DD and $28E3 set $5B to six and twelve respectively. Both continue
   at $28E7 with pointer initialization. The execution path also reuses
   $45 as a counter at $2D4E and $2D53. Other callers use $45 for device
   selection or a saved code.
3. For both languages, `(12.5+3.5)*2.0` reaches $32F4 and returns 32.
   Compare `1.0/8.0` at $38FA. Powers reach that path too, so a visit alone
   cannot identify the original operator. The [signed exponent experiment](../docs/w2.md)
   explains why `0**(-1)` differs between the two languages.
4. On П7, [the decimal emitter](p7/1e_display_adc.asm#L8) visits A4.L,
   A2.H, A2.L, A0.H and A0.L in order. Compare ЛИСТ with and without
   `9+3=>А00`. The available memory changes from 2912 to 2908. Both paths
   emit the tens place, even when it contains zero. The flag suppresses
   leading zeroes only.

### What the extended evidence changed

|Trainer source at b1ef705|Bytes|Current interpretation|
|---|---:|---|
|Unclassified|872|Instruction starts, including the jump at $094F|
|Unclassified|646|Instruction operands|
|Unclassified|909|Confirmed lookup or dispatch reads|
|Unclassified|1,079|Still awaiting evidence|
|Packed selectors and token directory tail|21|14 instruction starts and seven operands|
|Candidate dispatch offsets|17|Confirmed table reads|

The [boundary manifest](trainer-recovery.json) records 886 starts
as sequences of instruction widths. At
[$094F](trainer/06_arithmetic.asm#L1017), `search-1256-600` executes
`JMP $0922`. The operand at $0950 is also the destination encoded by
BW2 at $0902. Only the fallthrough appeared in those 604 sessions.
The later [integer-real replay](alternate-paths.md#integer-assignment) takes
the branch and executes ORI $57 at $0950. Both statements share $22.

The 604 sessions include the original trainer baseline. The 160 new
call and dispatch entries bring the trainer total to 855. Of these, 847
executed. The [coverage report](../docs/trainer-coverage.md) describes the
eight exceptions. The 1,740 unseen bytes in that report include statically
interpreted material. At this stage 1,079 trainer bytes remained unclassified.

## Original baseline review

|Measure|Before|After|
|---|---:|---:|
|Sessions|121|145|
|Complete recordings|29|35|
|Entry points|1,633|1,637|
|Entries visited|1,533|1,540|
|Entries with individual annotations|540|563|
|Literal direct RAM operands|1,041|68|
|Labels containing cell plus a hex address|299|0|
|Page-module bytes marked unclassified|5,195|4,615|

The 35 recordings include 276,043 matched CALL/RET pairs at 575 entries.
A further 97 entries have static evidence only. Most entries still have
a local operation or dispatch description. Some aliases describe just one
observed use. In particular, inferred modes and flags need more exercises.
The 57 remaining possible offsets between observed dispatch slots remain hypotheses.
Byte identity does not establish their use or the original values of lost П7 bits.

Run [the firmware report](README.md#reproduce-the-review) to recreate the
per-image files under `build/semantic/`. Use `entries.csv` for the first visit,
`review.csv` for open purposes, `ram.csv` for physical sites and value ranges,
and `regions.csv` for contiguous data, holes, interior readers and the next
check. The 491 ranges in that review included 223 in П7 and 268 in the trainer.
The [later byte audit](../docs/firmware-audit.md) records new evidence
independently so these historical workloads can still be compared.
The [source checks](../tools/firmware_evidence.py) list each remaining literal
operand with its review reason. See [open questions](../docs/open-questions.md)
for experiments that could change these interpretations.
