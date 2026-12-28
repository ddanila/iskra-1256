# Sampling a changing voltage on 015-11

Use `make analog-sar-test` for the [phase comparison](../cosim/analog_sar_check.c)
and [numerical checks](../tools/sar.py). Use `make analog-fidelity-report`
for the longer [П7 experiment](../tools/fidelity.py). Generated traces and
results are in build/fidelity/. Scan references are to
[record 531](supplement.md), 3.048.115 ТО.

The [Crimean observatory scanner](literature.md#a-64-kb-machine-at-the-crimean-astrophysical-observatory)
used both ranges and a spare channel to correct drift.

The [scanner replay](laboratory.md#simulated-instruments) uses synthetic codes
to test the correction and averaging separately from device timing.

## One conversion

The default `ISKRA_ANALOG_MODEL=ideal` rounds the voltage at completion.
Set it to `sar` to try successive approximation. At nominal clock speed
each of 16 phases takes 3 µs. The following interpretation of §§7.2.3–7
on scan 12 and figure 7 on scan 26 uses phase ends.

| Phase | Action |
|---|---|
| 0 | Latch the requested input and range. Clear the working register. |
| 2 | Save the sign and try magnitude 256. |
| 5–13 | Compare the current absolute voltage with the trial voltage. Retain or discard one bit, then try the next lower one. |
| 14 | Leave the final code stable. |
| 15 | Publish unless the first byte is held. Start the next conversion regardless. |

The manual describes completion in phase 14. Treating that as a stable
result after nine decisions, retaining exact ties and ordering simultaneous
I/O after the phase event are modeling choices. Commands are atomic.
Command 12 holds the published register until 14, including across
repeated reads. Reset cancels the partial result. From idle the first
publication uses the table 1 upper bound. During free running, selection
waits for phase 0. The latency of a mid-cycle channel change, especially
on the wide range, still needs a physical measurement.

For example, start at −3000 mV on the ±5 V range. At phase 5 the
converter retains 256. Switch to +150 mV immediately afterward. Later
comparisons cannot undo that bit or change the sign. The result is −256
steps, while the completion-only model gives +15. The source clock
runs independently from the guest. The C model looks up the voltage
at each decision even when a CPU instruction spans several phases.
The independent [RTL model](../rtl/analog_sar.sv) starts after acquisition.
It checks the digital decisions and buffer, with the bus tested separately.

## Error experiments

`sar-tolerance` lowers every magnitude threshold by half a step. At
integer millivolt resolution this changes the wide range by 5 mV and
leaves the narrow range unchanged. This is one deterministic sensitivity
test. The ±0.5 step figures in §3.5 describe random variation and do
not prescribe an offset. The model has no measured gain, hysteresis,
thermal drift or DAC settling curve.

In converter.json the table 5 check (scan 19) sweeps integer millivolts
in both directions, using the first and last occurrence of each signed
calibration code. The endpoints must lie within the printed limits.
For table 4 (scan 13) compare the printed percentage with equation 8,
100 × 2πft, using the printed interval. The sine experiment separately
reports the peak deviation from a completion-time reading over 128
starting phases. That deviation includes quantization. It is not the
manual's derivative bound for a partial code.

## П7 consequences

The [original receiver and cassette benchmark](analog-loader.md) supplies
the same input files and clock origin to each profile. In loader.json
compare the returned bytes, checksum decision and RAM separately.
The phase grid varies start time and sample clock. A positive offset
starts the source later. Offline symbol recovery does not install code.

At nominal alignment the programs give the same result and timings in
all profiles. The sensitivity is different. Starting the 124-byte source
50 µs late still works with completion sampling. Both successive
approximation profiles reject the block with 35 wrong bytes among the
127 checked. The gain and noise trials distinguish the two comparator
rules. These deterministic cases give no physical error rate.

The full run compares the processor traces for the projected direct
input, clean block, two-line continuous cassette program and reconstructed
АНАЛОГ loop. Both processors share the same C converter. The larger
programs use the functional processor. The first-byte restriction still
prevents an exact direct replay of the tested cassette images.

For DAC, run `make fidelity-export` on a committed revision and copy
build/fidelity/example.json to DAC's src/iskra-fidelity.json. The lab
shows recorded phase and startup comparisons. It leaves the live guest
and the separate ideal-voltage bench unchanged.
