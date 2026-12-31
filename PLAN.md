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
  The ROM has about a kilobyte to spare for an addition.

Test each idea in the C copy first, with the positions that the Iskra can reach. Repeat a
promising result with fresh games, since the best of many trials is often luck.

The [extracts from П7 listings](docs/interactive.md#comparing-real-п7-listings)
give the speedup on small calculations, not on a chess search. Rate the
results under the same conditions as [the П7 programs](docs/chess.md#how-strong-they-are).

## П7 programs in FAST Interactive

The games, the two surveys, the chemistry workbooks and Izluchatel are
[ported](docs/interactive.md#ports-of-п7-programs), and so is the crane, which uses
[external devices](docs/interactive.md#the-printer-and-other-devices). Every feature of П7 that the
listings use now has a counterpart. About a kilobyte of ROM is free for additions.
The surveys and workbooks could print on paper too.

Every common program must give the same results when typed and compiled. Give each
new operation a П7 pair in [the feature table](docs/interactive.md#what-п7-programs-need).
Distinguish uses in the original listings from gaps that still block a port.
For example, Eclipse already reads its pictures from tape.

Keep the 16 KiB ROM and 4 KiB RAM targets. Report free bytes, peak call depth and
temporary RAM for nested expressions when they change. Run `make interactive-p7-check` to catch
slowdowns in existing integer programs.

## A book on the П7 input language

**Программирование на входном языке «Искры-1256». Пятьдесят лет спустя**

Follow the [book plan](book/README.md) for a Russian introduction to the original
П7. Leave FAST out. Run `make book` to review the Russian manuscript.
Set no page limit. Keep the six core chapters short enough to work through at the
keyboard, and give each lesson one idea. Let the reference grow until it covers every form.
Put optional material after the core chapters.

- [x] Index the [language and diagnostics](book/inventory.tsv) against the factory appendix.
- [x] Build native replay, HTML, A4 PDF and the keyboard card.
- [x] Add an arithmetic chapter with keyboard input, rounding experiments and interactive exercises.
- [x] Teach data and control flow through the inspection of five parts, with separate solutions.
- [x] Group related reference forms and link lessons and articles from an alphabetical index.
- [ ] Review the workshop exercise and the pilot reference articles with the reader.
- [x] Say in the preface that the input language is ready at power-on and is not BASIC.
  Link the BASIC comparison from there, since it is a newcomer's first question.
- [x] Extend the reference and index to the remaining language forms. Put three to five
  short entries on a page instead of one. Take language forms before error codes, which
  the diagnostic tables already explain. `build/book/coverage.json` maps forms to pages.
- [x] Replay the cassette lesson as printed, with `ВЫВОД П`, rewind, `ВВОД П` and a run
  of the reloaded program.
- [x] Reach the first calculation sooner. Move the pages on the 1980s desk and the
  observatory to the historical notes at the back.
- [x] Find Chrome on macOS without setting `CHROME`, so that `make book` runs as described.
- [x] Teach dialogue, editing, debugging and a cassette round trip.
- [x] Add a keyboard map, eight applications, experiments and a BASIC comparison.
- [x] Add symptom-based troubleshooting, the factory diagnostic tables and the reconstruction epilogue.
- [x] Review the Russian edition and test the complete reader walkthrough.
- [x] Publish the [Russian trial edition](https://ddanila.github.io/dac/iskra-1256/book/iskra-p7-ru.html)
  beside the DAC mode selector.
- [ ] Collect corrections from the first readers and revise the Russian edition.
- [ ] Translate the corrected text and publish the English edition.

## FAST self-compilation

The compiler for a [part of FAST](docs/unharvard.md#compile-fast-on-the-iskra) compiles
its own source on the simulated Iskra and reproduces itself byte for byte, on the circuit
and Verilog models too. It needs the UnHarvard card with 8 KiB of program RAM and 64 KiB of data RAM.
With FAST Interactive on the card a program goes [from the keyboard to machine
code](docs/unharvard.md#from-the-keyboard-to-a-program) on one Iskra, if its code fits the
card. All ports do. A program that takes [procedures in assembly from other
files](docs/fast.md#native-programs) needs the Python compiler.

## Next for FAST

FAST stays an experiment, so its syntax may still change. Two steps stand above: a [stronger
chess](#chess-in-machine-code), and [surveys and workbooks on
paper](#п7-programs-in-fast-interactive). These are ideas in the order to try them:

1. **New programs.** Records, imports and fixed-point numbers have served only examples and
   tests so far. A new game that uses them would show what is awkward in the language, and
   whether the steps below are worth their effort.
2. **An editor on the Iskra.** FAST Interactive writes [one program as a
   listing](docs/unharvard.md#from-the-keyboard-to-a-program), but not one of [several
   files](docs/unharvard.md#files-that-a-program-imports). An editor in FAST that reads and
   writes source tapes would close that gap.
3. **More RAM for the compiler.** Each of its segments has at least 400 bytes free, but its
   own source [nearly fills the RAM](docs/unharvard.md#what-it-takes) when it compiles itself.
   Another feature of the language has to begin there. If the tape ran through the compiler
   once for each segment, only the largest one would have to fit. Keep the compilation of
   itself under six minutes.
4. **Assembly from other files on the Iskra.** The calculator and the chess program need it.
   It takes an assembler with labels in the compiler, and so the room of the step before.

A [FAST tape on a real drive](docs/open-questions.md) and the [UnHarvard
card](docs/unharvard.md#decision-before-hardware) wait for a machine.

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
