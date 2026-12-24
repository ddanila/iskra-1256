# Night Tide on an experimental Iskra

A custom ROM reads a silent movie from device 8, stores it in RAM and
writes characters to device 5. The 64 KiB machine is an experiment with
the functional model's address space. [Eclipse](eclipse.md) remains the
stock 4 KiB П7 example.

Run `make video-native-report` for the [benchmarks and circuit
checks](../tools/native_checks.py). See `build/native-video/report.json`
and the assembly, ROM, validity map, TAP, archive, trace and manifest in
the adjacent `night/` and `eclipse/` directories. The build uses the
existing assembler and C core. It needs no external movie or browser.

## What fits

Night Tide follows a sailboat across a moonlit headland. A 16 KiB
cassette holds 30 seconds at 64 × 16 and 15 fps. The functional model
completed one loop in 29.9999973 seconds. The largest displacement from
a frame deadline was 1.216 ms. These are nominal CPU times. The display
can change during a redraw.

The [BBC Micro comparison](eclipse.md#would-bbc-micro-video-compression-help)
predicted 45,267 bytes for the Eclipse archive. ISV2 reaches that size.
After conversion the 804 frames occupy 40,704 bytes on tape at 11 fps.
This resamples the *timing* of the existing sequence onto an even grid.
The procedural П7 version uses just 2 KiB of art.

Both circuit models replay five frames on 4 and 8 KiB configurations.
The timed П12 test feeds two synthetic zones with 500 µs slots into
both models and checks every returned byte and the resulting display
transactions. Reading 512 bytes took 2.866 seconds. Extrapolating gives
about 92 seconds to load Night Tide. Even with perfect overlap and a
two-zone head start, a steady supply at that rate would miss frame 24
(counting from zero). The browser uses logical cassette transfers and
preloads the entire movie. Neither the 64 KiB expansion nor this load
estimate has been verified on a physical machine.

## Convert a local movie

Run `make video-native-build INPUT=/path/to/movie.mp4` with FFmpeg,
ffprobe, NumPy and Pillow. Use `make video-fidelity INPUT=…` for comparison
alone. To restrict the search add
`VIDEO_ARGS="--width 48 --fps 10 --mode four"`. The [converter](../tools/native_convert.py)
reads the first video track, ignores sound and assumes square source
pixels with no rotation metadata. It accepts up to 18,000 source frames
and 20 minutes. The timeline starts at the first presentation timestamp.

Inspect `build/native-video/converted/comparison.json`. Sampling holds the
most recent source frame at each output time and rounds duration to a
whole frame. A mean luma change above 35% on a thumbnail marks a possible
cut. A candidate must sample every detected shot in order and change the screen at each cut. Check the
reported source indices and timestamps for brief or subtle cuts that the
heuristic can miss.

The sweep compares binary, four-level, ordered dither, glyph matching,
edge enhancement with temporal stabilization and per-shot selection.
The converter defaults to [Orbit’s ICV3 player](orbit.md). Pass
`VIDEO_ARGS="--legacy"` for the original Night Tide format.
The comparison sheet shows the source, cell brightness and БОСГИ dots
at the start, midpoint, end and worst frame. The silent synchronized
MP4 covers the full selected timeline.
It ranks feasible results by foreground intersection over union minus
mean squared glyph error. Edge overlap adds up to 0.25, changed-cell
fraction costs up to 0.12 and width and cadence add up to 0.1 each.
The score is a heuristic. See the first ten seconds of cell and БОСГИ
previews in the same directory after building. Only profiles that fit in
RAM and pass a paced CPU replay can win. If none fit, the report lists
the rejections and the build fails. There is no automatic truncation,
time stretching or live refill.

## What the ROM executes

The [archive reader](../tools/video_v2.py) accepts ISV1 and ISV2.
ISV2 retains the header, record lengths, repeat counts, CRC and two-second
restart rule. B encodes rows with skips, runs of space or Ж and literals.
E packs a ten-bit cell offset and a two-bit palette index into a
little-endian word. The encoder chooses the shortest legal record.

[Lowering](../tools/native_video.py) validates the archive, expands holds
and translates each frame into two delay bytes followed by one code
sequence per row. Zero skips a row. Codes 1–64 fill spaces and 65–128
fill Ж. Code 129 starts a packed binary row, high bit first. Literals
carry bit 7 set. A high delay byte of 255 loops to the beginning.
The [ROM](../tools/native_rom.py) and tape are a matched pair. The ROM
probes the last page, reads whole 256-byte zones and checks an eight-bit
sum before playback. An E signals a loader failure. The sum catches
simple errors only. Use the manifest digests to check the pair.

Page zero holds counters and pointers. Pages 1–4 store the current
picture with a 64-byte stride. The 64 KiB build places the tape at
$1000–$FFFF, allowing 60 KiB. For small circuit probes the 4 KiB build
uses $0C00–$0FFF and the 8 KiB build uses $1000–$1FFF.

The [runner](../cosim/native_video.c) observes frame completion at $0500.
A first pass measures work between completed screens, including loop
wrap. The second pass uses guest delay loops to approach absolute deadlines.
It checks each visible cell and rejects drift of a frame or more or loop
error over 15 µs. The keyboard is polled between frames. Code 81 toggles
pause, 78 stops and clears, and 0 restarts from RAM.

For browser verification run `make video-native-browser` with Node and
a prebuilt WASI compiler (`VIDEO_WASI=/path/to/wasm32-wasip1-clang`).
It compares native and Wasm ticks, instruction counts, tape positions
and screens through one loop, then checks controls and loader failures.
From a committed checkout `make video-native-export` publishes only Night
Tide and its player to the sibling DAC checkout.
