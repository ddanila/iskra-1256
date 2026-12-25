# What reaches the tape and the screen?

[Inspect the traces in DAC](https://ddanila.github.io/dac/iskra-1256.html#device-lab).
The internal 005-33 recordings support a zero ninth bit. The photographs
favor more space between text rows than the live renderer uses. Neither
experiment changes the stock machine's timing.

## One word on two tracks

[Album 932](supplement.md#album-932), scan 14, gives a second printing
of 3.055.146 Э3. Follow the [П12 pin table](p12-pins.csv) from net 28
through D40 and D41 via 59. D42 at +17 has parallel lines 33, 62, 61
and 60. Its serial A input at pin 1 has no visible driver. Pin 10
feeds D43 at +28, whose pin 10 drives net 31. After eight shifts,
the first serial fill reaches this output. A high electrical input would
give logical zero after inversion. No parity generator is apparent here.
D31 pin 13 at +31 sends borrow on 47 to D9.3 and D9.4 at +20.
That enables both final gates at +42 for slot ten, independently of fill.

Record 933 scan 3 routes motion to X1 pins 1 and 2, erase and playback enables
to 7 and 9 and winding to X3 pins 4 and 5. The transport does not explain
the serial input. The markers in record 1010 §3.11 concern tape position.
On read, D6.1 and D6.2 extend the shift path. D3.4 detects overlap.
Sampling on final release remains an assumption in the [drive model](p12.md).

For $85, the asserted tracks are **1 2 1 2 2 2 2 1 · 2 · both**.
The [comparison](../tools/scanout.py) accepts a region only if it has an
opening pair, ten empty slots and 256 groups of nine single pulses and
one pair. It admits either ninth value before comparing the two models.
The WAV passes are retimed to 500 µs per slot for connector replay.
Data bits identify the byte, so this test distinguishes fill but cannot
independently establish bit order.

| Transfer of the same medium | Odd data weight | Even | Logical zero matches | Logical one matches | Excluded regions |
|---|---:|---:|---:|---:|---|
| Stereo | 22,744 | 32,296 | 55,040 | 0 | 16, 70 |
| Alternate | 22,744 | 32,296 | 55,040 | 0 | 16, 70 |
| Left only | 22,387 | 31,885 | 54,272 | 0 | 2, 16, 70, 93, 95 |

Keep these transfers separate. The [archive](../captures/cassettes/recovered/)
includes a slip in region 16. The repaired checklist matches the catalog
only after a splice, which contributes no evidence to the table.
A constant bit across both weights excludes ordinary even and odd parity
on this recording. The input voltage and other recording modes remain open.

## Two sweep candidates

| Terminal | Sweep and synchronization | Oscillator marking | Modeled lines/s | Lines per sweep from reset |
|---|---|---|---:|---|
| [БОСГИ 5.104.144](bosgi.md#circuit-and-evidence) | 2.051.000 and 2.050.007 | 9000 кГц | 14,062.5 | 282, 281, 281, 281 |
| БОСИ 5.104.068 | 2.051.002 and 2.051.003 | 10000К | 15,625 | 313, 312 |

Album 932 scans 4–6 and the parts list on scan 15 give Z1, D1,
D4.1, the D8 selector, D11 ИР1 feedback, D14 ИЕ5 and D15 ИЕ2,
then D17–19. D2 serializes four parallel dots and a fifth through A.
D5 and D7.1 gate video. The pinned board instead uses D2, D3.2,
D4, D9 and the D12/D14 through D17 counters. Keep the two chains
distinct. The [RTL](../rtl/scanout.sv) tests a common divider hypothesis,
without simulating each gate.

Assume eight clocks per group, sixteen groups per block and five blocks
per line. Put visible video first, occupying 512 of 640 clocks and 256
lines. Latch mode at the sweep boundary. Double both axes for 32 × 8
and retain RAM stride 64. Sample a hypothetical 50 Hz reference on ИП
(contact 20) at the next line end, carrying fractional phase forward.
This choice explains the alternating lengths in the table. The oscillator
markings alone cannot determine sync widths, porch positions, interlace,
mode latch phase or whether every mains cycle starts a sweep.

The [two working screens](bosgi.md#working-screens) give fitted dot pitches
of 0.135 × 0.060 and 0.135 × 0.063 of a cell. Vertically these are closer
to 1/16 than 1/12. Horizontally 1/7 and 1/8 bracket the estimate.
Bloom, perspective and uncertain board identity limit this comparison.
A photograph cannot select a clock. The five Д15 test 6 screens retain
all original dot rows and cursor marks with four extra blank lines per cell.
The live renderer still uses twelve lines.

## Writes during a sweep

Scans 8–11 show address selection, D5–8 data gates, answer on 31,
МС on 30/65 and shared RAM with ТИ3 timing. A fetch and a write on
the same dot could contend. The circuit has yet to establish a wait
penalty. The experiment applies writes first on a tie and leaves the
processor trace unchanged.

Replay the [Night crossing](bosgi.md#a-moving-silhouette-in-4-kib)
40 views from the first home command through the final strip, starting
from a blank screen. The 39 home intervals span 7.9242086 nominal seconds
(4.92 updates/s). Across 404 complete sweeps with an aligned start,
163 at 9 MHz and 170 at 10 MHz sampled a mixture of views on the first
ink line of each row. Separately, 59 and 61 sweeps saw a character code
change within its seven ink lines. These counts can overlap. They measure
code changes, including changes between visually identical glyphs.

Across six start offsets, 2,574–2,644 and 2,216–2,464 of 28,800 writes
coincided with a visible fetch clock, respectively. Charging one clock per
coincidence would add under 0.30 ms to either trace before feedback.
The host handshake, actual beam phase and visible tearing need hardware
measurements.

## Reproduce

After [fetching the media](p12.md#reproduce-the-checks), run
`make peripheral-fidelity-export` with NumPy and SciPy available to
`CASSETTE_PYTHON`. The two independent halves are `p12-fidelity-report`
and `bosgi-timing-report`. Inspect `build/physical/report.md` for cold
reloads and damaged transfers. Under `build/scanout`, compare `word.svg`,
the five PBM screens, `tape.json` and `display.json`. Copy `lab.json`
from a committed run to DAC as `src/iskra-scanout.json`. For optional
photo fits use `make bosgi-photo-check NZEEMIN=first.jpg FROLOV=second.jpg`
with the linked originals and Pillow.

The offline tests compare both fills over every byte and both widths
dot by dot. The [SAT checks](../formal/rtl/peripheral.sv) cover counter
transitions, address bounds and the actual steering gates with an
unrolled shift/count model. Reversing shift, flipping fill or advancing
the separator must each yield a counterexample. These checks cover
digital behavior under the stated assumptions.
