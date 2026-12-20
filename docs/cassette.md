# Искра 005-33 — reconstructing two-track playback

Use [П12 and the 005-33 connector](p12.md) for the timed controller,
native recording tests and playback from conditioned capture peaks.
For the original WAVs, see the [physical tape recovery](../captures/cassettes/recovered/).
The waveform generator below is **synthetic**. It models pulses at the
drive connector. The WAV samples represent two digital playback lines.
A sound-card capture of a magnetic head may require different equalization,
filtering, speed correction and transition detection. The recovered
tape uses a fixed zero in the ninth position.
The synthetic round trip retains its original parity experiment.

For the trainer’s TAPE and RECORD keys, use the [П12 block
experiment](../firmware/trainer-block.md). It exercises the command
and reply lines in [3.030.002 ТО](logic-unit.md#cassette-interface).
Its `.block` files hold one forward payload and checksum.
The audio tools below expect П7 zones and cannot infer physical
framing from that block.

## Try a round trip

Use Python 3, NumPy, a C11 compiler and Make. The tests also need Icarus
Verilog. The CLI uses the repository virtual environment when present.
All output paths must be new. From the project root run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy
make cassette-test
(sed '/^СЧЕТ$/,$d' software/treasure-island.txt; echo 'ВЫВОДП(,)') |
  ISKRA_TAPE_OUT=build/demo.tap python3 tools/console.py
python3 tools/cassette.py encode build/demo.tap -o build/demo.wav --analog --report build/record.json
python3 tools/cassette.py inspect build/demo.wav --plot build/first.svg --transitions build/cells.csv
python3 tools/cassette.py decode build/demo.wav -o build/recovered.tap --report build/decoded.json
cmp build/demo.tap build/recovered.tap
python3 tools/cassette.py verify build/recovered.tap --run --key 123 --key '@06060202'
```

The ROM handles ВЫВОДП, ВВОДП, compilation and execution. Verify loads one
program by default. Use --run only on reviewed software. For «Питон» use
--kib 8. String variables require ВВОДА and the corresponding ROM commands.
The [media guide](media.md) covers the standard .tap interface.

The encoder emits 48 kHz stereo 16-bit PCM by default. A rectangular
active-low pulse is the ideal case. --analog rounds the pulse to a
half sine. --drift 0.04 varies the interval sinusoidally by ±4%,
--noise 0.015 adds Gaussian noise relative to pulse amplitude,
--skew 65 delays channel two by 65 µs, --seed sets the generator and
--swap and --reverse change playback orientation. The drive's speed
tolerance of ±0.002 m/s and dynamic variation of ±0.008 m/s relative
to 0.2 m/s motivate the 5% stress range. The perturbation is a test
stimulus. It does not characterize an actual motor.

Inspect accepts mono and stereo integer PCM at 16–192 kHz and 8, 16,
24 or 32 bits. It estimates bias, polarity and gain separately, then
pairs coincident pulses, estimates static skew at separators, and reports
cell timing, candidate orientations, parity faults and per-zone digests.
The CSV uses microseconds and asserted-track masks. The SVG shows the
first 9 ms around activity. The original waveform stays untouched.

A mono signal, missing cells, a bad separator, incompatible timing or
parity failure blocks TAP creation. Use --report to retain the observed
cell masks and fault locations. Inspect clipping before explicitly using
--allow-clipped. Full reversal preserves parity. Auto mode prefers a
unique candidate with the ROM's 01 1F header and final 1C zone. Inspect
all candidates and use --direction forward or reverse, --channels normal
or swap, --order msb or lsb and --parity even or odd to test alternatives.
A known TAP SHA-256 supplied with --expected can disambiguate direction,
detect missing whole zones and identify a deliberately empty recording.
Silence alone establishes nothing. Parity cannot catch every multi-bit error.
Preserve partial observations separately until a real ROM load and an
independent reference corroborate the bytes.

## Evidence

[Original 41 scans, Russian OCR and searchable builder](https://github.com/ddanila/iskra-1256-schematics/tree/8250795/Документация/3.060.048%20ТО)
are pinned in the schematics submodule. The 1984 technical description
3.060.048 ТО complements the seven-scan operating instructions 3.060.048 ИЭ.
The [processor manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=3)
p. 6 table 2 specifies 3.060.048 for both processor configurations.
§8.6 and the [programming manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
§2.4.3 describe simultaneous two-track use.

| Drive suffix | Method | Read pulse, µs | Separator skew limit, µs |
|---|---|---:|---:|
| Base | CRB | 210 ± 30 | 120 |
| -01 | CRB | 105 ± 15 | 55 |
| -02 | CRB | 105 ± 15 | 120 |
| -03 | PhE | — | — |

Table 1 and §§3.21.1–2 support the base profile. The 220 µs interval
for 23 pulses/mm and single-track PhE remain outside the codec. §3.13
mentions ISO/DIS 4339 for CRB and ISO/DIS 3407 for PhE. We have no
verified copy of the cited CRB draft. [FIPS 91 in the NBS catalog](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nbsspecialpublication305supp14.pdf#page=80)
identifies a related dual-track standard, ANSI X3.59-1981. Neither that
catalog nor the [published ISO 3407 edition](https://cdn.standards.iteh.ai/samples/3440/af5904f0f58545c6995a10dd579380f7/ISO-3407-1983.pdf#page=9)
settles the Iskra controller's record layout.

| Layer | Direct evidence | Model choice or remaining uncertainty |
|---|---|---|
| Tracks | Table 3. Low on X1:11 means 1, X1:12 means 0, both mean Р, neither means idle | WAV left and right correspond to tracks 1 and 2, reversible |
| Clock | §3.21.1 and П12 net 26. 2 kHz at 10 pulses/mm | 500 µs nominal, ±120 µs interval tolerance after alignment is a decoder heuristic |
| Word | §3.21.1 shows Р 1 0 0 1 1 1 0 1 1 … Р | Default 9D, MSB first, trailing even parity. Nine bits alone cannot prove these choices |
| Boundary | §3.20.8 requires at least 33 mm after the marker. §3.21 shows a final separator | 165 ms leader, 256 words plus Р per zone, 60 ms gap. Physical trailers and block checks unresolved |
| Program | ROM-generated files and programming manual | Preserve bytes including 01, 1F, 17, 1C. No extra checksum invented |
| Device | П7 routines around 320C, 3285, 3300 | Command status and virtual delays remain hypotheses |

### Path through the hardware

Use the [drive drawings](https://github.com/ddanila/iskra-1256-schematics/tree/8250795/Мафон%20(005-33))
and the [second П12 scan](https://github.com/ddanila/iskra-1256-schematics/tree/8250795/П12%20(БИ%20КНМЛ)).
Both 3.055.146 Э3 scans show РГ1/РГ2, СЧ БИТ (+31, СТ-10),
the 2 kHz write clock and the two ШИНА ЗАП outputs. The two ШИНА ВОСПР
returns feed separator logic (+8 and +21) and the input path. Trace
РГ2 net 31 and the terminal counter decode through +20 and +42 to
write nets 115/117. The controller and drive connector numbers differ.
The port model checks the line functions and serial counter. Register
bit order, reset sequence and the exact gates for the ninth slot still
need independent confirmation.

1. Table 3 assigns drive X1:6/8 to the write pair. X1:3 selects the
   drive, X1:5 reports readiness, X1:4 low protects the tape and X1:7
   low permits erase/write. Board 5.139.092 supplies write and erase
   amplifiers and detects reel faults. §4.4 warns of a false playback
   pulse when erase is switched off.
2. X1:1/2 request forward/reverse motion. X3:4/5 request winding.
   Board 5.139.091 controls timing, 5.032.022 drives the motors and
   solenoid, and 6.066.029 includes the door/cassette interlock.
   X1:15/16 indicate physical tape limits. X1:10 delivers length marks
   every 1/16 mm during normal travel. X3:9/10 report reel rotation.
3. With X1:9 asserted, playback uses the two amplifiers of 5.032.021
   and returns on X1:11/12. §4.2.5 assigns 5.032.027 to PhE.
   The 5.282.310 board and 3.060.048 Э6 cover interconnection.
4. The independent HDL projection samples active-low pulses at a trial
   aperture of 165 µs after the first edge, between the maximum skew
   and the minimum pulse length. The software decoder instead estimates
   skew from centers of paired pulses. The HDL checks both skew signs,
   limiting widths, synchronization, protection and parity. It does
   not simulate the analogue head or the entire П12 netlist.

### Transport and verification

Set ISKRA_TAPE_MODEL=transport with ISKRA_TAPE_IN or ISKRA_TAPE_OUT.
The native runner reports elapsed virtual microseconds and motor counts
on stderr. ISKRA_TAPE_PROTECT=1 protects an attached timed medium.
The default and browser keep immediate replies. The low-level transport
supports insertion, readiness, forward/reverse and winding. The command
adapter advances the virtual clock synchronously. CPU timing, optical
markers and reel geometry remain independent of it. BOT/EOT represent
the logical image boundaries. A full zone takes 40 ms start, 1,280.5 ms
transfer and 20 ms stop. Wind speed is assumed 10×, capped at 60 s,
with a 200 ms recovery chosen from the 100–300 ms range in §3.21.5.

Run make cassette-hdl for 1,024 serial words across four conventions.
The full cassette-test adds waveform checks and seven ROM replays
(61 zones) including the four photographed games. Each compares the
restored bytes and CRT stream with a direct ROM load. The arithmetic
case produces 45756.000. The separate string case reads TEST.
Numeric array export still encounters the existing П7 guard.

Both CPU runners now share the logical drive service. The [П7 audit](p7-audit.md)
compares tape state and contents alongside the usual architectural
digests. Agreement tests the CPU interactions. It cannot independently
establish the drive protocol. The
[archived recordings](../captures/cassettes/recovered/) test logical
interchange and byte order. The absolute transport speed remains unknown.
