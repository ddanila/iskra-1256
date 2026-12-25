# Can stock П7 load software through 015-11?

**Yes, with a cassette as intermediate storage.** On the modeled 4 KiB
machine a typed receiver accepts source characters from device 32, checks
them and writes a program-compatible record on the internal 005-33.
After rewind and СБРОС, the original П7 loader compiles the new program.
If a recorded cassette is available, load that directly. The analog route
needs the optional interface, a precisely timed voltage source and a blank
tape. It does not meet the 2× speed target.

## Reproduce

Run from the repository root with the usual native build tools.

| Command | Evidence under build/loader |
|---|---|
| `make analog-loader-probe` | Device routing, unrestricted control, timed projection and padding counterexample |
| `make analog-loader-test` | Also the checked data block, damaged program rejection, two-line cassette write and cold replay against the circuit processor |
| `make analog-loader-bench` | Adds larger programs, whole images in strings, signal sensitivity and modulation trials in bench.json |
| `make analog-loader-report` | Regenerates the full experiment as report.json, including timings, instruction counts, RAM, contacts and transcripts |
| `make analog-loader-export` | From a committed revision, also produces example.json for DAC's src/iskra-loader.json |

No Rattle build, browser, external audio or downloads are required. The
ordinary test suite exercises framing, clock conversion and signal logic.
The longer experiments run on request. The current [П7 image](p7.md)
includes existing researched bytes and unresolved areas. All runs keep
its validity guards. No ROM patches, emulator RAM writes or automatic
insertion of received text as keyboard input are used.

## Why ordinary tape bytes fail

[Programming manual 681](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
§5.9, scans 40–42, assigns selector 6 to ВВОДП and 12 to ВВОДМ.
See also §§5.12 and 6.1 and the [converter tables](supplement.md).
After СЕЛЕКТ(6,32,0) and F07 command 11 with selector 32, П7 reads
alternating commands 12 and 14. With an unrestricted 512-byte
replay it loads the calibration program and prints 5. This control
deliberately omits ADC constraints.

On the timed ADC each pair is a sign and magnitude word. Even offsets
are limited to hex 00, 01, 80 and 81. The actual record starts
`01 1F 32 2B` and its closing zone begins with `1C` at offset 256.
Neither 32 at offset 2 nor 1C at 256 fits. Clearing the unrepresentable
high bytes stalls the test through its 250,000-instruction bound.
Interleaving zeros before source characters in the unrestricted fixture
produces error 52. This excludes exact replay of these images through
this protocol. Other possible encodings remain open.

[Whole-image staging](../software/analog-staging.txt) receives one byte
per sample and copies low bytes into strings. The benchmark compares
the entire 512- or 768-byte result in RAM with firmware-generated media.
Strings are data. The attempted raw ВЫВОДМ path reaches the unresolved
[dispatch at $20E8](literature-deep.md#п7-output-at-20e8).

## A working receiver

[The two-line bootstrap](../software/analog-bridge.txt) uses the ±5 V
range on channel 1. Each byte becomes a positive level in 10 mV steps.
It starts with hex 55, line count, the big-endian sum of source bytes
and two reserved zero bytes. The fixed-size read checks the marker,
count and sum before writing. The marker checks alignment at a known
start. There is no search for a late sender. An additive checksum can
miss compensating errors.

Each source line occupies exactly 12 bytes. ВЫВОДА inserts the same
line separators and zone framing as ВЫВОДП for these strings. Padding
a shorter statement with spaces can cause error 52. The test compares
every recorded flux event with the ROM's normal program save and also
loads the result on a fresh machine. The continuous trial keeps the
same transport and sends F04(2), СБРОС, ВВОДП(,), ЛИСТ and СЧЕТ.
These are destructive operations on the simulated scratch session.
The printed 5 comes from the received program.

To convert an existing reviewed unnamed П7 cassette with 2–24 such lines,
run the following after building the probe.

```sh
python3 -m tools.analog_loader encode --tap build/loader/rows-2.tap
python3 -m tools.analog_loader wav --wav build/loader/local.wav --start 20096332
```

The first command produces local-receiver.txt, local.wav and local.mv.
Use the **reported start tick** for your specific listing in the second
command. The example is for the two-line fixture. It converts mono
PCM16 to an MV1 stream with an absolute start in 100 ns ticks, sample
rate, count and signed millivolts. These are emulator inputs. A WAV file
does not establish the voltage at a physical input.

The [converter profiles](conversion.md) add phase-sensitive sampling.
By default the circuit library accepts `ISKRA_VOLTAGE=path.mv`. At each conversion
completion the source is indexed by elapsed CPU time, including missed
conversions during a hold. Its level is zero before and after the file.
The experiment calibrates the first read once against silence. It then
uses a fixed 190.4 µs symbol period without read feedback. The ADC
continues to convert every 48 µs. The separate `ISKRA_ADC_CONTROL`
fixture accepts exactly 512 arbitrary bytes. With `ISKRA_LOADER_TRACE=1`,
I rows contain ticks, PC, device, command, output, status, input and W1.
J rows give CPU ticks and transport nanoseconds at keyboard waits.

## Measured comparison

Nominal seconds on П7 with 4 KiB, from the final start contact to the
post-load prompt. The analog column includes receiving, checking, saving,
rewinding, clearing and reloading. The direct column starts with an
already recorded cassette at the beginning. Both use the timed
[П12 transport](p12.md). Listing and executing are verified separately.
The CPU clock uses table 1 retirement estimates. The drive retains its
own nominal clock. These are simulations, not physical measurements.

| Source lines | Source bytes | Cassette | Analog with cassette |
|---:|---:|---:|---:|
| 2 | 24 | 3.13 s | 7.38 s |
| 10 | 120 | 3.59 s | 10.31 s |
| 24 | 288 | 4.40 s | 15.46 s |

The report also estimates cold startup at four contact tokens per second.
For two lines the bootstrap requires 428 tokens and 96 string bytes.
Including the command sequence and CPU time gives about 120 s versus
4.66 s. Human delays and manual signal alignment are unknown.

For the separate [124-byte data receiver](../software/analog-receiver.txt)
the ADC reads a framed block in 24.27 ms. Unpacking and checking on П7
bring the total to 7.13 s (17.4 payload B/s) versus 8.60 s for the
same framed data and processing from cassette. Contiguous unchecked
cassette data takes 1.59 s. Neither nominal 200 B/s nor instantaneous
logical media are end-to-end throughput.

At 48 kHz, the deterministic PCM trial survives ±50 µs start offsets
and ±0.1% rate changes individually. A 100 µs late start, 1% faster
clock, 1% gain loss, seeded 4 mV RMS noise or a simulated 20 Hz high-pass
filter each corrupt the block. Binary, four-level and frequency modulation
are separate 32-symbol trials decoded **offline** from actual simulated
ADC replies. They do not establish guest demodulation, physical sound-card
compatibility or reliable continuous streaming.
