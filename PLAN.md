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

The games, the two surveys, the chemistry workbooks and Izluchatel are
[ported](docs/interactive.md#ports-of-п7-programs). What П7 can do and FAST
Interactive cannot is to use **external devices**: read converters, drive outputs, as
the crane program does, and print on paper. Checking this needs evidence about the
real devices. Little ROM is free, so this step starts with shrinking existing code.

Every common program must give the same results when typed and compiled. Give each
new operation a П7 pair in [the feature table](docs/interactive.md#what-п7-programs-need).
Distinguish uses in the original listings from gaps that still block a port.
For example, Eclipse already reads its pictures from tape.

Keep the 16 KiB ROM and 4 KiB RAM targets. Report free bytes, peak call depth and
temporary RAM for nested expressions when they change. Run `make interactive-p7-check` to catch
slowdowns in existing integer programs.

## FAST self-compilation

Can a compiler written in FAST compile itself on the original processor?
Use the [UnHarvard model](docs/unharvard.md) with 8 KiB of program SRAM and
4 KiB of data RAM. Use the host compiler only to build the first generation
and to check results independently.

A [first compiler](docs/unharvard.md#compile-fast-on-the-iskra) already runs there. It
turns bytes, assignments, `if` and `while` into a program that boots from its own
cassette. Two steps remain.

1. **Fit the compiler.** Extend its language until it can express the compiler itself. That
   takes procedures with parameters and results, words, arrays, tables, `const` and
   calls to the tape routines. Three limits are close:
   - It fills 2,968 of 4,096 bytes, as the Python compiler makes it. Its own code is
     longer, because every jump can reach any page.
   - Its source is 7.5 KB even without comments and indentation, and RAM holds 2.5 KB,
     so both passes have to read the tape. That means more changes of cassette.
   - Names and labels need tables larger than those that fit now.

   Measure executable size, peak data RAM use, cassette passes and compilation time.
   Consider more program memory only if measurements show why the compiler cannot fit.
2. **Compile the compiler twice.** Have the first generation compile its own
   source, then run the resulting compiler on the same source. Require the
   second and third executable images to match byte for byte. Have both
   generations compile independent test programs and check their results
   on the Iskra.

The Python compiler has a trap to fix on the way. The words `page`, `asm`, `peek` and
`poke` switch off some of its optimizations even in a comment. Without them there, the
compiler above is 300 bytes shorter. [Chess](examples/fast/chess/search.fast) is affected
too, so measure its speed and size again after the fix.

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
