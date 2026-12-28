# Programming the Iskra from its keyboard

The Iskra can run an editable integer language with the original CPU,
4 KiB RAM and a replacement 16 KiB ROM. The processor fetches native
instructions from ROM. Those instructions read a second program from RAM
as data. Changing that program needs no ROM rebuild or executable RAM.
The results here come from simulation.

**FAST Interactive** runs the editor, translator, debugger and interpreter
in the replacement ROM. Try the [counted sum in DAC](https://ddanila.github.io/dac/iskra-1256.html?mode=interactive&program=sum)
or use the transcript below. Use [native FAST](fast.md) when you want to
turn a finished program into its own ROM.

The keyboard machine and the native compiler share one language. The
[FAST reference](fast.md#language) gives its rules, and the
[syntax study](interactive-syntax.md) explains how we chose it.

## Count to 20, then change the limit

Follow the [checkout instructions](../README.md#reproduce). Try this transcript
on the simulated keyboard. Separate a keyword from a name with a space.

```sh
make interpreter-tools
python3 -m tools.interactive keys <<'KEYS'
total = 0
for index = 1 to 20
    total += index
end
print total
<LIST><RUN>
4 for index = 1 to 30
<RUN>
KEYS
```

The ROM prints the listing and 210. Replacing line 4 changes the answer
to 465. RUN resets data and reuses translated code until the next edit.

In DAC, Run and Step type changed drafts into the simulated machine.
Save source downloads a local `.fi` file. **Open in native FAST** sends the
original text to the machine code lab. The two machines keep independent
breakpoints and live variables. Try both targets from the same file with

```sh
python3 -m tools.interactive load examples/fast/common/sum.fi
python3 -m tools.fast run examples/fast/common/sum.fi
```

Native output appears as `displayHex`. To convert an earlier single-letter
listing, use **Convert numbered source** in DAC or run
`python3 -m tools.interactive import old.fi > converted.fi`.

## Keyboard reference

Enter one statement per line. The ROM numbers new lines 2, 4, 6 and so on.
Use a number from 1 to 199 to insert or replace a line, or enter the number
alone to delete it. Type `?total=7` to change a value immediately and
`=total+1` to print 8. In a transcript a newline presses Enter.
Commands such as `<RUN>` take effect immediately.

| Keys | Action |
|---|---|
| `<LIST>`, `<LINE>4,12` followed by Enter for the range | List all or selected lines |
| `<MEM>`, `<ERASE>` | Check available space or clear the program |
| `<BREAK>4` followed by Enter | Toggle a pause before line 4 |
| `<RUN>`, `STOP` | Start or interrupt at a statement boundary |
| `STEP`, `CONTINUE` | Execute one statement or resume |

A pause displays `!` and the line number. Editing invalidates a paused run.
Errors show `?`, a code and a line number (zero for immediate input).
Codes 1–4 mean syntax, line length, number range and source space.
Codes 5–8 mean block structure, code space, array access and expression depth.
Codes 9–11 mean no paused run, procedure or call depth error and division by zero.

Codes 12 and 13 report an invalid name or exhausted name slots.

* A keyboard name has one to eight Latin letters. Case is ignored. Words
  wrap at 65536. Use `byte count` to narrow stores and `word total` for
  an explicit word. Four slots serve byte arrays or decimal values.
  Array indices must be between 0 and 255.
* Use parentheses, `+ - * / mod`, `shl shr`, comparisons `== != < > <= >=`
  and `and or xor not`. Signed operations include `x slt y`, Q4.12 multiply
  `x qmul y` and `x norm y` to check whether the squared radius exceeds four.
* Close `if` (optional `else`), `while`, inclusive `for i = 1 to 20` and
  `proc show` with `end`. Close `repeat` with `until condition`.
  The keyboard takes `proc show` and `call show`. In a file write `proc show()`
  and `show()`.
* `print total` writes a number, `put 43` writes a plus sign, `input age`
  waits for a number and Enter, and `key op` reads one raw contact.
* Packed decimals hold 16 digits. Try `dec large = 99`, `dec small = 1`,
  `bcdadd total, large, small` and `dprint total` on separate lines.

The [example files](../examples/fast/common) work with both targets.
Files may also use constants, typed parameters, local variables, `else if`,
`break` and `continue`. DAC and `tools.interactive load` translate these before
sending key contacts. The [translation of an exit](../tools/fast/exits.py) adds
lines, nested blocks and a variable or two, so a long program can reach the
limits below sooner. Files
need declarations, unless you pass `--relaxed` or clear the box in DAC. A
program typed at the keyboard may leave them out. LIST shows equality as a
single `=`, because both signs are one key.

## Resident memory and measurements

Each line can use 63 contacts including its number. The translator allows
eight nested blocks, eight counted loop sites, eight active calls and five
pending expression operators. Records and instructions must fit within
individual RAM pages, so the last few bytes may be unusable.

| RAM pages | Use |
|---|---|
| 0–1 | Editor, translator, scratch, variables, literals and immediate code |
| 2–5 | 1 KiB of generated bytecode |
| 6–9 | 1 KiB of byte arrays |
| 10–13 | 1,020 bytes shared by line records and packed names |
| 14–15 | Line directory, breakpoint flags, calls, procedures and decimal data |

Run `make fast-language-release` to verify both compilers, replay the
keyboard session, check П7 controls and generate the browser assets.
Read `build/interactive/syntax/report.md` for memory costs and timings.
The following measurements use the numbered control editor from
`make interactive-release` to isolate the cost of the interpreter.

On the balanced integer selection the resident VM took **28.21 times
assembly time** and ran **7.95 times faster than П7** on matched inputs.
The targets of 10 times assembly time and a 20-fold speedup over П7 remain
open. The [controls](../tools/interactive/controls.py) start from guest
translated code at dispatch and include statement checks. For the sum
through 20, checks account for 2.28 ms of 8.61 ms. The full keyboard
session takes 87.04 ms. Translation estimates subtract a cached run from
a cold run. All times use nominal 100 ns ticks.

The complete 32 by 16 Mandelbrot session took 67.39 s, **2.77 times**
the assembly kernel time, within the threefold target. All 512 escape
counts matched. The [release checks](../tools/interactive/release.py)
also compare a keyboard edit session across processor models for 73,237
instructions, including display output and final RAM.

## Comparing real П7 listings

Run `make interactive-p7-check` to compare the [listing extracts](../tools/interactive/workloads.py)
with FAST Interactive and native FAST O2. Open `build/interactive/p7.md`
for timings, source locations and the most expensive resident routine in
each calculation. The [saved baseline](../tests/interactive-p7.csv) uses the
ROM at `527005c` and CPU model `acf53d8d096d`.

The [runner](../tools/interactive/corpus.py) reads the original statements
from `software/`. It supplies the operands, skips prompts and headings,
and checks every output against an independent calculation. For example,
the cross product from Д14 program 3 gives (−14, 0, 7). The two FAST
versions store −14 as 65522. Array comparisons check every element,
including untouched entries in the minimum and maximum searches.

These are integer calculations extracted from applications. The game
cases measure operations such as choosing a maze direction and locating
a chess square. They say little about frame rate, graphics or player input.
Inputs must fit both representations. The FAST versions use words and byte
arrays while the П7 listings keep their original И and А registers.

* П7 runs on the reconstructed firmware. Two extra print statements mark
  the boundaries. The [observer](../cosim/fast.c) starts at the statement
  decoder at $21E5 after the first print and stops before decoding the
  second print, identified via $20ED. No result formatting is timed.
* Interactive translates the numbered source on the simulated processor.
  Measurement starts at dispatch and ends on entry to the halt handler.
  Input setup, keyboard entry and translation are outside the interval.
  The debugger checks remain active.
* The native exporter turns the same numbered source into FAST. The
  harness passes scalar inputs as main arguments and preloads arrays.
  Timing runs from entry to main through the jump to done.

The summary uses a geometric mean over inputs within each kernel, then
a geometric mean over kernels. Profile shares divide the sum of routine
ticks by the sum of resident ticks within a kernel. The line check is part
of `vm_line`, so their percentages overlap. This workload has its own score
independent of the assembly comparison above.

For an optimization experiment, inspect `build/interactive/p7.json` for the
exact programs, expected results, CPU instructions, opcode counts, ROM
routine ticks and changes from baseline. The CSV stores nominal 100 ns
ticks, bytecode size and instruction counts. Compare individual cases
before relying on the average. For example, on the saved machine, Д14
program 8 with 441 and 252 takes 58.6637 ms in П7, 6.7926 ms in
Interactive and 7.2567 ms in native FAST. The native version wins on
the ascending sort of eight reversed entries by more than tenfold over Interactive.

The check fails on any time increase above 5% in any engine.
`make interactive-p7` reports the same changes without enforcing that
threshold. Both reject changed workloads. To compare with an intermediate
revision, save a copy of the generated `p7.csv` and pass its path to
`python3 -m tools.interactive.corpus --baseline FILE`. Review the source,
inputs and results before replacing the checked-in baseline.

## What П7 programs need

`make interactive-features` runs each П7 feature beside its FAST Interactive
form, requires the same answer from both ROMs and counts the listings that use
it. Open `build/interactive/features.md` for the table. The
[pairs](../tools/interactive/features.py) also name what FAST Interactive lacks.

* **Text is the largest gap.** Most listings print it, and games also keep
  maps and tiles in text variables and replace parts of them.
* Games also need a test for a key that does not wait, a delay, a width in
  `print` and a `print` that stays on the line.
* Surveys, workbooks and factory tests need fractions, and some need
  functions such as sine.
* Printing differs most in speed. П7 spends about 19 ms on a statement that prints
  the number 5, against 0.45 ms here. Assignments, jumps, loops and
  calls are 5 to 14 times as fast.

**Whole programs do not fit yet.** The [2048](game2048.md) and
[laser](laser.md) games fill about 2.5 KiB of the 2,912 bytes that П7 leaves on
a 4 KiB machine. FAST Interactive allows 1,020 bytes of source and 199 lines, and it
keeps the translated code beside the source. A program is therefore stored twice.

## Six experimental engines

The earlier experiment below measures host-prepared bytecode with a
smaller runtime. Its benchmark scores and memory map apply only to those
engines. The resident system above performs translation on the Iskra.

```sh
python3 -m tools.interactive run examples/fast/gcd.fast --arg 119 --arg 34
make interpreter-test
make interpreter-report
```

The first command returns 17. Pass `--engine stack` to compare another
layout. This route uses the [FAST parser](../tools/fast/syntax.py) on the
host. It accepts a wider language than the keyboard editor. Each engine
has a fixed ROM assembled with the existing Iskra assembler. Only the RAM
image changes across workloads. The [observer](../cosim/interactive.c)
counts retired native instructions, profiles ROM addresses and supplies
key contacts. Bytecode executes entirely on the simulated processor.

Open `build/interactive/report.md` for the timings and `results.json` for
the inputs, model revision, timing boundaries and profiles. The case
directories hold source, bytecode, initial RAM and listings with source
lines. The report also regenerates the [native controls](fast.md).
The trainer comparisons require the original trainer dumps.

The following measurements use the core at `acf53d8d096d` and the
[benchmark cases](../tools/interactive/bench.py). Times are nominal CPU
microseconds. The instruction model counts 100 ns ticks. Physical device
latency, typing and host translation are outside these times.

| Workload | Assembly | FAST O2 | Hybrid | П7 | ALGOL | FORTRAN |
|---|---:|---:|---:|---:|---:|---:|
| Sum through 20 | 270.8 | 274.8 | 2,820 | 120,303 | 324,962.2 | 297,783.9 |
| Fibonacci 12 | 185.3 | 185.3 | 3,606.4 | 99,250.2 | 316,163.1 | 278,336.4 |
| GCD of 119 and 34 | 103.6 | 103.6 | 1,007.2 | 24,857.3 | 125,345.3 | 103,813.8 |
| Copy 256 bytes | 6,044.9 | 6,044.9 | 38,065.5 | — | — | — |
| Sieve through 50 | 2,677.3 | 2,709.7 | 25,413.3 | — | 3,463,953 | 3,563,828.7 |

The hybrid engine took **8.75 times the assembly time** on the balanced
selection workload. On the 12 matched П7 inputs the geometric mean speedup
was **25 times**. Five additional inputs gave a less favorable result
against assembly, about 11.8 times the assembly time. The selection workload gives
equal weight to arithmetic, control flow and arrays. Within each family
we take geometric means over inputs first, then over kernels. Within 5%
of the best score we prefer smaller mean bytecode, then smaller ROM.
Additional inputs never enter selection.

| Design | Balanced time / assembly | Populated ROM bytes |
|---|---:|---:|
| Register | 13.99 | 2,862 |
| Stack with cached top | 25.36 | 2,734 |
| Threaded register | 12.46 | 5,883 |
| Fused register | 9.78 | 3,050 |
| Fused stack | 11.49 | 2,922 |
| Hybrid | 8.75 | 6,890 |

The stack designs use push, pop and a cached top for byte expressions.
Control, array access and wide arithmetic use explicit operands across
designs. Threading duplicates the token fetch and dispatch at the end of
each handler. All designs still use one-byte tokens. Fusion combines
compare and branch, counted loop updates, in-place arithmetic, indexed
sums and copies, and multiply-accumulate. No handler recognizes a benchmark.

For example, adding one byte variable to another takes 180.8 µs with the
stack, 64.6 µs with register operands and 47.6 µs with the hybrid.
The last figure includes 8 µs to fetch the token and 8 µs for dispatch.
The [microbenchmarks](../tools/interactive/micro.py) repeat the operation
and subtract an empty program. Reducing operand traffic is the next
optimization to test, especially for Fibonacci.

### What the experimental controls measure

* The VM includes entry through HALT. Its RAM already contains the input
  and bytecode. Native controls use the same arguments and seeded arrays.
  The editor has a separate end-to-end replay, including translation,
  keyboard service, loop interruption checks and display.
* П7 uses the FAST harness with two print markers around the computation.
  The trainer controls start at the first execution token at RAM $00A8,
  observed at ROM $2908, and stop before the first output token ($E7 for
  ALGOL and $E6 for FORTRAN). This includes declarations and setup. The
  harness checks the printed answer and STOP. Only a screen clear may
  precede the output token during the timed interval. The historical
  languages have different number representations and runtime services.
  The ratios compare working programs and cover only matched cases.
* The [numeric probes](../tools/interactive/numeric.py) include native
  packed BCD addition and subtraction with operand transfers. Each takes
  398.6 µs on the hybrid versus 188.6 µs in assembly. The Mandelbrot test
  takes 60.34 s versus 24.34 s in assembly and 27.46 s in FAST. It runs two
  strips with Q4.12 multiply and a squared-radius comparison in ROM. The
  iteration, updates, coordinate loops and pixel stores run in bytecode.
  All 512 escape counts match the integer oracle. Floating point remains
  outside this experiment.

### Experimental limits and checks

Page zero holds native registers and scratch. RAM page one holds 160
bytecode bytes, 64 scalar bytes and 32 stack bytes. Each ordinary scalar,
literal or link uses two bytes. A packed decimal uses eight. Global byte
arrays each occupy one of pages 2 through 15. The separate editor uses
page 15 for the line buffer and saved tokens. Its language has no arrays.

The host subset supports byte, word and Boolean expressions, global byte
arrays, nonrecursive procedures with static frames, conditions, counted
loops, while and repeat. Decimal support covers binary addition and
subtraction into a decimal destination. The experimental word primitives
`qmul`, `norm` and `slt` operate on signed bit patterns. Division uses
repeated subtraction and can be slow. The VM has no general FAST library,
floating point or persistent program storage.

The host checks instruction lengths, slots, branch boundaries and stack
balance, then compares named results and arrays against the unfused
operations. Variable array bounds are checked in that reference run.
The ROM trusts generated bytecode. The tests replay a sum through five on
all six circuit images and compare the complete keyboard session, including
retirements, display bytes and final RAM. These checks cover representative
paths. They establish neither physical timing nor an absolute speed limit.
