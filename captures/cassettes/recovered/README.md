# Reading the recovered Iskra cassette

The [catalogue](catalog.json) follows the tape in the direction of
`iskra1256.wav`. File names start with the zero-based zone number.
Repeated recordings have their own entries. Equal SHA-256 values indicate
identical bytes. The directory names describe the evidence for each copy.

## Load a program

The [monthly table](verified/080-months.tap) is a П7 program. From the
repository root, load it without executing it.

```sh
make functional
python3 tools/cassette.py verify captures/cassettes/recovered/verified/080-months.tap
```

The same file can be opened in DAC's **Memory & cassette** view.
The programs select devices and print tables with monthly columns.
For a worked comparison, inspect the row for March 1989 in the programs at
zones 147 and 189. One prints 37 and the other 27. Both print a total of
5375. Preserve this difference even if one entry looks like a mistake.
The years in these tables do not establish when the tape was recorded.

The [ПРИБОР 2А checklist](verified/035-pribor-2a.tap) contains text fields
about inspection and repair. Use the character reader for this file.

```sh
printf 'ВВОДА(,СА01,46)\n' | ISKRA_TAPE_IN=captures/cassettes/recovered/verified/035-pribor-2a.tap python3 tools/console.py
```

This checks that the ROM consumes the file. The generated
`035-pribor-2a.txt` shows the full fields, including text longer than
the destination variables. The first copy has a dropout. The
[reconstruction](reconstructed/000-pribor-2a.tap) uses bytes 62 through
85 from zone 51 to repair zone 16. The surrounding zones and the rest of
the forward reading match. See the catalogue for both observations and
the replacement. The evidence supports a repeated recording but cannot
exclude an original difference inside the dropout.

## Reproduce the evidence

Use Python 3.11 or later with NumPy, SciPy and Pillow, Git LFS, and the
native build dependencies. The committed TAP files work without the WAVs.

```sh
make cassette-fetch
make cassette-recovery-test
```

Use `make cassette-analyze` for measurements alone or `make cassette-recover`
to generate images and run ROM checks without comparing to this archive.
The test target rebuilds from audio, runs synthetic controls, compares
the resulting archive byte for byte and leaves evidence in
`build/cassette-recovery/`. No target executes recovered programs.

- Each CSV records one second per row. The PNG above the spectrogram shows
  the left-channel amplitude envelope. Each column covers one second.
  The bottom row is DC and frequency increases by 10 Hz per row.
- The NPZ files hold pulse positions for each stereo channel. In
  `zones.json`, compare the cell rates, channel disagreements and candidate
  readings. Frame ranges include the first and last detected edges in
  channel zero, ordered by the catalogue's source list. Divide by 44,100
  for seconds. Zone and byte ranges exclude their upper bounds.
- Text files render the fields using KOI8-R for high bytes and leave
  ASCII unchanged. Spaces at line ends are omitted. Use the TAP files
  for exact bytes. For each distinct program the ROM must load and save
  identical bytes. Each distinct load also compares native and circuit
  execution through the next keyboard wait, including RAM and tape state.

## How the tracks fit

The stereo channels in each WAV are very similar after a small delay.
For example, the median correlation for seconds with left-channel RMS
above 400 in the first recording is 0.99848 at a lag of seven frames.
The two Side 2 copies first differ by more than 20 PCM units at frame
77,689,344. Their later timing differs. Both produce the same intact
zone bytes. Treat shared audio as a single observation.

Pair the first forward region with the last Side 2 region, reversing
both region order and pulse order on Side 2. A falling edge in the first
recording supplies a one. A rising edge in Side 2 supplies a zero.
Both tracks mark the separator. This agrees with the line functions in
[005-33 table 3](../../../docs/cassette.md). The playback equipment and
actual recording speed are unknown.

The [signal reader](../../../tools/capture_signal.py) measures a difference
over 20 frames. It estimates the cell period per region near 93 frames
and counts whole cells between adjacent pulses. Counting backwards from
the final separator limits the effect of a missing start. The observed
rates are about 470–480 cells per second. An intact region begins with a
shared pulse at slot 0, then ten empty slots. The first word occupies
slots 11 through 20. The last separator is at slot 2570.

The [decoder](../../../tools/capture_recovery.py) accepts a pulse on either
stereo channel of a track. It requires complementary tracks in the first
nine positions and a shared tenth pulse. The first eight positions give
the byte, least significant bit first. Zone 0 begins with 01 1F this way
and 80 F8 with the opposite bit order. The ninth position reads zero
even as the data changes parity. The synthetic codec's trailing parity
assumption does not describe this tape. No additional checksum is assumed.

## Material outside the verified archive

Experimental paths in the catalogue are relative to the build output.
Verified and reconstructed paths are relative to this directory.

- The numeric fields at zones 33 and 68 start with 46 followed by zeros.
  Character input consumes the image. Numeric input with
  `ВВОДА(,А01,16)` stops at the missing П7 byte $23C5. This leaves
  numeric conversion unverified.
- Zones 70 through 79 contain the end of another program including rows
  for 1980 and 1981. The beginning of zone 70 is clipped. The first bit
  is inferred from the continuation marker. Compare `fragment.bin` with
  `experimental/070-fragment.tap`. The latter inserts 01 before the
  surviving fields and removes one padding zero. It round-trips through
  the ROM. The missing earlier statements remain unknown.
  `sequence.bin` retains all zones in order including the repaired text
  and the candidate fragment.
- Before 531.5 seconds on Side 2 the signal has a different format.
  Short and long cycles encode zero and one, most significant bit first.
  After nine sync cycles the header begins with A5, an eight-byte name
  and a type byte. Bytes 10 and 11 give the length, low byte first.
  Skipping two bytes after each 256-byte block yields linked lines
  consistent with tokenized BASIC starting at $081E. The trailer verifies as a complemented CRC-16.
  The recording machine remains unidentified. See `periods.json` and the
  `iskra1256_side2/` binaries. The damaged passage in `dop` uses the
  highest scoring timing path shared by both channels. The catalogue
  records the alternatives. The last file, `nomer9`, ends early.

### Revisiting Side 2

Run `make basic-identify` after analysis. The recording comparison in
[the literature guide](../../../docs/literature.md#side-2) checks the
PC cassette hypothesis. It uses the raw periods, including
the repaired region, without changing the retained audio or TAP archive.
