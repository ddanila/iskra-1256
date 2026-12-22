# Autonomous power-on experiment

What does the original П7 reader image do from cold power, with no help?
In the experimental circuit profile it clears RAM, detects 4 KiB, then
enters the damaged 2000–23FF region at 216A and stops at 2A20. It never
reaches the upper-left colon and cursor, so the [museum boot
criterion](../PLAN.md) remains open for the original bytes.

`make boot` reproduces the run. X1:30 is high. There is no prefix program,
injected register value, manual branch, Reset or ROM patch. The trace
goes to `build/power.csv`. The [functional model](functional.md) reaches
keyboard wait using reconstructed bytes instead.

## What runs independently

| Offset | Observed behavior in this profile |
|---|---|
| 0000 | F0 stores logical zero at byte 0008. 58 decrements and stores FF back there. 3F writes page zero to RSO. |
| 0003 | F8 reads a pointer from 0008 and stores zero through it. B0 reads 0008. 58 decrements and writes back. 2E branches on the computed carry. |
| 0008 | After 248 indirect stores, the last store hits the pointer itself. B0 reads zero and the branch falls through. The loop clears byte 008A at edge 10603. |
| 000C | F9 and B9 probe FF00, EF00, …, 0F00 in steps of 4096 bytes. The last location responds from local RAM. |
| 0018 | 25 stores 10 hex at byte 0050. The value represents sixteen 256-byte pages under this model. |
| 001A | First call, to 02E2, at capture 1186. C and HDL agree on every capture and on 1,106 memory transactions up to here. |
| 0795 | Call to 216A. The first suspect fetch is capture 1257 at edge 27544. |
| 2A20 | E4 needs unverified bus controls. This stop is downstream of the suspect fetch. |

## Independent Verilog checks

`make startup-integrated-diff` starts the clocked machine at 0000 with
unknown RAM. The RTL fetches its own ROM, clocks the accumulator and
flags, branches on W2 and issues its own memory calls. The C trace supplies
expected observations only. The comparison covers each settled half-cycle
and service step, including a full chip-by-chip RAM comparison on first
entry to 0008 and 02E2. At 02E2 stack slot 1 holds the operand address 001B.

The trial uses X1:30 high, `WRITEBACK`, `LOCAL_BYTE`, `RELEASED_HIGH`
and `EMPTY_EXPANSION`. It assumes high inputs on П6 pins 13–15,
preset on plus, a plus read consumer, and no W1 carry qualification
or flag writes on reads. These are the assumptions of `cosim/startup.c`.
The physical strobes, pin levels and reply delays still need measurement.

`make startup-integrated-matrix` repeats the run with immediate and
delayed RAM answers for each power seed. Extra wait pulses must
leave the CPU frozen. All seeds must give the same execution trace
even when untouched RAM differs.

`make raw-boot-diff` continues the same profile through the banked
calls. It treats every A6-high byte of 2000–23FF as missing and stops
before accepting the opcode at 216A. The mirrored byte never reaches
the instruction register. The [guarded keyboard run](circuit-boot.md#integrated-verilog)
starts again at power-on with different address biases and an explicit
reconstruction map.

`make startup-check` retains the separate instruction-level HDL
comparison of captures and memory effects through the first PV.
The C matrix in `build/candidate/startup.csv` also covers Reset.
Addresses and data are logical bytes. Accumulator and RSO are raw levels
with known masks. Flag values 0, 1 and 2 mean unknown, low and high.
The power paths agree across seeds. Pressing Reset **at the stop**
retains the cleared RAM. All three reads of 008A then yield known zero.
The path reaches 23E3 via 1E91 and stops at 174C on 41. Immediate Reset
with unknown RAM stops on W1 at 02CB. Concrete seeds take different
paths. The Reset diagnostics do not establish when the physical
machine accepts Reset or whether it reaches a polling loop.

## Circuit interpretation

One wiring correction applies to all profiles. On П4 3.093.357 (1)
and (2), D15.2 pin 5 reads net 137. Backplane 5.282.351 connects
X7:37 to X9:40 and X11:44, the positive group A output, not the
adjacent group B signal on net 147. Direct 24/25 accesses leave the
RSO drivers off. The remaining unresolved pulls therefore affect
Reset too.

The following interpretations remain experimental.

- П4 D26 and D29, including the initialization input on net 144 and
  the conditional term on net 07, suggest a parallel load of РгСМ.
  The experiment clocks the idle П3 logic function C at entry, after
  stores and on conditional transfers. All-high raw output gives
  logical zero even with unknown operands. W0 clears on leaving I.t1.
- П5 3.093.358 (1) D20.2 drives the K1 line to D32 and via X10:15
  to П4 X8:13. The D14/D34 candidate path selects РгСМ before I.t3.
  The model treats 58–5F as writeback at the retained AO, preserving
  the ALU flags. It uses the plus preset for group K.
- П6 3.055.150 (1) input 6 uses D1–D4 pin 13 for the low nibble.
  The upper pins are assumed high. The same open-input assumption
  applies to unresolved select 4 and 5 inputs. The short and B groups
  share the CPU byte handshake with direction from the source mux.
- F8–FF and B8–BF first read the pointer using select 5. RIO feeds
  AO at II.t1. D34.2 enables the RSO page for the second exchange.
  The read consumer uses addition. Only the page action of 31/39
  is modeled. Other data effects of these instructions remain open.
- In the 4 KiB profile, addresses above 0FFF with fully known pins
  generate a distinct timeout event. A missing write changes no RAM
  and a missing read samples released high pins. No reply is invented
  on the local memory bus. The timeout duration and bias need
  measurement. With this option off, execution stops on the first
  nonlocal probe.

## ROM evidence and how to repeat it

The per-selection check in `tools/rom.py` finds A6 mirrored across all
512 byte pairs of 2000–23FF. This is the only such 1 KiB selection in
the candidate. Both available П7 reads contain the same bytes across
that interval. A whole-image test misses it because A6 varies elsewhere
in the cut read. [Both acquisitions had A6 faults](p7.md#evidence).
The first had intermittent A6. For the second, A6 was disconnected.
Neither recovers the missing 512 bytes. The first p7-utp file matches
p7-utp-cut indexed with reader A6 low across the entire 16 KiB. It differs at 7,576 positions overall
and stops earlier at 02E2 on opcode 92. Neither file has been patched.

On the **v3 reconstruction** the reader inverts address pins. In this
interval X1:26–28 are high, selecting D3 pin 4 under the
[155 decoder convention](https://www.ti.com/lit/ds/symlink/sn74ls156.pdf).
This enables D4/D6 pin 11. Low X1:29 selects D6 via D12 pins 9/8
and D14 pins 5/4 when board select is active. X1:22 reaches D2 pins
3/4 and A6 on pin 20 of all sixteen ROMs. `make board-check` checks
these connections against the pinned KiCad export. Confirm the
physical revision before relying on the component designator.

An independent full 16 KiB logical П7 reader file can be tested with
`make boot P7=/path/to/read.bin`. It substitutes only that reader
range in memory and writes `build/alternate-startup.csv`. Compare
the number of changes outside 2000–23FF and whether 212A/216A and
23A3/23E3 still match. Preserve the board revision and unmodified
reads. A clean address test alone cannot establish compatible firmware.

## What would settle it

1. Obtain an independent П7 read, especially 2000–23FF. Check D6 pin 20
   on the v3 reconstruction and confirm the physical board revision.
2. Verify the F0 write, K1 writeback, indirect read/write order, D26 idle
   load and missing-board timeout against a [hardware
   capture](boot-trials.md#measurement-request-for-a-board-owner).
3. Re-evaluate the first unsupported operations on the verified ROM
   before extending the terminal path. Strict execution still needs
   independent evidence for width, direction, strobes and pin bias.
