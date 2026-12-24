# Reef Crossing

Open the [live Iskra](https://ddanila.github.io/dac/iskra-1256.html#video),
choose **Load Reef Crossing** and press **ПУСК**. Two fish swim past a reef,
the image reverses polarity and the loop repeats. Use **ОСТАН** to return to
the prompt. The [listing](../software/video.txt) runs on stock П7 with 4 KiB
of RAM. The animation is original and silent.
See [Night Journey](journey.md) for a stock player that loads panoramic scenes from cassette.

## What fits

The program keeps twenty 65-character strips in string variables. Each step
prints a moving 48-character window from each of ten strips. The fish and the reef
move in opposite directions. A second set of strips gives the
negative image. This makes adjacent frames share storage and avoids decoding
individual pixels in П7.

On the nominal emulator clock the 36 frames took 5.739 s, or **6.27 fps**.
The picture occupies 48 × 10 cells at column 8, row 3 on the 64 × 16 screen
(counting from zero). A full 64 × 16 redraw with literal HEX commands alone
took 365 ms in a separate loop. Even cursor tabs cost about as much as printing
a character. The measurements describe guest time. Physical display persistence
and actual tape speed still need measurements on a machine.

## Reproduce the checks

Run these targets from the repository root. Reports go under `build/video/`.

| Command | Result |
| --- | --- |
| `make video-demo` | Terminal preview at the measured frame times |
| `make video-test` | Check the listing, keyboard workload, display stream, loop timing and codec |
| `make video-verify` | Compare native and circuit execution through the stop key |
| `make video-bench` | Compare individual writes, runs, cursor motion, rows and full screens in both display modes |
| `make video-rom` | Assemble and verify the experimental native player |
| `make video-tape-bench` | Measure П7 load speed and replay both buffered ROM variants |
| `make video-report` | Run the benchmarks and combine their JSON results |
| `make check-video-browser` | Compare the browser machine with the native snapshot and export the committed listing |

## Convert your own video

Use Python with NumPy and Pillow. Set `VIDEO_PYTHON` to select the interpreter.
Local video input also needs FFmpeg and ffprobe. The converter discards audio.
Try the built-in scene first, then use its preview as a short test input.

```sh
make video-convert
make video-convert INPUT=build/video/reef/cells.gif FPS=5 MODE=binary \
  VIDEO_ARGS='--width 48 --height 10 --limit 4 --stock --rom'
make video-convert INPUT=my-video.mp4 FPS=5 MODE=glyph \
  VIDEO_ARGS='--width 64 --height 16 --limit 150'
```

Look in `build/video/reef/` for the built-in scene and `build/video/converted/`
for the latest import. Copy results you want to keep before the next conversion.
Compare `cells.gif` with `bosgi.gif` to see the effect of the [БОСГИ](bosgi.md)
glyphs. Previews use the requested frame rate and cover up to ten seconds.
The full stream is in `clip.isv`, with measurements in `stats.json`.

Choose `binary` for space and Ж, `gray` for four levels or `glyph` to match
the active 5 × 7 masks of the display reference. Use `--crop X Y W H` before
scaling and `--threshold` between 0 and 1 for binary conversion.
The input limit is in frames, up to 18,000.

- `--stock` compiles changed rows into HEX output and delay loops. It writes
  `stock.txt` only after a successful П7 replay. Check `stockFps` for achieved
  speed. The exporter caps programs at 240 statements and 20 seconds. RAM
  often runs out much sooner. Reduce the frame count or picture size if needed.
  The dedicated strip listing fits more animation than this general exporter.
- `--rom` accepts 48 × 10 binary clips up to 90 frames, subject to ROM space.
  It emits `player.asm`, `player.bin` and `player.valid`. This is a separate
  unpaced speed benchmark that starts at address zero and draws at the origin.

## Storage and playback

The host checks every ISV1 stream by decoding it back to cells. The little-endian
header contains the magic, one byte each for width, height and fps, then a
32-bit frame count. Records contain a 16-bit repeat count, 16-bit body length,
and CRC32 of the encoded count and body. Each two-second interval starts with
an independent image. The [encoder](../tools/video_codec.py) scores candidates
by storage, estimated decoding work and output cost. It can select packed bits
(K), packed-byte replacements (D), runs of skip, light, dark or invert (R),
row spans (S) or literal cells (L). The host specializes these records for
each player. The stock machine does not parse ISV1.

The standalone ROM uses K and D. For Reef Crossing, 440 bytes of code and
2,192 bytes of payload in a 16 KiB image achieved **42.61 fps** on average.
The slowest frame took 26.38 ms. This measures the decoder and output loop
with data already in ROM.

A stock П7 save and reload through the modeled [П12](p12.md) gave 3,584 bytes
in 25.865 s, or **138.6 B/s** including overhead. At 5 fps the 2,403-byte ISV1
clip needs **334 B/s**. The prefill simulation predicts a stall on frame four
with one zone or frame eight with two.

A separate ROM test feeds twelve synthetic 256-byte zones using pulse timings
from the П7 recording. Both machine models reproduce the frames in bursts.
One buffer delivers three frames after 1.41 s. Two deliver six after 2.87 s.
Both finish reading at 17.40 s. Extra buffering changes the gaps without
sustaining 5 fps. For this clip, keep playback data resident.

Design references include the [BBC Micro](https://github.com/bitshifters/bad-apple),
[Arduino](https://github.com/zheka2304/arduino-bad-apple) and
[terminal](https://github.com/panzi/bad-apple-terminal) projects. No source
video, soundtrack or frames from those projects are included.
