# Isolated power and Reset experiments

How far does each entry run under one read-consumer or group K
hypothesis at a time? Power stops at F8. Reset reaches 1E90 with idle
reads and stops on W1 at 02CB with plus reads. Neither test covers
memory writeback. See [autonomous startup](startup.md) for that model.
`make boot-progress` generates both under `build/candidate/`.

## What moved the stop

The limited read-consumer experiment captures `F0 58 3F F8`. At edge
35, `3F` writes raw RSO from the accumulator. At edge 42 it stops at
`F8`. With idle reads the plus/minus K presets produce raw 00/FF,
respectively. Plus reads leave the accumulator and RSO unknown.

With full pulls and the [net 137
reading](startup.md#circuit-interpretation), every X1:30 high trial in this
matrix writes unknown bytes at 022H, 03FH and 03FL regardless of RSO. Idle
reads reach 1E90 after 460 edges. Plus reads stop on W1 at 02CB. Immediate
Reset shows the same dependency. X1:30 low stops at 4000 C0 or 4100 30.

## Integrated group K

`make k-integrated-diff` initializes the accumulator through 21 and 23,
then compares the Verilog machine with the C circuit model on every
K edge. The sweep covers both W0 presets and W1 sources.

`make k-boot-diff` replays the X1:30 high candidate ROM with local
byte transfers, released lines high and high mux inputs on pins 14
and 15. The traces reproduce the power-on RSO results above and stop
at F8. On immediate Reset,
6C at 0108 and the following store leave byte 7E unknown.

A separate fixture prefixes the Reset sequence with `21 00` to
establish raw FF. It then reads back byte 7E after the store.
Preset on plus gives 46 and preset on minus gives 45. This test
distinguishes the hypotheses without changing the candidate ROM.
Neither replay enables K1 memory writeback.

## Reproduction and limits

- `make variant-diff k-diff` checks the [pin slice](pins.csv). The variant
  column refers to the two drawings of each board. A row marked both is
  shared. Gate inputs follow the listed physical pin order. Names such as
  q6 are raw active-low П5 D3 outputs. The generator rejects missing
  sources, duplicate pins and incomplete mux rows. `absent` means no
  source drawn in the inspected slice, `untraced` means awaiting review,
  and `open` requires independent confirmation. The ten absent mux
  inputs remain unknown in strict and ttl-open-high runs. The latter
  biases only confirmed open inputs shared by both variants.
- The generated HDL checks the sign, group and mux logic with the existing
  П3 ALU and registers. It assumes transfer asserted for K and other
  products idle. The test supplies the commit edge. It cannot verify
  physical preset or write timing.
- `make boot-trials` emits `trials.csv` with captures, transactions,
  writes and stops. Events are hexadecimal machine.h bits. W012 uses
  0 for unknown, 1 for low and 2 for high. Edge counts restart per stage.
  Each experiment has a 4096-edge budget and checks the last 128 capture
  states including RAM, excluding elapsed edges. Stop reasons and
  projection traces remain separate.
- `trial` assumes local CPU byte cycles, all released high address pins
  pulled high, and high levels on the six unresolved select-4 inputs.
  `pin14` sweeps the raw upper nibble. Read modes 1/2 mean idle/plus.
  K modes 1/2 preset W0 on plus/minus. `short.csv` checks all eight
  short opcodes separately for each completion. They access consecutive
  byte pairs in words `004–007` for raw F0 through `07C–07F` for raw 00.
- `make hypothesis-report` checks 6,656 trial stages. It groups by stop
  and sorts by unique captures and completed transfers. The seed column
  selects unknown, four repeated bytes, or xorshift32 seeds 1–8.
  The first difference from unknown RAM is the power answer at edge 12
  or the first Reset read at edge 192 when those reads occur. No capture
  path changed. This does not cover the machine's RAM test.
- `make firmware-map` labels all 32,768 offsets in `firmware.csv`.
  `arcs.csv` records projected edges with return context tracked during
  traversal. The walk assumes initial USP zero, wraps AP within the page,
  explores both conditional exits and stops at unresolved M2 transfers,
  empty returns, depth 16 or 50,000 states per entry. Question marks
  indicate inferred lengths. Possible text runs use the populated ranges
  of the hardware encoding table. It supplies no established colon code.
  Starting at 0100 gives 553 candidate starts with overlaps at 112A,
  112B and 178C and 254 depth-limit hits. No projected call target hits
  an operand in that walk. These conflicts and the missing M2 targets
  prevent ranking the two banks on control flow alone.

## What reads 8A

The ten candidate `24 8A` pairs start at 02C7, 02CD, 02D5, 10DE,
1AD0, 1ADA, 2121, 2161, 2EFA and 3412. No direct `25 8A` pair was found.
Only the first three execute in this matrix. Logical address 8A maps
to word 045 lower lane under the local page-zero hypothesis. The
separate startup experiment writes it during the F8 clear loop.

The synthetic probe stores each possible byte through the CPU and calls
the copied ROM fragment 02C7–02DD. It checks every returned byte and
stops before the selected call, return or exit. The idle consumer reaches
02DD for all 256 inputs. Plus exits at 02FD for 128 odd bytes, 02D3 for
64 with bit 1 first set, 02DB for 32 with bit 2 first set and 02DD for
the remaining 32. This makes the three tests a useful discriminator
once a known read is observed on hardware.

## Measurement request for a board owner

Please record the board revisions, X1:30 setting and installed memory.
Capture power through the first repeated instruction sequence and a
separate Reset press and release, preserving timing and raw polarity.
Prioritize clock, Reset, AP/page, RgM and capture strobe, memory access
X6:29, call X6:20, answer X6:12, write X6:38, width, address and lane.
If channels permit, add RSO write X7:41, RSO enable X8:40, returned
data, X9:37, W0 and accumulator clock. The key observations are the
first F0 address, the value written by 3F, activity during Reset and
the first three 8A reads. See [connector names](signals.csv).

Keep raw samples. For a prefix comparison normalize a separate CSV to
one row per capture or completed answer in order, starting at entry.
Use lowercase hex reader offsets and bytes. Leave unavailable fields
blank. For an answer include direction, logical word and lane. An
illustrative trial prefix is

```csv
capture,op,access
0000,f0,
,,R004L
0001,58,
```

Run `python3 tools/capture.py path/to/events.csv power` or select
`immediate_reset`, `reset_after_stop` or `reset_again`. Output gives
profile, X1:30, pin14, read, K, matched events and the first mismatch
or exhausted model. A matching prefix cannot validate timing.
