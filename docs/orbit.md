# Orbit · Орбита

[Play Orbit in DAC](https://ddanila.github.io/dac/iskra-1256.html#orbit).
The 64 KiB experimental machine plays a 219-second silent film at 64 × 16
and 10 frames per second. A custom ROM reads a 33.5 KiB tape before the
first frame. The only artwork available to this version of the guest
comes from the cassette. The historical 4 KiB П7 machine still runs
[Eclipse](eclipse.md).

## Reproduce the experiment

Run `make -j4 video-cinema-report` with FFmpeg, Pillow and NumPy installed
for the system Python. Read `build/cinema/report.json`. The adjacent
`orbit/` directory contains the generated assembly, reader image,
validity map, tape, ISV2 archive, manifest, completed-screen trace and
display transactions. Watch `synchronized.mp4` to compare source, cell
brightness and actual glyph masks, or open `comparison.png` for the
first, middle, last and worst matching frames.

| Command | Measurement |
|---|---|
| `make video-orbit` or `make video-full-bench` | Generate [source frames](../tools/orbit.py) at 30 Hz, then test three geometries at 10 and 8 fps |
| `make video-compression-bench` | Isolate each encoding, remove each in turn and measure cursor movement |
| `make video-dictionary-bench` | Compare global and scene dictionaries including their storage |
| `make video-rom-hybrid` | Move movie bytes to the high bank and check guest lookup |
| `make video-stream-bench` | Compare one and two pages of working storage on a timed П12 |
| `make video-sound-probe` | Trace bell commands and intervening display writes |
| `make video-cinema-browser` | Check the entire Wasm loop and keyboard and loader behavior |

The browser check follows the [same prebuilt WASI workflow as Night Tide](native-video.md).
From a committed checkout `make video-cinema-export` copies the verified
Orbit assets into the sibling DAC checkout. Local conversions stay in
`build/native-video/converted/`.

## What fits

The film follows an observatory, launch, ascent, orbit, eclipse, re-entry,
landing and the night sky. Each sampled screen comes from the preceding or
coincident source timestamp. The eight cuts are fixed before encoding.
The matrix compares independent redraws every 2, 5 and 10 seconds within
each scene. Each geometry and cadence gets a CPU replay of its smallest
candidate. The selection prefers 10 fps and then the widest screen.

At 10 fps the [adaptive encoder](../tools/cinema.py) needs 34,135 bytes
before padding to whole 256-byte zones. Disabling relative binary edits
increases that to 53,776. For a single edit at column 63 the modeled
interval from the previous completed screen is 3.7141 ms with cursor
movement and 5.7209 ms with a run-encoded row. The encoder favors the
shortest legal row and uses the sparse path on equal lengths. The guest
replay checks deadlines before accepting the result.

The 4 × 4 dictionary trials use 16, 32, 64 or 128 entries ranked by
frequency among changed tiles. A tile costs 16 bytes plus two bytes per
reference. Even the best dictionary increases this film's size. The
circuit fixture uses a repeating pattern where tile reuse does pay off.
Its slower 4 fps cadence allows a full dictionary redraw.

The functional model completed 2,190 frames and returned to the first
screen in 219.0000049 seconds. The largest displacement was 25 µs on
the nominal instruction clock. These timings exclude the initial load.
The complete run uses the functional model and its Wasm build. Reference
and edge circuits check short common-memory windows including bank
crossings, dictionary use and cassette service. The real 64 KiB
expansion and physical display timing remain unverified.

## ICV3 guest tape

The first eight bytes contain ICV3, width, height, cadence and a reserved
zero. Each frame carries the [Night Tide delay pair](native-video.md#what-the-rom-executes).
The high byte 255 ends the loop. The guest operates on the validated tape
with a matching ROM and a simple loader sum. The host checks complete
records, bounds and round trips. Use the manifest hashes for integrity.

| Mode | Guest action |
|---|---|
| 0 | Hold the current screen for another frame |
| 1 | Invert a binary screen |
| 2 | Read a big-endian changed-row bitmap, top row first |
| 3 | Apply a counted list of tile position and dictionary index pairs |
| 4 | Load a counted dictionary before the following mode |

Mode 2 uses the earlier packed and run formats. Codes 130–158 toggle
1–29 binary cells, each preceded by its horizontal gap. The guest emits
cursor-right commands for the gap and prints the new glyph. Code 159
copies a literal span at a specified column. The [guest decoder](../tools/cinema_rom.py)
uses pages 1–4 for the screen, 5–12 for optional dictionaries and
$1000–$FFFF for up to 60 KiB of tape. Orbit ends at $95FF inclusive.
The browser displays guest output and checks the published files. It
never expands frame packets.

## Storage experiments

The hybrid loader uses BANK to reach a directory at $2000. Each logical
256-byte page uses two physical ROM pages, each with a local TABLE
routine. A 15-page prefix moves 3,840 bytes off tape, leaving 30,464
bytes there. The image uses 4,956 populated bytes including the data.
Unused holes are fragmented. This experiment and the separate banked
dictionary probe are excluded from the RAM-only result.

At 256 bytes per 1.4532529 seconds of nominal travel the average supply
would cover the movie. An ideal continuous producer would need only one
zone of initial data. The timed experiment attempts 18 transfers between
frames after loading the first zone. Both variants read 274 correct bytes
and complete two screens before a status 3 response. The whole-zone
variant misses its deadline. Extra RAM by itself cannot service the drive
while the CPU draws. The probe also covers a damaged separator, missing
final zones, slower tape travel and restarting from intact preloaded media.
Recovery means restarting the player. There is no automatic resynchronization
or verified continuous streaming.

## Bell evidence

The programming appendix, table 19 on page 158, calls display code 7
«Звонок». In the [БОСГИ drawings](../third_party/schematics), the functional
diagram connects ФЗ to the speaker. Memory block 3.065.101 Э3, figure 7,
shows КМЗВ on pin 3, a 500 Hz input on pin 41, the C15 timing network
and ИЗВ on pin 9. This supports a gated tone. The drawings reviewed here
do not establish programmable pitch or amplitude.

The diagnostic sends two closely spaced commands, writes A, waits roughly
98 ms, sends another bell and writes B. The two circuit models agree on
the display sequence. The emulator counts commands. It cannot establish
the audible envelope. On a physical terminal compare pin 3, pin 41 and
pin 9 during isolated and repeated requests. Measure pulse width, retrigger
behavior and whether intervening display writes affect the signal.
