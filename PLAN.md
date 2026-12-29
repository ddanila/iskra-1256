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

Port the games and the slow demonstrations, and change the language where a port needs it.
Every common program must still compile with native FAST and give the same results.
[What П7 programs need](docs/interactive.md#what-п7-programs-need) lists the gaps.

The games are [ported](docs/interactive.md#ports-of-п7-programs). Next, close the gaps in
this order. `make interactive-features` counts the programs that use each feature.

1. **Small gaps in numbers and text.** Print and compare negative numbers. Add `abs`,
   whole-number powers, comparison of texts, and conversion between numbers and texts.
2. **Tape.** Save and load programs and data. П7 can keep a typed program and FAST
   Interactive cannot. The eclipse film also needs data from tape.
3. **Fractions with their functions.** Add fractions together with powers, logarithms,
   sines and square roots, because the П7 programs that calculate with fractions need
   both. The workbooks and surveys wait for this.
4. **External devices.** Read converters and drive outputs, as the crane program does.
   Checking this needs evidence about the real devices.

Each addition must work in both kinds of FAST, with a П7 pair in the feature table. Add
features while the 16 KiB ROM has room, and optimize the ROM for size when it runs out.
Fractions will probably need that, since П7 spends about as much ROM on them as is free now.

Separately, speed up fixed-point multiplication in native FAST, which takes three
times as long as the ROM over the common Mandelbrot.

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
