# First ROM fetch

Run `make fetch` to rebuild the candidate ROM locally and compare C and
Verilog through the first falling edge of the period clock. The trace is
`build/candidate/fetch.csv`. Each experiment begins at edge 0 with clock
208 low. Phase and period are zero-based. Masks, addresses and bytes are
hexadecimal. Ignore rgm and decoder masks when valid is zero.

## What the experiment predicts

| Entry | X1:30 | Address | РгМ | Next bus address | Bus data | Next period |
|---|---|---|---|---|---|---|
| Power | high | 0000 | F0 | 0001 | 58 | I |
| Reset | high | 0100 | 23 | 0101 | 40 | II |
| Power | low | 4000 | C0 | 4001 | 25 | I |
| Reset | low | 4100 | 30 | 4101 | 0F | II |

The table shows hypotheses for the pinned reads. A byte on the bus can
be an operand, another command or unused. No subsequent capture is implied.
Both bank levels remain candidates. See [ROM evidence](p6.md) for the
manual entry points and dump selection.

## Reading the circuit

Open the pinned fork with `make viewer`. The [route table](signals.csv)
uses 5.282.351, П3 3.093.356, П4 3.093.357 (2), П5 3.093.358 (2)
and П6 3.055.150 (1). For example X12:7/33 is contact 7 on X12,
local net 33. П6 (2) uses the connector number scheme instead.
The table covers the modeled paths and selected external inputs.
`make signals` checks missing timing inputs, numbering, duplicate pins
and net conflicts. This cannot verify handwriting or board revision.

* On П3 D20.2 toggles on rising 208, D20.1 samples it on falling 208.
  With the block circuit idle, the pair runs 00, 10, 11, 01, 00.
  D17.4 gives f0 at 11. We read D19.3 as the inhibit at 00 and
  D22.3 as its complement at D7 C2. Check this polarity on hardware.
* D7 uses the divide-by-six section of the [92 counter](https://www.ti.com/lit/ds/symlink/sn74ls92.pdf),
  pp. 2–3. The second pin label is faint. We read pins 11 and 9
  as QB and QC. The reference cycles through 0,1,2,4,5,6. The C
  model retains only the two observed bits. Falling QC clocks D31 and
  D30 together. The D23/D24 network uses 105, 221, 231 and 234.
  Only 105 can change the outcome from period I. Unknown pins are
  retained in Verilog and evaluated over all completions in C.
* П4 D2 and П5 D4 decode phase plus four times period with both enables
  tied. At I.t1, П5 net 146 feeds П6 D24 and the two D28 AND gates.
  Given a pending D16.2 request, D9/D10 admit the ROM byte. At f0,
  П4 D25.3 drops net 106. This clears the request via П6 D28.3 and
  drives П4 D23.2 to increment СчАП. We assume the latch closes
  before the changed ROM data arrives. The HDL delay establishes this
  ordering only. It has no calibrated time unit.
* On П6 we interpret D29.2 and the following inverter as clocking
  D16.2 on the rising conjunction of 39, 36 and 130 (inverted t3).
  That generates a request at release and again at the end of t3.
  The experiment assumes no stack return, no additional preset or
  clear pulses, prompt ROM response, no address loads, no simultaneous
  stack commands, and no П3 D15 clock inhibition. These conditions
  need verification against the remaining gates.

## First period decision

П4 D12 and its output inverter drive X7:9 to П3 D31. The following
assertions pull 105 low. Numbers are decoded outputs except where marked
as physical pins. D numbers identify packages, plus numbers give placement.

| Path | Inputs interpreted as assertions |
|---|---|
| П4 local | D1 outputs 7, 8, 9 via D17 and D6, or D3 pins 10, 4, 12 |
| П5 X9:5 | D3 outputs 4–7, 10, 11 |
| П5 X9:26 | D2 outputs 10, 12, 14 |
| П5 X9:43 | D2 outputs 6, 13 |
| П5 X9:47 | D5 pins 10, 11, 12, interpreted as high nibble 4, 8, C |

D5 follows the [155 pin assignment](https://www.ti.com/lit/ds/symlink/sn74ls156.pdf)
with address bits from РгМ 7 and 8, and section enables from 5 and 6.
The D5 and D12 junctions are inferred from scans. Sweeping all 256 latch
values compares the two implementations of these readings. Independent
physical traces would test the interpretation itself.

## Return path and limits

`make steps` drives separate synthetic pulses on П6. D17 counts around
16 slots. D18–D21 store six page bits and eight low address bits. The
model assumes inverting RAM outputs, with 35 selecting the page at t3
and the low byte otherwise. It rejects reads from unwritten slots and
a full eight-bit load from the six-bit page source. SP zero is relative.
No stack position or RAM contents are inferred from a power cycle.

For page writes the model samples D1–D6 at net 28. Select 7 takes
111–115 and the inverted D16.1 output 77. D16.1 samples 50. Selects
4–6 and the upper two bits of select 7 remain unresolved. The models
exercise externally ordered stack and page operations independently of
the fetch experiment.

The trace stops after 12 half cycles. Before extending it, resolve П4
D23.2's other inputs, П6 D31 load and clear, the 137–139 selection
network and strobes 20, 21, 28, 30–32 and 34. Check D15 against the
ROM response. Capture the first nonsequential address only when all
controls that could change it are accounted for. A repeated period I
alone cannot establish a second fetch or an instruction boundary.
