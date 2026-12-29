# Iskra-1256 research roadmap

Both firmware images boot and run programs on the [functional machine](docs/functional.md)
and on the [circuit models](docs/circuit-boot.md). What remains is to
authenticate the damaged П7 region, explain the rest of the firmware and
confirm the electrical assumptions on a real board.

Run `make research-status` for the [open questions](docs/open-questions.md)
grouped by the evidence they need. Start with the local and formal groups,
which need no machine. The [firmware goal](firmware/readability-goal.md) lists the code still to explain.

## П7 reconstruction

The [acquisitions](docs/p7.md) have an A6 fault. Under the low-half placement,
power at 216A and post-power Reset at 23E3 both enter missing regions. Keep
replacements explicit and stop on unknown reads. `make p7-audit-report`
compares alternative bytes. Execution agreement alone cannot authenticate the
original contents.

## Chess in machine code

Machine code made [chess](docs/chess.md#chess-in-machine-code) much stronger in
4 KiB than П7 is in 64 KiB. When chess exposes a gap in FAST or its compiler,
fix it there if other programs gain too. One step remains.

- **A stronger search.** [Shatranj](docs/chess.md#against-a-zx-spectrum) on a
  ZX Spectrum is still some 480 points ahead at ten seconds a move. The program now
  [prepares its values](docs/chess.md#values-fitted-to-its-own-games) as Shatranj does, but the
  shortcuts that let Shatranj look deeper [win nothing here](docs/chess.md#a-search-in-machine-code),
  even now that [the best move comes first](docs/chess.md#the-order-of-moves) in 94% of cases.
  Ask again where time is lost, as that did, before trying another known idea. Nearly nine
  in ten positions lie at the ends of lines, where only captures are tried.
  The ROM is full, so an addition must take its bytes from the opening book.

Test each idea in the C copy first, with the positions that the Iskra can reach. Repeat a
promising result with fresh games, since the best of many trials is often luck.

The [extracts from П7 listings](docs/interactive.md#comparing-real-п7-listings)
give the speedup on small calculations, not on a chess search. Rate the
results under the same conditions as [the П7 programs](docs/chess.md#how-strong-they-are).

## П7 programs in FAST Interactive

The games are [ported](docs/interactive.md#ports-of-п7-programs). Make
[Survey 1](software/survey1.txt) the first scientific port. Both surveys raise
fractions only to whole powers from 2 through 6, so they can run before FAST has
logarithms or trigonometry.

1. **Define decimal arithmetic.** Start with [packed decimal fractions](docs/interactive.md#room-for-fractions)
   and aim for eight significant digits. Specify the exponent range, rounding after
   each operation, conversions between integers and fractions, and error handling.
   Check both FAST implementations against an independent reference at full precision.
2. **Run the surveys.** Add the four operations, input, printing and text conversion.
   Check the [manual example](software/manual-convert.txt), then extend whole powers
   to fractional bases. Port Survey 1 and [Survey 2](software/survey2.txt). Replay
   the [five markers](docs/compatibility.md#mine-surveying-1986) and compare settlements
   and horizontal movements with П7. Follow the [printer listing](docs/applied.md#comparing-with-the-1986-printer-listings)
   for the sign of the movement and the intervals used for slope and strain.
3. **Add functions as ports need them.** Start with natural logarithms for the
   [acid and base workbooks](docs/compatibility.md#analytical-chemistry-workbook-1993),
   then square root, sine and tangent for [Izluchatel](software/izluchatel.txt).
4. **External devices.** Read converters and drive outputs, as the crane program does.
   Checking this needs evidence about the real devices.

Every common program must give the same results when typed and compiled. Give each
new operation a П7 pair in [the feature table](docs/interactive.md#what-п7-programs-need).
Distinguish uses in the original listings from gaps that still block a port.
For example, Eclipse already reads its pictures from tape.

Keep the 16 KiB ROM and 4 KiB RAM targets. Measure the decimal prototype before
packing the ROM further. Report free bytes in each bank, peak call depth and
temporary RAM for nested expressions. Run `make interactive-p7-check` to catch
slowdowns in existing integer programs.

Separately, speed up fixed-point multiplication in native FAST, which takes three
times as long as the ROM over the common Mandelbrot.

## FAST self-compilation

Can a compiler written in FAST compile itself on the original processor?
Use the [UnHarvard model](docs/unharvard.md) with 4 KiB of program SRAM and
4 KiB of data RAM. Use the host compiler only to build the first generation
and to check results independently.

1. **Compile GCD on the Iskra.** Build a minimal FAST compiler with the existing
   Python compiler. Give it a version of the [GCD example](examples/fast/gcd.fast)
   whose parameterless entry sets the inputs to 119 and 34. Boot the generated
   image from simulated cassette at `$2000` and check that it returns 17.
2. **Fit the compiler.** Extend the subset of FAST until it can express the
   compiler itself. Measure executable size, peak data RAM use, cassette passes
   and compilation time. Consider more program memory only if measurements
   show why the compiler cannot fit.
3. **Compile the compiler twice.** Have the first generation compile its own
   source, then run the resulting compiler on the same source. Require the
   second and third executable images to match byte for byte. Have both
   generations compile independent test programs and check their results
   on the Iskra.

## Standard of evidence

- Repeat a result from a cold start and preserve the shortest known input.
- Replay it on the independent circuit model before revising the assembly.
- For a proof, record its assumptions, access roles and bounds. For a guard,
  record the last matching instruction.
- Tie source links, contacts and coverage to one committed revision when
  [publishing](docs/firmware-audit.md#publish-to-dac).

## Museum criterion

A museum run should reach the upper-left colon and cursor after power and
Reset, accept keyboard input and complete a guided calculation on the CRT.
On the 4 KiB П7 profile, compare ЛИСТ with 2912 and Figure 5 with 302.91608.
Keep the reconstructed profile visible until independent evidence settles it.

Board selection, released inputs, peripheral timing and physical Reset
retention depend on the machine revision. Label every observation with the
drawing and test configuration. Local work can continue without a machine.
