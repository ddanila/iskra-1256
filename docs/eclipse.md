# Eclipse on stock П7

Open [Eclipse in DAC](https://ddanila.github.io/dac/iskra-1256.html#eclipse),
choose **Load Eclipse** and press **ПУСК**. A bird climbs above the hills,
the moon turns dark, and a skyline takes shape. The silent loop ends on
the same blank frame that opens it. **ОСТАН** returns to the prompt.
Use the live clock controls to pause, resume or change speed.

DAC enters the [listing](../software/eclipse.txt) through the keyboard and
mounts a data cassette. Download both from the exhibit to keep a copy.
The tape contains artwork for ВВОДА. Loading it as a program with ВВОДП
will fail. The browser accelerates the initial read. During playback
the stock 4 KiB machine draws every character and controls every transition.

## What fits

The [scene compiler](../tools/animation.py) turns the
[editable show](../software/animation/eclipse.json) into string operations
and integer loops. П7 loads 24 strips of 64 characters from eight tape zones.
It builds three more strips in RAM by joining hills to towers. The reverse
transition reads those same strips backwards through a moving window.
Fixed moon rows share the first half of the negative wipe. Identical print
blocks become procedures. During the ascent, the lower four rows only need
printing at the start of each pass.

The editor reported 1,522 free after entry. To check room during playback,
the full loop was repeated with additional string slots reserved. Even one
more 64-character slot triggers error 20, so the program has no slot to spare.

| Eclipse measurement | Nominal result |
| --- | ---: |
| Modeled cassette load | 12.21 s |
| 804 frames from first home to loop restart | 73.47 s |
| Average rate | 10.94 fps |
| Median / 95th percentile / longest interval | 90.97 / 109.15 / 111.34 ms |
| Device 5 writes per loop | 201,268 |

Timing excludes typing and separates loading from animation. These are
emulator measurements. Real CRT refresh, partial redraws and tape speed
remain unmeasured.

## Rendering benchmarks

Run `make animation-bench`. The [benchmark](../tools/animation_bench.py)
times eight offsets of each П7 loop between successive home commands,
including loop overhead. The 48 × 10 window uses the 64 × 16 mode.

| Update, fps | 32 × 8 | 48 × 10 | 64 × 16 |
| --- | ---: | ---: | ---: |
| Grouped full rows | 12.45 | 7.44 | 3.66 |
| One statement per row | 6.89 | 4.76 | 2.62 |
| Opposing layers | 12.15 | 7.33 | 3.63 |
| Two changed rows | 34.92 | 28.81 | 24.28 |
| Centered 8 × 2 rectangle | 39.79 | 34.63 | 30.30 |

Use grouped output for camera movement. On bigger screens, preserve
unchanged rows. The larger windows missed the 8 and 5 fps full redraw
targets. For small sprites, redraw the surrounding strip to restore its
background. Replacing binary art with four glyphs cost the same in the
full-row test. Indexed poses and shared procedures had a small overhead.

See `build/animation/bench.json` for instruction counts, output sizes,
timing distributions, editor memory deltas and tested scratch allocations.
`media.json` compares [cassette layouts](../tools/animation_media.py) using
the same П7 artwork. Three files consumed 2,304 bytes and 13.61 s in total,
with about 4.54 s per read. Retaining the art and reading one small cue file
per shot required 7,680 bytes and 45.05 s including preload. File framing
cost about 2.99 s per cue. Those are transport experiments. Eclipse keeps
the choreography in the program and reads one file.

## Author a show

Copy the scene JSON to a new name such as `software/animation/flight.json`.
Run `make animation-compile SCENE=flight`. The GIF preview needs NumPy and
Pillow in `VIDEO_PYTHON`. The regular machine checks use the project Python.

- Art consists of rows up to 32 cells wide. Space, dot, plus and `#`
  map to space, dot, plus and Ж. Short rows are padded.
- A shot cuts to a list of layers. Each names one `pan`, `sprite` or
  `wipe` artwork, a zero-based top row `y` and a horizontal step `dx`
  of −1, 0 or 1. Pans and sprites wrap horizontally. Later layers
  replace entire rows, including spaces. Rows outside the display clip.
- A sprite can alternate with a same-height `pose` every four steps.
  `panY` lists vertical offsets for the sprite bands, one per pass.
  For example, `[1, 0, -1]` moves the bird up twice across three passes.
- A wipe moves left from the named art to blank, its `invert` negative,
  or a same-height `to` image. Moving right reverses the transition.
- A normal pass has 32 frames. A wipe includes both endpoints in 33.
  `bounce` gives a 64-frame return trip. `repeat` repeats the pass at
  each offset. `hold` adds guest delay loop iterations per frame.

Inspect `build/animation/flight/` for the listing, recording commands,
data tape, reference frames, timings and preview. Reduce distinct strips
or shots if memory runs out. Compilation includes a cold guest replay.

## Verify the release

- `make animation-demo` shows the frames at guest intervals in a terminal.
- `make animation-test` checks the release listing, reconstructed display
  including retained rows, loop boundary, timing and tape size.
- `make animation-verify` adds RAM pressure, ОСТАН in each shot and
  [П12](p12.md) recording and replay on both CPU models through the
  second loop's first frame. See `build/animation/eclipse/verified.json`.
- `make check-animation-browser` compares every completed frame and
  instruction count with WebAssembly and checks the final tape position.
  Export the listing from a committed Iskra revision before updating DAC.

The [БОСГИ](bosgi.md) preview shows completed frames. DAC renders the
running machine and can show a row while it is being written.

## Would BBC Micro video compression help?

Run `python3 -m tools.animation_reference` to compare packet sizes on the
same 804 Eclipse frames. The [Bitshifters encoder](https://github.com/bitshifters/bad-apple/blob/f0d6890e3ca7b6dac1008b3cce99f2ceda1c6118/mode7video/mode7video.cpp#L382-L488)
chooses between two-byte cell changes and a row representation. Its
[6502 player](https://github.com/bitshifters/bad-apple/blob/f0d6890e3ca7b6dac1008b3cce99f2ceda1c6118/6502/m7vplay.6502#L723-L869)
can skip an unchanged row, fill runs of background or foreground and
write individual mixed cells.

The [size model](../tools/animation_reference.py) maps the extremes to
space and Ж and counts dots and plus signs as literals. Starting from a
blank screen, the two strategies together need 39,482 bytes before any
outer compression. With ISV1's framing, repeat counts and two-second
restart points at 11 fps, choosing the smaller of the existing and proposed
records would reduce 103,553 bytes to an estimated 45,267 bytes.
That figure assumes distinct one-byte packet tags and includes no decoder
cost. The existing player and file format are unchanged.

[Night Tide](native-video.md) now measures the decoder and replays Eclipse
on a custom ROM. For Eclipse the 2,048-byte procedural tape still wins.
The comparison requires no BBC checkout or external video.
