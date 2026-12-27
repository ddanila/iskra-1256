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

The [chess programs](docs/chess.md) run in П7, whose speed limits their
search. Two versions would test FAST on a large program and show what the
original processor can do. When chess exposes a gap in the language or the
compiler, fix it there if other programs gain too.

- **Native FAST** in a replacement ROM. The piece tables and the opening book
  can move from RAM to ROM. Whether everything fits 16 KiB, and whether 4 KiB
  of RAM is then enough, is open. The [move generator](docs/chess.md#moves-in-machine-code)
  is done and a [C copy of the search](docs/chess.md#what-the-search-could-reach)
  promises the strength of the deep П7 level in about ten seconds. Write that
  search in FAST and require the same moves and position counts from both. The
  board, keys and book follow.
- **FAST Interactive**, typed at the keyboard. The [resident limits](docs/interactive.md#resident-memory-and-measurements)
  on source and bytecode are far below the size of the 4 KiB П7 listing. Begin
  with a part such as the move generator or a mate solver, and use it
  to decide which limits to raise.

Two programs for the ZX Spectrum show how much room is left on a slow 8-bit
machine. Their authors report about 50% for
[Quirkafleeg 48K](https://talkchess.com/viewtopic.php?p=999373) and 55% for
[Shatranj 1.6](https://github.com/IgnacioMonge/shatranj/releases/tag/v1.6)
against Stockfish limited to 2100, with about 10 seconds for a move. The deep
П7 level is near 1425 and usually takes minutes. The conditions differ, so the
gap is approximate.

- Design the search for native speed instead of translating the П7 one.
  Null move and late move reductions may pay off at two minutes a move. They
  gained nothing at thirty seconds.
- Tune the evaluation on game data once the search is deep enough. A small
  neural network helped Quirkafleeg on 128 KiB.
- Test each idea in the C copy first, at the speed of the Iskra. Repeat a
  promising result with fresh games, since the best of many trials is often luck.
- Play the result against both programs in a Spectrum emulator, with each
  side on the nominal clock of its own machine.

The [extracts from П7 listings](docs/interactive.md#comparing-real-п7-listings)
give the speedup on small calculations, not on a chess search. Rate the
results under the same conditions as [the П7 programs](docs/chess.md#how-strong-they-are).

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
