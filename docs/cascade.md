# Cascade · КАСКАД

[Play Cascade in DAC](https://ddanila.github.io/dac/iskra-1256.html?play=cascade)
or [type it in](https://ddanila.github.io/dac/iskra-1256/distribution/cascade/cascade.html).
This is a new [П7 listing](../software/cascade.txt) for the standard 4 KiB
Iskra-1256 with the seven pieces of Tetris.

| Key | Action |
|---|---|
| 4 and 6 or ← and → | Move one cell |
| 5 or ↑ | Turn clockwise |
| 2 or ↓ | Descend one cell |
| 0 | Drop to the first obstruction and settle |
| ПУСК | Start again after КОНЕЦ |
| ОСТАН | Return to the interpreter |

Fill a row to clear it. The remaining blocks then fall independently down
their columns, which can clear another row. A row is worth 100 points in
the initial clear and 200 in the second. Clearing two rows at once earns
200. Clearing one and then another in a cascade earns 300. Every ten rows
increase the level. Speed stops increasing at level five.

An attempted turn into a wall or a settled cell leaves the piece in place.
The keyboard latches one contact, so tap once per move.

## How it fits

The 64 × 16 БОСГИ screen has space for ten two-character cells between
side guards and a separate information panel. No rows are reserved for
borders. A cell is a pair of brackets because it is two characters wide and
one row high. Drawn as XX, a horizontal domino read as a stick and an
upright one as a square of four letters.

СА01 through СА16 hold the settled rows, including the guards. A moving
piece only appears on the CRT. П1 checks its proposed coordinates before
the program erases the previous image.

Every row of a four-cell piece is one unbroken run. П7 can compare a run
of any length against two spaces in one condition, so П1 needs one check
per row. A string that begins with spaces and hits a bracket later still
sorts higher. СА17 is a full row that doubles as the floor below СА16.

СА21 through СА29 each hold one property of all nineteen orientations.
These are the run widths, the offsets of the lower rows, two cursor moves,
the column where a guard stops the turn and the next orientation. П13 reads
them with the orientation as the index. The [encoder](../tools/cascade_pieces.py)
derives the typed constants from the shapes. A move is a window of eight
characters in СА20, which holds a run of backspaces, a line feed and nulls.
П7 erases and redraws a piece in one statement by slicing brackets, spaces
and moves to length. The upright bar has a fourth row, so П18 and П19 print
it from spare characters in СА00 and СА19.

For most orientations a guard stops the turn in exactly one column. In
three cases a second column remains. There the collision test finds the
guard and the piece blinks, as it does against settled cells.

П10 advances a fixed seed of 3 by multiplying by 5, adding 1 and taking the
remainder modulo 97. Seven times the value divided by 97 selects the
next piece in the order T, J, L, S, Z, I, O. Restart repeats the sequence.

Only the rows a piece touches can become full. П12 compares each with СА17
as the piece settles, and a partial row sorts below it. Only a full row
starts П8, which clears all full rows and packs the columns down, then
scans again for a secondary clear. If every surviving block is already on
the floor, П8 stops after scoring. A blocked spawn ends the game.

## Speed

These are [nominal times](functional.md#continuous-execution) from
`make cascade-bench`. Nobody has measured them on a real machine.

| Work | Time |
|---|---:|
| Steering latency, median and 95th percentile | 73 and 103 ms |
| Longest sampled steering latency | 143 ms |
| Longest polling gap, moving and turning the I bar | 97 and 108 ms |
| Longest polling gap, moving and turning another piece | 85 and 104 ms |
| One row of descent, levels one to five | 816, 657, 499, 372 and 238 ms |

Hard drops, settlement and clears take longer and can hold up the next key.
ЛИСТ after ОСТАН shows the memory left in the interpreter, not the peak
during play. A two-stage clear with extra 24-byte strings allocated shows
room for seven. Eight stop with error 20.

## What helped on П7

- **Keep lengths and moves in И variables.** The same erase statement took
  37.6 ms with А variables and 27.3 ms with И variables. П7 also rejects
  eight А slice lengths in one print. See [why the eighth fails](../firmware/slice-arguments.md).
- **Store one string per property.** Copying a ten-byte record for the
  current orientation before reading it made turns slower.
- **Fold procedures with a single caller.** П7 reserves a table of 32 bytes
  for the labels of each procedure when the program starts (Инструкция по
  программированию, 10.4, p. 150). ЛИСТ does not subtract these tables.
  A draft with five more procedures had room for 3 more strings instead of 8.
- **Combine erase and draw when the widths are unchanged.** Moves do so in
  34 ms against 45 ms for two statements. A turn needs the old widths, and
  copying them cost half of that gain and about 200 contacts.
- **Type the shapes instead of computing them.** `make cascade-compare`
  repeats [the experiment](../tools/cascade_geometry.py) on edition 1.0.
  Rotating the shapes on the Iskra, inspired by [n0isy's startup geometry](https://habr.com/ru/articles/1071018/),
  took 178 more contacts than typing them, and packed constants 204 fewer.
  Both raised the 95th percentile of steering latency from 120 to 147 ms.

Earlier editions remain in [software](../software/) as controls.
`make cascade-optimize` and `make cascade-optimize-1.1` repeat their
comparisons.

## Reproduce the checks

After [setup](../README.md#reproduce), run `make cascade` for a scripted
game and its final screen. `make cascade-test` also types fixture listings
that set up obstacles through П7 statements. The two-stage test starts
with these rows at the bottom, where each x is an occupied cell.

```text
...x......
xxx....xxx
xxxxx.xxxx
```

Drop the starting T down the middle. Its stem fills the last row. The
isolated cell above falls into the remaining gap, completing a second row.

`make cascade-verify` compares native and circuit traces for the release
listing and the two-stage fixture. See `reconstructed.txt` and
`chain-reconstructed.txt` under `build/cascade/` for the experimental
[П7 bytes](p7.md) read during each run. Access to an unresolved byte stops
the run.

Use `make check-cascade-browser` with the [browser toolchain](../README.md#museum-browser-build)
to check WebAssembly against the native screen, clock and execution state.
For DAC, export from the committed revision and pair
`build/browser/cascade.json` with the matching live WebAssembly module.

## Checking a refactor against the rules

Run `make cascade-verification` before promoting a listing. The
[reference game](../tools/cascade_reference.py) represents pieces and
settled blocks as sets of cells. It rotates points geometrically and
rebuilds columns from counts after removing full rows.

The [comparison harness](../tools/cascade_differential.py) types the
current workload on a 4 KiB machine and reads the CRT at every gameplay
wait. This checks visible behavior without depending on where П7 stores
the board. Because the release draws settled and falling cells alike, most
runs use a copy that settles as ## and can show a piece fixed too early or
too late. The regression target repeats its named cases on the release
characters.

Seeded games limit consecutive steering inputs to five before a step or
drop so they stay below the automatic descent threshold. Continuous tests
separately check the screen around gravity. A change to polling speed can
shift their timing window, so inspect the event trace before attributing a
difference to the rules. `make cascade-regression` checks each draw in the
generator cycle by loading its predecessor seed, so a blocked spawn cannot
truncate the cycle. These samples do not exhaust possible positions or
input timings.

Each campaign writes `report.md` and `report.json` in its own directory
under `build/cascade/verification/`. On a mismatch, use the replay command
in the report. The reducer removes contacts while preserving the set of
fields that disagree. Preserve a confirmed defect as a named case in the
harness before changing the game.

`make cascade-mutation` first checks the unmodified controls. Each altered
listing must then disagree in the intended field. The mutation directory
therefore contains intentional mismatches even on success. If a refactor
moves a fixture or mutation site, update the corresponding source match and
keep its behavioral check.
