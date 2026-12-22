# Continuous ROM control

Without electrical assumptions, neither power nor Reset completes a
memory transaction in the circuit model. This page records where each
entry stops, what the control paths would do beyond that point, and
which wiring readings those projections depend on.

Offsets are hexadecimal indices in the logical reader image. The
[П7 jumper evidence](p6.md) leaves the installed X1:30 level open, so
both are candidates.

## Where strict execution stops

`make boot-diff` compares C and Verilog for both entries at both levels.
`make boot-summary` runs power, then presses and releases Reset on the
same machine. Ticks count from the start of each stage. The capture
identifies the instruction, since the address counter can advance
before the stop. These values were recorded with C core `71ddf2db`,
schematics `2793e322` and hardware `52d078d`.

| X1:30 | Stage | Capture | Ticks | First unresolved dependency |
|---|---|---|---:|---|
| High | Power | `0000 F0` | 10 | Short address, direction and width |
| High | Reset | `0102 25 45` | 46 | Released AMP8/13/14 bias and width |
| Low | Power | `4000 C0` | 1 | Bus controls |
| Low | Reset | `4100 30` | 5 | M2 source for the П4 D27 load |

In the high Reset run the machine samples 40 at edge 14, writes the
result at 15, captures 25 at 25 and loads the low memory address
counter at 38. At edge 46 the source field is 2 (РгСМ), РгИО has
no known bits and no RAM call is authorized. See [datapath and local
memory](datapath.md) for the assumptions.

## How to read the trace

Each row describes the settled state after one half cycle, starting with
edge zero. The events mask is defined in
[machine.h](../third_party/dac-emulation/machines/iskra1256/machine.h). W
columns encode unknown, low and high as 0, 1 and 2 in CSV. The listing
renders those values as ?, 0 and 1. A sample uses the previous row's bus.
The map compares each capture with the successor of the last sampled byte,
wrapping only the low counter. It excludes intermediate mux addresses. A
stop describes the first uncommitted transition or a user limit. AP may have
advanced past РгМ.

The projections below follow address changes past unresolved data effects.
With X1:30 high the Reset model captures 23, 25, 23, 25, 6C, 25, 02
at 0100, 0102, 0104, 0106, 0108, 0109 and 010B. The following events
explain the candidate transfer.

| Edge | Observation in the models |
|---|---|
| 136 | D17 advances the relative stack pointer |
| 139, 143 | D18–D21 store 010C |
| 146 | Select 2 samples C7 at 010C, leaving 01C7 on the bus |
| 151 | Select 7 loads page 02 |
| 157 | РгМ captures 24 at 02C7 |
| 181 | РгМ captures 21 at 02C9 |
| 194 | The candidate ROM path samples 01 at 02CA |
| 205 | РгМ captures 2C at 02CB |

At edge 216 the next decision needs W1. On power with X1:30 high,
the projected control path captures F0, 58, 3F, F8, B0, 58 and 2E.
It needs W2 at edge 96. With X1:30 low, power and Reset reach 30 at
4003 and 4100 respectively. Both require a known M2 source for the
I.t2 address load. These are control projections. No physical trace
verifies the mux enables, arithmetic or memory effects.

## Short address experiment

For F0–F7 the candidate П5 D2 output 14 term reaches group A.
The active-high line runs from X9:40 to X11:44 on 5.282.351, distinct
from the active-low group output on X9:26. On П6 3.055.150 (1), net
23 and phase bit 41 drive D30 at I.t2. With the other requests idle
D33 and D32 give mux select 5. D1–D3 pin 14 take nets 111–113
(the raw РгМ levels). D4 pin 14 is drawn on the low enable rail.
D5–D8 lack drawn sources for this selection. The upper nibble stays
unknown. Check the physical board before assigning open TTL inputs.

In the modeled П5 3.093.358 (2) subset D9 and D14 qualify the AO
load with I.t2 f0. At edge 6 F0 therefore gives raw AO 07, mask 0F.
D7's I.t3 term through D23 and D24 yields the candidate access pulse
at edge 10. The access event denotes the asserted term, independent of
its electrical polarity. The mux code in the source column describes
only the modeled П3 commands. It cannot establish the transfer direction
for F0. Strict execution stops here even with the legacy fixture.
The projected run discards unresolved data effects before continuing.

The drive mask at F0 is 00FF. Its known mask is 000F including
the lane. The 16 completions of D5–D8 yield 16 distinct low word
addresses, 04 + 8k for k from 0 to 15, with the lower lane selected.
The RSO output is disabled. A pull-up assumption on the released high
lines alone cannot select among these addresses. Compare both drawing
variants against board continuity at pin 14 before enabling a call.

## Circuit interpretation

Use the [fetch drawings](fetch.md) and [connector routes](signals.csv).
The machine extends the free-running timing case with immediate ROM,
no external stack transfer, relative SP zero and cleared USP. A withheld
ready flag freezes a pending request. D15 delays remain unresolved.

`make p6-mux-diff` checks the shared D1–D8 physical levels. AP
inverts the selected pins. The page register samples the low six
pins directly. M3 uses the live selector while the sequencer holds
its selection through commit. The startup trial enables
select 6 for group B and supplies the upper levels through `PIN13`.
They default to unknown.

- П5 3.093.358 sheet 2 D30.2 combines active-low outputs 4 and 5.
  X10:11 reaches X8:12. Reading this as group Я at П4 D13.2 enables
  the extra count at II.t2 through D23.1, D22.3 and D23.2. This
  interpretation leaves the memory side effects open.
- П5 D5 pin 7 selects the ПВ path for 00–1F. П6 D16.2 renews the request
  at the end of t3. D29–D33 select the requested ROM byte at II.t1
  and РгМ/USP at II.t2. П4 D29.1 qualifies page loading with fC.
  Return uses stack select 1 in I.t2 and I.t3, then decrements SP.
  `make stack-diff` checks each written slot across both X1:30 settings.
  The seventeenth nested call overwrites the first saved operand
  address. Reset clears the simulated validity mask, so a return
  stops before reading an unwritten slot. This does not establish
  whether Reset erases the physical stack.
- П4 D3 pin 9 reaches П3 net 227. П5 D14.1 drives 231 from the
  arithmetic decodes. Net 234 stays unknown in strict mode.
  `make cycle-feedback-diff` enables the [feedback trial](undocumented.md#cycle-latch)
  in `machine_core` and supplies carry on 225. It checks the first return
  to I.t1 for 35, 36, 3D and 3E at each offset.

П5 D14.1 receives both active-low П4 D3 outputs through X7:23
to X9:24 and X7:30 to X9:29. These are physical pins 5 and 6.
П5 D1 output 1 instead runs to П3 D2 via X10:41 and X6:44.
Consequently 21 does not select period III. The F8 projection treats
П5 D2 outputs 7 and 15 as indirect accesses without a second AP
increment. With [startup writeback](startup.md#independent-verilog-checks)
enabled, the first answer waits in RIO until II.t1 loads AO. The
second exchange uses the RSO page at II.t3. Only a final read can
reach the accumulator. Unknown pointer bits block the exchange.
Strict mode still stops before relying on these effects.

## Diagnostic boundaries

The HDL predicts the next unsupported transition from its settled
signals. The comparison rejects an early or late stop and a wrong
reason, except for explicit user budgets and breakpoints. The two
models share the same drawing assumptions. Agreement does not
verify the physical machine.

`make branch-report` runs only the address projection and forks a copy
of the machine at the first unknown conditional. Each trial sets one
flag in that copy, runs for up to 4096 more edges and records the
captures and next stop in branch-report.csv. On the candidate ROM,
W2 high at 0006 returns to 0003 and W2 low continues at 0008.
W1 low at 02CB transfers to 02FD and W1 high continues at 02CD.
Neither experiment resolves the missing flag or selects a ROM bank.

## Power followed by Reset

In the [power then Reset runs](#where-strict-execution-stops) the first
power instruction remains incomplete.
The Reset model clears CPU knowledge and cancels requests. It retains
RAM and the П2 data cells when there are no port writes during Reset.
The К155ХЛ1 cell diagram has no separate asynchronous clear. This
does not establish which writes may occur on a physical Reset edge.
Power starts with unknown contents. This experiment cannot establish the one-minute boot test.

The legacy fixture supplies a complemented high word byte of FF and
selects the lower byte. The AO/RSO experiment supplies raw RSO=FF
after Reset and requests byte mode. The former issues W045L and W07FL
and reaches 0108 after 105 ticks. The latter stops at 0102 with the
high address pins released. The D15.2 input is positive group A.
Loading RSO alone cannot resolve the disabled pins. W denotes a write,
followed by the word address and H or L for the lane.

In boot-dependencies.json the projected 02CB branch needs W1. The
preceding OR has raw M2=FE, leaving only accumulator bit 0 unresolved.
The 24 8A access is a candidate producer. The captured Reset path stores
through 25 45, 25 7F and 25 7E before this read. None of those operands
is 8A. Interpretation: if 24 8A reads a cell written only on another
path, bit 0 may distinguish a first Reset from a later one. Both 02CD and
02FD would then be valid continuations, and the power path would decide
the first. The [writeback trial](startup.md) clears 8A at 0003. Verify that path before
attributing that bit to RAM. For 0006 the preceding captures only bound
the search for W2 because their full write controls remain unresolved.

### First transaction experiments

`make boot-smoke` starts every trial from a new machine with X1:30 high.
The original_power and original_reset rows leave the ROM intact, and the
first two rows use no experiments. Other rows select the local CPU byte
hypothesis. The pin14 columns contain the raw value and known mask for
П6 D5–D8, full_pulls extends the П2 bias, and consumer values 0, 1 and 2
mean stop, idle ALU and plus respectively. The [memory notes](datapath.md)
explain the sources.

- Without the extra pulls the address stays incomplete even with
  all four mux levels specified. With the extra pulls the 16 completions
  give 16 different lower-byte reads. All high gives R004L. Both
  candidate consumers advance to 0001 (58) for every completion.
  This cannot distinguish the physical wiring.
- synthetic_power_original_reset runs 21 00, 23 xx, 3F in a disposable
  image before pressing Reset. The original Reset page then issues two
  writes for each of the 16 local page seeds with full pulls. Each gives W022H
  and W03FH. The data remains unknown because the Reset accumulator
  and arithmetic state have no established initial value. All 16
  trials stop at 0108 (6C).
- synthetic_entry_02c7 runs a synthetic store and ПВ transfer to the
  six original bytes at 02C7. This isolates 24 8A, 21 01, 2C FD from
  earlier initialization. Idle gives 0 transfers to 02FD in 256 trials.
  Plus gives 128, all for odd stored values. This result cannot predict
  the branch during a complete Reset.

### Common group K path

Both 58 and 6C select group K on П5 D3, outputs 6 and 11 respectively.
X9:5 reaches X11:6. On П6 3.055.150 (1), D22.4 inverts net 22.
D30.1 combines that level with net 41. Its output reaches D32.3
pin 12, giving mux select 4 during I.t2 with other terms idle.
D1–D2 pin 15 receive nets 111 and 112. D3–D8 pin 15 lack a traced
input. The projections at 0001, 0005 and 0108 therefore produce
raw M4 03 with mask 03. The projection samples this bus at f0.
Strict execution still stops before an unverified write can occur.

On both П5 drawings D20.2 combines D3 outputs 6 and 7. D27.2
combines that pair with outputs 10 and 11. D29.4 drives X9:5.
Outputs 4 and 5 instead enter D25.3. Group K is therefore 58–5F and
68–6F, without 50–57.

D18 combines outputs 6 and 10 for the negative term (pins 10,9 to 8
in drawing 1 and 4,5 to 6 in drawing 2). D9.2 drives the complement.
`make k-diff` checks the RTL sign against both variants and uses it
in the ALU trial. Trace the sign through X10:30 to П4 X8:29 and transfer through
X10:20 to X8:19. The [trial](boot-trials.md) assumes D8.4 drives
minus for the negative term, D28.3 drives plus otherwise and AVDC
is inactive. The D20 product on pins 13 and 10 through D6.4 and
D24 suggests preset on plus. Inverting that choice tests sensitivity.

In `machine_core`, `GROUP_K=0` keeps the strict stop. Modes 1 and 2
clear W0 on exit from I.t1 and preset it on plus or minus respectively
during I.t2. `PIN15` supplies the six upper mux inputs, unknown by
default. The trial samples the ALU at f0 and clocks the accumulator
and flags at the following fC. With AVDC inactive W1 defaults low.
`ARITHMETIC_C4=1` instead samples the low carry pin for non-AVDC
writes, including opcode 23. W2 uses the upper carry pin.

In the separate startup trial, K1 (58–5F) retains AO, selects the
updated accumulator before I.t3 and writes through П2. The idle
accumulator load after the store preserves the arithmetic flags
used by 2E. The 68–6F group leaves memory alone.

The [integrated replays](boot-trials.md#integrated-group-k) give
different observable results for the two presets. Measure D33.2,
D26/D29 and D18.3 relative to f0 before enabling strict writes.
