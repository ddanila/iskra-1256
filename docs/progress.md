# Iskra-1256 boot progress

This snapshot covers research commit `638d496`, C core `61715e7a`,
schematics `2793e322` and hardware reconstruction `52d078d`.

**Strict execution has yet to complete the first memory transaction.**
The C core and independent HDL agree on the modeled fetch, control and
memory behavior tested so far. Physical wiring and timing still need
confirmation. The [museum boot criterion](../PLAN.md) is the original
firmware displaying the upper-left colon and cursor after power and Reset.

## Original ROM without overrides

Each run powers on, stops at the first unresolved control, then presses
and releases Reset on the same machine. Counts start at each stage.
Addresses identify the captured instruction, since the address counter
can advance before the stop. Both [ROM selector settings](p6.md) remain
candidates.

| X1:30 | Stage | Capture | Ticks | First unresolved dependency |
|---|---|---|---:|---|
| High | Power | `0000 F0` | 10 | Short address, direction and width |
| High | Reset | `0102 25 45` | 46 | High address register (RSO) contents and width |
| Low | Power | `4000 C0` | 1 | Bus controls |
| Low | Reset | `4100 30` | 5 | M2 source for the П4 D27 load |

## What the experiments establish

- **First read.** At `F0` the RSO outputs are disabled. The modeled П2
  resistor bank resolves five released address lines. Assuming pull-ups on
  the remaining three and a local byte read gives 16 possible word addresses
  as the four open П6 inputs vary. All high reads the lower byte of word
  `004`. Both candidate read consumers reach `0001 58` for every address.
  Reaching the same instruction cannot select the physical address.
- **Reset stores.** A synthetic power prefix loads RSO through `3F`.
  Assuming the П2 cells retain their contents across Reset, the original
  Reset page performs two writes and reaches `0108 6C` for all 16 local
  page values. Page zero selects the upper bytes of words `022` and `03F`.
  The values written remain unknown.
- **Branch sensitivity.** A synthetic entry stores a known byte and calls
  the original six bytes at `02C7`. The idle ALU trial transfers to `02FD`
  in 0 of 256 cases. The plus trial transfers for all 128 odd values.
  The actual read strobe and the value present during boot remain open.

The [control projection](control.md) can follow address changes past
unresolved data effects. Its stops at `0006` (W2) and `02CB` (W1) describe
later dependencies. Neither conditional has been reached by strict boot.

## Next circuit checks

1. Verify П6 D5–D8 pin 14 and П2 AMP8, AMP13 and AMP14 bias. Trace the
   П3 D5 write trigger, transfer width and П5 D34 read strobe. The
   [electrical notes](datapath.md#electrical-resolution-and-local-byte-experiment)
   identify the connector pins and resistor candidates.
2. Establish what writes RSO before the first Reset store and whether
   Reset itself produces write pulses. Check the initial accumulator and
   carry state before treating either store's data as known.
3. Trace the [shared group K path](control.md#common-group-k-path) for
   `58` and `6C`. Both project to П6 select 4 with only M4 bits 0–1
   known. Check D3–D8 pin 15 and the destination and flag strobes.

The next milestone is a strict memory exchange followed by an original
ROM branch driven by computed flags. Keep the experimental settings off
when reporting this milestone.

## Reproduce the snapshot

After [source setup](../README.md#reproduce), run `make boot-progress`.
Inspect `build/candidate/boot-summary.txt` for the stops, `sequence.csv`
for transaction counts and `experiments.csv` for each trial's inputs and
outcome. Run `make test boot-long board-check` for the full research checks
with KiCad installed. Generated evidence stays under `build/`.
