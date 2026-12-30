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
listings use now has a counterpart. About half a kilobyte of ROM is free for an addition.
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

Keep the book focused on the original machine. Leave FAST out for now.

The [instruction set manual](isa/README.md) covers the processor. Nothing comparable
covers the language people type at the colon. The factory
[programming manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
is a scan without searchable text. Write a short, clear book of about 50 to 60 pages for someone
who has never seen the machine. Not started.

Take the opening from *The AWK Programming Language*, with useful programs from the
first page. Take the reference from the BBC Micro User Guide, with one entry per keyword
giving its syntax, a small example, the result and common mistakes.

1. **First ten minutes.** Calculate, store, print, write and run a program.
2. **Data.** Numbers, strings and the variables `А`, `И` and `СА`.
3. **Control.** Marks, jumps, loops and subroutines.
4. **Devices.** Display, keyboard, printer and tape.
5. **Reference.** Every keyword and every error code.
6. **Complete programs.** Five short ones explained, including
   [Life](software/life.txt).
7. **Card and comparison.** A one-page summary, and a page for readers who know BASIC.
   It should say first that the language starts at power-on and is not BASIC.

Decisions:

- Write in Russian first, since the keywords and most likely readers are Russian.
  Then translate into English under the same rule IDs.
- Reuse the publishing tools of the instruction set manual for the web page, PDF and card.
- Run every example on П7 from a cold start in the tests and compare its output with the
  book. Link each one to the DAC exhibit.
- Cite the factory manual by section. Where the ROM behaves differently, show both. Mark
  results that depend on [reconstructed bytes](docs/p7.md).
- Write new examples and explanations. Credit any period listing.

Work in this order:

1. OCR the factory manual and list its keywords. Compare the list with the
   [keyboard](firmware/keyboard.md), the [error messages](firmware/messages.md) and the
   ROM, so that no entry is missed.
2. Write chapter 1 and the entries for `ПЕЧАТЬ`, `ЦИКЛ` and `ПЕРЕХ`. Review their style
   before writing more.
3. Finish the reference, then the other chapters, the card and the translation.
4. Publish a release and link it from the exhibit beside the mode selector.

The book does not depend on [Артюхов's 1988 booklet](docs/compatibility.md#other-leads)
on the same language, which we have not been able to read. If a copy turns up, compare
its explanations and examples with ours.

## FAST self-compilation

The compiler for a [part of FAST](docs/unharvard.md#compile-fast-on-the-iskra) compiles
its own source on the simulated Iskra and reproduces itself byte for byte, on the circuit
model too. It needs the UnHarvard card with 8 KiB of program RAM and 32 KiB of data RAM.
With FAST Interactive on the card a program goes [from the keyboard to machine
code](docs/unharvard.md#from-the-keyboard-to-a-program) on one Iskra. `long`, `fixed`,
fractions, comparing texts and records are missing.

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
