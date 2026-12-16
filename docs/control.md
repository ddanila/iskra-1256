# Continuous ROM control

Run `make trace-diff rom-map` after `make sources`. The two entries
(power and Reset) and two static X1:30 levels give four experiments.
The [П7 jumper evidence](p6.md) leaves the installed configuration open.
Offsets are hexadecimal indices in the logical reader image.

## How to read the trace

Each row describes the settled state after one half cycle, starting with
edge zero. The events mask in machine.h identifies capture (001), count
(002), operand sample (004), low load (008), page load (010), stack write
(020), SP up/down (040/080) and USP update (100). A sample uses the
previous row's bus. The map compares each capture with the successor of
the last sampled byte, wrapping only the low counter. It excludes
intermediate mux addresses. A stop describes the first uncommitted
transition or a user limit. AP may have advanced past РгМ.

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

The transition into period III needs the П3 datapath. Power at the same
level stops on F8 at 0003. With X1:30 low, power and Reset reach 30 at
4003 and 4100 respectively. These three paths need П4 D27 inputs.
Agreement between models checks implementation consistency. No physical
trace verifies these paths.

## Circuit interpretation

Use the [fetch drawings](fetch.md) and [connector routes](signals.csv).
The machine extends the free-running timing case with immediate ROM,
no external stack transfer, relative SP zero and cleared USP. A withheld
ready flag freezes a pending request. D15 delays remain unresolved.

- П5 3.093.358 sheet 2 D30.2 combines active-low outputs 4 and 5.
  X10:11 reaches X8:12. Reading this as group Я at П4 D13.2 enables
  the extra count at II.t2 through D23.1, D22.3 and D23.2. This
  interpretation leaves the memory side effects open.
- П5 D5 pin 7 selects the ПВ path for 00–1F. П6 D16.2 renews the request
  at the end of t3. D29–D33 select the requested ROM byte at II.t1
  and РгМ/USP at II.t2. П4 D29.1 qualifies page loading with fC.
  Return uses stack select 1 in I.t2 and I.t3, then decrements SP.
  An unwritten stack slot stops execution.
- П4 D3 pin 9 reaches П3 net 227. П5 D14.1 drives 231 from the
  arithmetic decodes. Net 234 stays unknown. The timing model accepts
  only decisions independent of its value.

## Components awaiting CPU wiring

П3 3.093.356 D12 and D13 use the active-high data convention from the
[74181 function table](https://ecelabs.njit.edu/student_resources/datas/74181.pdf).
D12 pin 16 feeds D13 pin 7. The C table and HDL bit equations expose
F and both active-low carry pins. Resolve A, B, S, M, initial carry,
flag storage and writeback before connecting period III.

The original hardware reconstruction in p1-board has 32 K507RU1 chips.
Two banks each store 1024 words of 16 bits. WR1–4 select nibbles.
The C array tracks known bits, and the HDL models individual chips.
X and Y are internal coordinates. П2 must supply address order, timing
and enables before these can represent CPU reads or writes. The board
check uses the original П1 and П7 v3 netlists independently.
