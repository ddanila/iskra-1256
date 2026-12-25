# How close is the Iskra to full video playback?

**Bad Apple!! plays in full at 64 × 16 and 8 fps.** The silent film lasts
3 minutes 39 seconds and loads from one 60 KiB cassette on the experimental
64 KiB machine. [Watch it in DAC](https://ddanila.github.io/dac/iskra-1256.html#bad-apple).

## The film on cassette

The source is the 30 fps, 512 × 384 copy in the pinned
[BBC repository](https://github.com/bitshifters/bad-apple/tree/f0d6890e3ca7b6dac1008b3cce99f2ceda1c6118),
`touhou bad apple smile.mp4`, with SHA-256
`75d2261d1f75da80a3ba899641def55230c5f8564a310df3cbbe88b8c0ea2abb`.
Keep it outside the checkout and see the [credits and terms](../NOTICE.md).

```sh
make video-local INPUT="/path/to/source.mp4" FPS=8
make video-bad-apple-export   # compare with Wasm, then copy to ../dac
```

Exact screens need 66,939 bytes at 8 fps and 72,704 at 9 fps, over the
61,440 available. The estimates below came out smaller, probably because
the BBC sequence is shorter and coarser. Much of the excess is edge cells flickering
around half brightness. When exact screens do not fit, the
[converter](../tools/native_convert.py) keeps a cell until its brightness
passes the threshold by 0.05, then by 0.1, and delays changes that touch no
other changed cell. At 0.1 the film takes 61,018 bytes. It differs from the
exact picture in 1.1% of cells, and in 50 of 1,024 on the worst screen.
At 9 fps even a margin of 0.3 leaves only 70 bytes and doubles those errors.

The guest draws all 1,752 screens correctly on the machine model, within
25 µs of schedule. The full film has not run on the circuit model or a real machine.

The [player](../software/film/player.asm) is written to be read from top to
bottom. Its introduction maps the ROM pages and the film format, and each
page explains the row codes that it handles. The [builder](../tools/icv4_rom.py)
fills in the settings for one cassette, such as its size and checksum. The
museum offers that filled-in listing beside the film. It assembles to the
published ROM:

```sh
python3 tools/assembler.py assemble player.asm -o build/asm/film
```

## Estimates from the BBC frames

The BBC Micro PNG sequence projects to 59 KiB at 9 fps, leaving four
cassette zones free. At 10 fps the same projection fills the entire 60 KiB
media area plus a 4 KiB ROM prefix. Both estimates preserve the sampled
binary screens.

| Frames/s | Sampled screens | ICV3 bytes | ICV4 bytes | ICV4 after zone padding |
|---:|---:|---:|---:|---:|
| 8 | 1,613 | 71,383 | 55,074 | 54 KiB |
| 9 | 1,814 | 78,399 | 60,264 | 59 KiB |
| 10 | 2,016 | 85,082 | 65,346 | 64 KiB |

## Verified 9 fps playback

Run `make video-ram9` for native checks or `make video-ram9-browser`
to compare the same runs with Wasm. Each uses a custom decoder ROM
with 853 populated bytes. All movie data loads from tape into RAM.

| Original test | Screens | Tape | Maximum timing error |
|---|---:|---:|---:|
| Orbit | 1,971 | 27 KiB | 25.4 µs |
| Seeded row changes | 1,814 | 60 KiB | 23.6 µs |

The second test matches the projected screen count and exercises the
last RAM zone. It changes three or four dense rows per frame and refreshes
the whole display every ten seconds. Its 61,360 bytes leave 80 bytes
before padding. This checks capacity and timing for that workload.
The BBC sequence has a different mix of operations.

The model takes about 2.7 seconds to preload the full test using its
accelerated tape interface. That time is excluded from playback drift
and does not predict physical cassette loading time.

## What the archive measures

Run `make -j3 video-feasibility-report` with NumPy and Pillow. The
[reader](../tools/video_bbc.py) checks the SHA-256 of
`badappl_deltas_as_released.zip` from the local
[BBC revision](https://github.com/bitshifters/bad-apple/tree/f0d6890e3ca7b6dac1008b3cce99f2ceda1c6118).
Set `BBC_ZIP` to an existing copy or `BBC_REPO` to a checkout with the
blob cached. The default is `../bad-apple`. The analysis writes aggregate
statistics to `build/feasibility/bbc.json`. The combined `report.json`
keeps the estimates separate from guest measurements.

The archive contains 5,040 PNGs at 76 × 66 and 4,962 Mode 7 screens with
matching delta files. All 4,961 successive delta comparisons agree.
At the same index 4,929 screens disagree with the PNG projection.
Searching 0–78 frames ahead at sparse checkpoints gives best offsets
growing from 3 to 77. Dropping the last 78 PNGs would leave the drift.
The cause is unresolved. At an assumed 25 Hz the PNG sequence spans
201.6 seconds and Mode 7 spans 198.48 seconds. Neither represents the
219-second Orbit workload.

The study averages the full image into cells using BOX, thresholds at
108 and takes the preceding or coincident PNG at each sample time. It
rounds the total frame count, so 9 fps ends 44 ms early. It restarts
every ten seconds and includes delay bytes, header and terminator.
All seven changes above 35% mean absolute brightness difference survive
at the three rates above. This heuristic can miss edits. It cannot certify
the original shot list, aspect ratio or perceived detail on a real CRT.

## What buys another frame per second?

The [ICV4 reader](../tools/icv4.py) retains the [ICV3 frame mask](orbit.md#icv3-guest-tape)
and uses binary rows only. A row with one to four transitions costs one
byte per transition. The tag and high bits of continuation bytes carry
the first column and starting colour. More complex rows can use explicit
edges or a packed bitmap. The [guest](../tools/icv4_rom.py) also supports
individual toggles, XOR spans, one-cell rotations and copies from the
current row above or the previous screen below. Validate the complete
stream on the host before loading its matching ROM.

At 10 fps the optional predictors together save 1,954 bytes. Counting
each independently overstates the gain. A 32-row cache would save at most
140 more bytes under the tested policy with two-byte references and
256 bytes of packed storage. [Outer coding](../tools/video_outer.py)
estimates 61,803 bytes for Huffman including 256 code lengths, still
363 bytes over RAM before padding. Zero-escaped runs and the 256-byte
LZ window both grow the data. These are size estimates without guest decoders.

Holding isolated cells near changes and applying threshold hysteresis
reduces the 10 fps estimate to 61,184 padded bytes. It alters 0.32% of
sampled cells overall and at most 20 of 1,024 on any screen. The test
falls back to the exact projection at detected cuts and above 2% error.
That leaves just one spare zone. Prefer 9 fps when exact cell values matter.

## What ran on the machine model?

`make video-capacity-bench` runs without the BBC archive. The
[diagnostics](../tools/icv4_bench.py) check every completed screen and
loop back to the first. [Orbit](orbit.md) ran for 219 seconds at 8 and
10 fps. The 10 fps run used 28 KiB on tape, or 24 KiB with the first
4 KiB in ROM. The banked image occupies 5,356 populated ROM bytes
including data. Its low-bank directory selects one of 32 high-bank pages,
each with a TABLE routine and 128 payload bytes.

At 10 fps a seeded dense sequence filled all 240 RAM zones plus the ROM prefix.
Its slowest unpaced screen interval was 89.81 ms. Separate full-screen
tests with two, four and eight transitions per row stayed below 75 ms.
These samples leave room for 10 fps on the nominal instruction clock.
They give no worst-case guarantee for another sequence. Reference and
edge circuits agree on short 4 and 8 KiB runs including the bank handoff.
`make video-icv4-browser` checks full Orbit traces in Wasm with the
[existing toolchain](native-video.md). The stock П7 path remains unchanged.

Preload the tape. A single-zone П12 model test inserts a delay after
each byte. The full zone survives a 367.3 µs maximum gap from completion
to the next request. At 378.9 µs only two bytes arrive before status 3.
The modeled supply of about 176 bytes/s also falls short of the 9 fps
average of 299 bytes/s. See the [refill trial](orbit.md#storage-experiments)
and [bell evidence](orbit.md#bell-evidence). The player is silent.

## Local playback in DAC

Use FFmpeg and ffprobe with NumPy and Pillow installed for the system
Python. Choose a local video you have permission to convert. Keep the
source outside the checkout or under the ignored `build/` directory.

```sh
make video-local INPUT="/path/to/clip.mp4"
```

After a successful run, open [Your own video in DAC](https://ddanila.github.io/dac/iskra-1256.html#local-video).
Select `build/native-video/local/movie.iskra-video` and press **Play local video**.
The converter reads only the video track. It samples at 9 fps, checks
64 × 16 binary screens and guest timing, and requires the cassette to
fit in 60 KiB. It may hold edge cells to get there, as described for
[the film](#the-film-on-cassette). If the result is still too large, try
`FPS=8` or a shorter clip.
A failed conversion leaves the last successful file in place. See
`build/native-video/local/comparison.json` for rejected candidates.

The [local file](../tools/local_video.py) contains a versioned header,
the guest ROM, the cassette and a SHA-256 checksum. The checksum detects
damage. Use your own output since it contains guest instructions.
The browser loads the museum emulator and reads your file in memory.
Changing the playback selection or closing the panel releases the file.
The museum export only includes the built-in examples and the released film. See the
[media credits and distribution notes](../NOTICE.md).

For separate ROM, tape and visual comparisons use
`make video-native-build INPUT=clip.mp4 VIDEO_ARGS="--icv4 --ram-only --width 64 --fps 9 --mode binary"`.
The converter uses source timestamps, fits the aspect ratio, restarts
at detected cuts and verifies guest deadlines. Its sizes can differ from
the archive estimates. The RAM-only option rejects payloads over 60 KiB.
Omit it to allow the first 4 KiB to move to ROM when needed. Keep the matching player and tape together.
