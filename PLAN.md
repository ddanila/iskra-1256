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
fix it there if other programs gain too. Two steps remain.

- **A piece in FAST Interactive**, typed at the keyboard. The [resident limits](docs/interactive.md#resident-memory-and-measurements)
  on source and bytecode are far below the size of the 4 KiB П7 listing. Begin
  with a part such as the move generator or a mate solver, and use it
  to decide which limits to raise.
- **A stronger search.** [Shatranj](docs/chess.md#against-a-zx-spectrum) on a
  ZX Spectrum is some 600 points ahead at ten seconds a move. Null move and
  late move reductions gained nothing here at up to two minutes a move. The
  [values are now fitted](docs/chess.md#values-fitted-to-its-own-games), and judging
  pawns and rooks in every position has about 15 points left before its cost.
  Next, prepare a table for each side before the search, as
  [Shatranj](https://github.com/IgnacioMonge/shatranj) does: a man on a square gains or loses by its
  distance in files and ranks from every pawn and king on the board. The search
  itself pays nothing. An untuned trial in the C copy won about 54 points in 2000 games
  at ten seconds a move. It needs another 256 bytes of RAM and up to 1.5 KB of ROM. First
  find the smallest set of distances that keeps the gain. Write the code anew,
  since Shatranj is under the GPL.
  The ROM is full, so an addition must take its bytes from the opening book.

Test each idea in the C copy first, with the positions that the Iskra can reach. Repeat a
promising result with fresh games, since the best of many trials is often luck.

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
