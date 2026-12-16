# Iskra-1256 boot progress

The [functional emulator](functional.md) at core `9bd8ab37` reaches
the prompt and runs the manual programs. It uses experimental П7 bytes.
The measurements below describe the separate circuit model.

This snapshot covers the autonomous startup experiments, C core `71ddf2db`,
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
| High | Reset | `0102 25 45` | 46 | Released AMP8/13/14 bias and width |
| Low | Power | `4000 C0` | 1 | Bus controls |
| Low | Reset | `4100 30` | 5 | M2 source for the П4 D27 load |

## Latest original-ROM trials

The [autonomous startup experiment](startup.md) runs from power without
a Reset or injected state. C and HDL agree on 1,186 captures and 1,106
memory transactions through the first PV. The power loop clears byte
008A at edge 10603 and detects 4 KiB of RAM. Both available П7 reads
mirror A6 across 2000–23FF. Fetches there begin at 216A on power and
23E3 after a diagnostic Reset. Later stops at 2A20 and 174C may depend
on the missing distinction between the two halves of each A6 pair.

## Earlier isolated experiments

- **First read.** At `F0` the RSO outputs are disabled. The modeled П2
  resistor bank resolves five released address lines. Assuming pull-ups on
  the remaining three and a local byte read gives 16 possible word addresses
  as the four unresolved П6 inputs vary. All high reads the lower byte of word
  `004`. Both candidate read consumers reach `0001 58` for every address.
  Reaching the same instruction cannot select the physical address.
- **Reset stores.** A synthetic power prefix loads RSO through `3F`.
  Assuming the П2 cells retain their contents across Reset, the original
  Reset page performs two writes and reaches `0108 6C` for all 16 local
  page values. Every seed selects the upper bytes of words `022` and `03F`.
  The values written remain unknown.
- **Branch sensitivity.** A synthetic entry stores a known byte and calls
  the original six bytes at `02C7`. The idle ALU trial transfers to `02FD`
  in 0 of 256 cases. The plus trial transfers for all 128 odd values.
  The actual read strobe and the value present during boot remain open.

The [control projection](control.md) can follow address changes past
unresolved data effects. Its stops at `0006` (W2) and `02CB` (W1) describe
later dependencies. Neither conditional has been reached by strict boot.

## Next checks

1. Obtain an independent П7 read, especially 2000–23FF. Check D6 pin 20
   on the v3 reconstruction and confirm the physical board revision.
2. Verify the F0 write, K1 writeback, indirect read/write order, D26 idle
   load and missing-board timeout against a hardware capture.
3. Re-evaluate the first unsupported operations on the verified ROM
   before extending the terminal path. Strict execution still needs
   independent evidence for width, direction, strobes and pin bias.

## Reproduce the snapshot

After [source setup](../README.md#reproduce), run `make boot-progress`.
Inspect `build/candidate/boot-summary.txt` for the stops, `sequence.csv`
for transaction counts and `experiments.csv` for each trial's inputs and
outcome. Run `make test boot-long board-check` for the full research checks
with KiCad installed. Generated evidence stays under `build/`.
