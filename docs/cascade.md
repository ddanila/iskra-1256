# Cascade · КАСКАД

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
A moving piece only appears on the CRT. П01 checks its proposed coordinates
before the program erases the previous image. СА22 through СА29 each store
a pair of twelve-byte sequences for drawing and erasing one orientation.
Relative cursor commands inside a sequence let П7 print the whole piece
in one statement.

П10 advances a fixed seed of 3 by multiplying by 5, adding 1 and taking the
remainder modulo 97. The next piece is a corner for values below 32, a bar
for 32 through 64 and a domino otherwise. Restart repeats the sequence.
П08 clears all full rows before П09 packs the remaining columns down.
Scanning again finds any secondary clear. A blocked spawn ends the game.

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
period near the top, middle and bottom, timing the second X of the new
rightmost pair. It also checks the interval between keyboard reads at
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
