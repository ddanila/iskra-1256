# Cascade 1.3 · КАСКАД

[Play Cascade in DAC](https://ddanila.github.io/dac/iskra-1256.html#cascade)
by selecting **Play Cascade** under Real-time П7. Starting a program clears
RAM. Leave the speed at 1× for nominal timing. Tap the CRT to change its size.

This is a new [П7 listing](../software/cascade.txt) for the standard 4 KiB
Iskra-1256. It uses the character display, keyboard and firmware interpreter.
The browser types the program through the emulated keyboard and supplies
elapsed time and contacts. П7 chooses, moves and draws each piece.

| Key | Action |
|---|---|
| 4 and 6 or ← and → | Move one cell |
| 5 or ↑ | Turn clockwise |
| 2 or ↓ | Descend one cell |
| 0 | Drop to the first obstruction and settle |
| ПУСК | Start again after КОНЕЦ |
| ОСТАН | Return to the interpreter |

Tap once per move. An attempted turn into a wall or a settled cell leaves
the piece in place. Fill a row to clear it. A clear releases the remaining
blocks, which fall independently down their columns. A row is worth 100
points in the initial clear and 200 in the second. Clearing two rows at
once earns 200. Clearing one and then another in a cascade earns 300.
Every ten rows increase the level. Speed stops increasing at level five.

## How it fits

The 64 × 16 БОСГИ screen has space for ten two-character cells between
side guards and a separate information panel. No rows are reserved for
borders. СА01 through СА16 hold the settled rows, including the guards.
A moving piece only appears on the CRT. П1 checks its proposed coordinates
before the program erases the previous image. СА22 through СА29 each store
a pair of twelve-byte sequences for drawing and erasing one orientation.
Relative cursor commands inside a sequence let П7 print the whole piece
in one statement.

П10 advances a fixed seed of 3 by multiplying by 5, adding 1 and taking the
remainder modulo 97. The next piece is a corner for values below 32, a bar
for 32 through 64 and a domino otherwise. Restart repeats the sequence.
П8 clears all full rows before П9 packs the remaining columns down.
Scanning again finds any secondary clear. A blocked spawn ends the game.

## What changed in 1.3

Use the [1.3 guide](https://ddanila.github.io/dac/iskra-1256/distribution/cascade/cascade.html)
for a new session. If you already started typing, keep using the
[1.2 guide](https://ddanila.github.io/dac/iskra-1256/distribution/cascade-1.2/cascade.html),
[1.1 guide](https://ddanila.github.io/dac/iskra-1256/distribution/cascade-1.1/cascade.html)
or [1.0 guide](https://ddanila.github.io/dac/iskra-1256/distribution/cascade-1.0/cascade.html).
Statement numbers and free-memory checkpoints depend on the edition.

A cell is two characters wide and one row high. Earlier editions drew
a falling cell as XX and a settled one as ##. Nothing showed where one
cell ended, so a horizontal domino read as a stick but the same domino
turned upright read as a square of four letters.

```text
1.2   XXXX   XX        1.3   [][]   []
             XX                     []
```

Every cell is now a pair of brackets, and the guards are `<!` and `!>`,
as in the 1984 Tetris for the Электроника 60. A settled cell looks the
same as a falling one. Only character codes changed, each in place, so
the listing keeps the statement numbers, free memory and timing of the
[1.2 listing](../software/cascade-1.2.txt). П12 still finds a full row
by comparing strings, because a space sorts below a bracket as it did
below a number sign. `make cascade-optimize-test` derives 1.3 from 1.2
by those substitutions and compares the result with the release.

## What changed in 1.2

П10 draws the next piece in one print statement. Every preview fits in
six characters on row 6 and the middle two on row 7. After six spaces,
a line feed and four backspaces position the cursor over that lower pair.
Two spaces erase it before the cursor returns to the preview origin.

П3 now continues directly into the game loop and П2 into settlement.
On a hard drop, П1 has already returned И15 = 0 for a legal move.
On a blocked descent, the loop restores the previous row and calls П1
again. Neither path changes И15 before П12 checks for completed rows.
The merged listing places П6 before П7. With П6 in its old position the
steering sweep measured 139.35 ms at the 95th percentile, above the
131.60 ms limit. The sweep samples fixed times relative to gravity,
so its result can change with small differences in instruction timing.

After a clear, И05 holds the topmost surviving row or 17 for an empty
board. When И05 exceeds 15, every survivor is already on the floor.
П8 can return after scoring. To test this case, a horizontal bar completes
row 15 above a single occupied cell in row 16. Adding a cell in row 14
forces another pass through П9. Both fixtures draw their starting rows
so the display can distinguish an unchanged cell from a missing one.

Run `make cascade-optimize` for the [comparison](../tools/cascade_optimize.py)
against the [1.1 listing](../software/cascade-1.1.txt) at `0ecf11d`.
The middle columns each apply one change to that listing.

| Modeled measure | 1.1 | Preview | Merge | Floor | 1.2 |
|---|---:|---:|---:|---:|---:|
| Contacts before СЧЕТ | 3932 | 3903 | 3907 | 3932 | 3878 |
| Free bytes before СЧЕТ | 1225 | 1238 | 1236 | 1225 | 1249 |
| Free bytes after ОСТАН | 945 | 958 | 956 | 945 | 969 |
| Initial hard-drop polling gap, ms | 431.20 | 401.06 | 427.57 | 431.20 | 397.41 |
| Floor-only clear polling gap, ms | 933.37 | 903.23 | 928.57 | 658.76 | 624.60 |
| Steering polling gap, ms | 97.39 | 97.39 | 97.17 | 97.39 | 97.16 |
| Steering latency, 95th percentile, ms | 120.33 | 120.33 | 118.64 | 120.33 | 118.60 |
| Startup, ms | 975.23 | 944.79 | 964.80 | 975.23 | 934.24 |

The hard-drop measure is the longest gap between polls in the opening
1100 ms, pressing 0 at 100 ms. It covers the first corner on an empty
board. A two-stage clear still takes about 1.3 seconds between polls.
The [timing experiment](../tools/cascade.py) below measures steering
separately. Startup runs from the final ПУСК to the first gameplay poll.

See `build/cascade/optimization/comparison.json` for every orientation,
obstacle and clear case. Separate instrumented listings emit a nonprinting
byte on entry to П8 to check when the scan runs. The timing runs omit
that marker. Use `make cascade-optimize-verify` to repeat selection and
check the winner on both CPU models.

## What changed in 1.1

The biggest saving in typing comes from reusing nine cursor advances
from СА17 instead of repeating their hexadecimal encoding in every
panel command. П6 draws both empty and settled rows. П14 draws a piece
after a move or a deferred key. СА30 holds the eight rotation indices
followed by four gravity thresholds. At level five and above П8 uses 22.

In П1, orientations with the same second cell share an assignment at
М09 or М10. The three cell rows satisfy И01 ≤ И04 ≤ И06. Checking
И06 against the floor covers all three during a hard drop. The anchor
still needs its own bound before the first row lookup.

A new piece enters a board without complete rows. Only the rows it
touches can become full. П5 writes the cells, clears И15 and calls П12
once per distinct row. П12 redraws the row and sets И15 if it matches
СА31. Both rows have identical guards and the only interior characters
are spaces and number signs. A partial row therefore sorts below СА31.
If И15 remains zero, П4 skips the scan. Any clear still requires full
scans because falling cells may fill a different row.

Run `make cascade-optimize-1.1` to reproduce this earlier comparison.
The control is the [1.0 listing](../software/cascade-1.0.txt) at `443ee92`. Compact reuses the panel and row
code, shortens procedure numbers and removes redundant floor checks.
Fast adds the settlement shortcut. The final edition also shares coordinate
and drawing code and uses the gravity table.

| Modeled measure | 1.0 | Compact | Fast | 1.1 |
|---|---:|---:|---:|---:|
| Contacts before СЧЕТ | 4255 | 4015 | 4085 | 3932 |
| Free bytes before СЧЕТ | 1083 | 1192 | 1169 | 1225 |
| Free bytes after ОСТАН | 803 | 912 | 889 | 945 |
| Initial hard-drop polling gap, ms | 592.66 | 543.69 | 429.70 | 431.20 |
| Steering polling gap, ms | 97.30 | 95.60 | 95.60 | 97.39 |
| Steering latency, 95th percentile, ms | 119.64 | 121.71 | 118.53 | 120.33 |
| Startup, ms | 948.47 | 970.44 | 974.81 | 975.23 |

## Reproduce the checks

After [setup](../README.md#reproduce), run `make cascade` for a scripted
game and its final screen. `make cascade-test` also types fixture listings
that set up obstacles through П7 statements. The two-stage test starts
with the following rows at the bottom, shown here from top to bottom.
Each x represents one occupied cell.

```text
...x......
xxx...xxxx
xxxxx.xxxx
```

Drop the starting corner down the middle. Its lower right cell fills the
last row. The isolated cell above falls into the remaining gap, completing
a second row. The test repeats this with five extra 24-byte strings
allocated to check working headroom.

Run `make cascade-bench` for the [timing experiment](../tools/cascade.py).
The result in `build/cascade/timing.json` includes ЛИСТ readings before
СЧЕТ and after ОСТАН. The latter measures free memory after returning to
the interpreter. The extra allocation test exercises peak working needs
during play. The benchmark sweeps right-arrow contacts across a gravity
period near the top, middle and bottom, timing the second character of
the new rightmost pair. It also checks the interval between keyboard reads at
$1F3B in a steering run. Hard drops, settlement and cascades take longer
and can hold up the next key. The keyboard latches only one contact.

`make cascade-verify` compares native and circuit traces through the same
retirement boundary for the release listing and the two-stage fixture.
See `build/cascade/reconstructed.txt` and `chain-reconstructed.txt` in the
same directory for the experimental П7 ROM bytes read during each run,
including startup and loading. Access to an unresolved byte stops the run.
The [П7 reconstruction](p7.md) and [timing model](functional.md#continuous-execution)
remain experimental. Physical hardware compatibility is unverified.

Use `make check-cascade-browser` with the [browser toolchain](../README.md)
to check WebAssembly against the native screen, clock and execution state.
For DAC, export from the committed revision and pair
`build/browser/cascade.json` with the matching live WebAssembly module.

## Checking a refactor against the rules

Run `make cascade-verification` before promoting a listing. The
[reference game](../tools/cascade_reference.py) represents pieces and
settled blocks as sets of cells. It rotates points geometrically and
rebuilds columns from counts after removing full rows. Its hand-worked
examples live in the [rules tests](../tests/test_cascade_reference.py).

The [comparison harness](../tools/cascade_differential.py) types the
current workload on a 4 KiB machine. To start from an obstacle, a particular
orientation or a known generator state, it types a modified copy of the
listing. Initial rows are drawn through П6. Because the release draws
settled and falling cells alike, most runs use a copy that settles as ##
and can show a piece fixed too early or too late. The regression target
repeats its named cases on the release characters. The harness reads the CRT at the first gameplay wait and after
each contact. It checks both characters of each cell, the next piece,
score, level, game-over prompt and return to the interpreter. This checks
visible behavior without depending on where П7 stores the board.

The native [runner](../cosim/realtime.c) stops at keyboard waits in
`--wait-frames` mode. Each W record contains the retired instruction count,
wait address, bell count and full screen in hexadecimal. Seeded games
limit consecutive steering inputs to five before a step or drop so they
stay below the automatic descent threshold. Continuous tests separately
check the screen before and after gravity and after two right contacts
at 620 and 655 ms. The latter must move two columns and descend once
by 1170 ms on 1.2 and 1.3. The circuit replay checks those contacts and a bar
landing over a single central obstacle. A change to polling speed can
shift this timing window. Inspect the event trace before attributing a
difference to the rules.

The regular test suite includes `make cascade-regression`. It checks each
draw in the generator cycle by loading its predecessor seed, so a blocked
spawn cannot truncate the cycle. For example, draw 74 from the original
seed produces 31, still a corner. The longer `make cascade-differential`
and `make cascade-stress` runs use increasing integer seeds from zero.
They mix empty boards, irregular stacks and translated gaps for single
and chained clears. Only the stress run is separate from the verification
target. These samples do not exhaust possible positions or input timings.

Each campaign writes `report.md` and `report.json` in its own directory
under `build/cascade/verification/`. On a mismatch, use the replay command
in the report. It checks the listing hashes and repeats the reduced input
against the stored screen and trace. The reducer removes contacts while
preserving the set of fields that disagree. Preserve a confirmed defect
as a named case in the harness before changing the game.

`make cascade-mutation` first checks the unmodified controls. Each altered
listing must then disagree in the intended field and reproduce that
difference from saved evidence. An interpreter error or broken fixture
fails the run. The mutation directory therefore contains intentional
mismatches even on success. If a refactor moves a fixture or mutation
site, update the corresponding source match and keep its behavioral check.

## Generating geometry on the Iskra

This earlier experiment uses Cascade 1.0. The packed candidate
saved 204 contacts, about 102 seconds at two contacts per second. Generating
the rotations on the Iskra took 178 more contacts than the release. Both
candidates reproduced the pieces, but both slowed steering.

These measurements compare the 4 KiB П7 release at `faa4ff3` with two
experimental replacements for its drawing constants and orientation
branches. Run `make cascade-compare` for the
[comparison](../tools/cascade_geometry.py). It writes complete listings,
cassette kits and `comparison.json` under `build/cascade/geometry/`.
The two experiments share the release board, piece sequence, preview,
rotation cycles, score, gravity and controls.

| Measure | 1.0 | Packed | Procedural |
|---|---:|---:|---:|
| Contacts before СЧЕТ | 4255 | 4051 | 4433 |
| Including geometry dispatch, contacts for geometry | 904 | 700 | 1082 |
| Free bytes before СЧЕТ | 1083 | 1159 | 1012 |
| Free bytes after ОСТАН | 803 | 879 | 732 |
| ПУСК to first keyboard poll, ms | 948.47 | 1504.88 | 1907.27 |
| Longest steering poll interval, ms | 97.30 | 103.76 | 103.73 |
| Steering latency, 95th percentile, ms | 119.64 | 147.57 | 147.17 |
| Worst sampled steering latency, ms | 154.63 | 187.57 | 187.17 |

The geometry count includes the ПМ dispatch and the common М00 label
removed with the orientation branches. Those two statements add 14
contacts to the original estimate. The full-program count includes every
initialization statement. For startup the harness taps the final ПУСК at
time zero, including compilation and first paint. All times are modeled.

Promotion required at most 3829 contacts, a 100 ms maximum polling gap
and 131.60 ms at the 95th percentile. Both candidates missed all three.
Both passed the other limits of 250 ms worst sampled latency, three
additional seconds at startup, 10% gravity tolerance at every level and
100 free bytes after exit. The extra-allocation cascade fixture also
passed. Free memory after exit alone cannot establish peak RAM use.

### What the two candidates share

The [packed initializer](../software/cascade-geometry/packed.txt) stores
four columns in СА18 through СА21. The anchor supplies the first cell.
The columns hold the second and third cells' horizontal and vertical
offsets. Horizontal units are display characters. The second cell has
a bias of two so that a cell one column left can be represented by zero.
The domino repeats its second cell for collision and settlement.

The [renderer](../software/cascade-geometry/render.txt) builds each
draw/erase pair once, before the board takes over the scratch strings.
Horizontal neighbours need no cursor motion. On the next row the first
two characters have already advanced the cursor, so a cell directly
below requires a line feed and two backspaces. The renderer emits the
domino's repeated cell only once. П01 calls the same П13 coordinate
reader during play. This replaces the release's direct assignments with
a subroutine call and four indexed string reads per fit check.

### Generating the packed columns

Inspired by [n0isy's account of startup geometry](https://habr.com/ru/articles/1071018/),
the [procedural initializer](../software/cascade-geometry/procedural.txt)
starts with two adjacent cells. Its third cell goes below the right
cell, to its right, or on top of it. To turn clockwise with the screen
y axis pointing down, map each cell to (−y, x). П7 sorts the three
values `8 + 6x − y`, which orders the rotated cells by row then column
without needing negative index values. Subtract the smallest value to
anchor the result, add one to cover a leftward offset and divide by six.
The integer part is the new row. The remainder minus one is the new column.

For the initial corner the values are 8, 14 and 13. After sorting, the
two non-anchor differences are 5 and 6. Adding one gives 6 and 7,
so both cells lie one row down at columns −1 and 0. This preserves the
release's turn at the left wall. The eight-byte rotation cycle remains
literal in both experiments.

### Checking the experiment

The native test suite includes `make cascade-geometry`. A test listing
prints the generated bytes and calls П01 at every anchor on the empty
board. An independent Python rotation checks all cell coordinates, wall
and floor decisions, cursor sequences, padding and next orientations.
The comparison additionally replays inputs at keyboard waits to compare
screens through a full turn, a rejected turn, repeated drops and restart.
It checks each cassette against its own source since the three programs
have different stored bytes.

Use `make cascade-geometry-verify` to replay both candidates on the
circuit model through the steering demo and the two-stage cascade.
With the browser toolchain, `make check-cascade-geometry-browser`
compares each timed WebAssembly run with its own native snapshot.
Both experiments remain separate from the published game and guides.
