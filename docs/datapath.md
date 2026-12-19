# Datapath and local memory

The evidence comes from the pinned schematic fork. Use 3.093.356,
3.093.357 and 3.093.358 (both scans), 3.055.150 (1), 3.055.148,
3.055.147 revision 1 and 5.282.351. The plus-prefixed numbers on
the logic drawings mark placement. The D numbers below identify packages.

## Bus and arithmetic

П6 select 2 presents the inverted logical reader byte to M3. The route
model accepts the settled source commands at П3 D25/D26 and follows
the П11 M4, П2 M1 and П3 M2 muxes. With all overrides inactive the
candidate byte travels unchanged. П2 D1/D2 show repeated low nibble
inputs. The corresponding upper inputs of D3/D4 lack a drawn source,
so those bits stay unknown. Correction is externally supplied and the
fourth П3 source stays unknown.

П3 D2 uses the [155 decoder pin order](https://www.ti.com/lit/ds/symlink/sn74ls156.pdf).
The drawing numbers the lower section Q1–Q4 and the upper section
Q5–Q8. Q6 is pin 6 and Q7 is pin 5. The junction on Q7 feeds both
gates. D14.2 combines 221 and pins 12 and 5 for S0. D14.3 combines 217 and
pins 5 and 6 for S1. S2 complements S0, S3 follows 217 and D9.2
combines 217 and 221 for M. D12 and D13 use the active-high pin
[74181 table](https://ecelabs.njit.edu/student_resources/datas/74181.pdf).
A takes РгСМ, B takes M2 and D12 pin 16 feeds D13 pin 7.
Net 129 is the carry input. For direct literals the model clocks the
grounded D input of П4 D33.2 when /I.t1 rises, assuming the D24
preset terms are idle. This sets Cn low and adds one in arithmetic
mode. Other carry presets and decimal correction remain open.

During II.t1 the control projection drives the following candidate levels.
The table reports electrical values before any instruction interpretation.

| РгМ | Low input | M | S |
|---|---|---|---|
| 20 | 240 | 1 | 9 |
| 21 | 244 | 1 | E |
| 22 | 222 | 1 | B |
| 23 | 221 | 0 | 9 |

The trace packs M above S in the mode field. At 02C9, 21 with the
following byte 01 gives M2=FE. Mode E computes the physical OR.
F[7:1] are high and F[0] copies the accumulator bit. Consequently
the comparison needs precisely that bit from the preceding 24 8A path.
No cleared RAM or accumulator is assumed.

## Conditions and address loads

The isolated П3 write experiment samples D17/D18 and D10 at f0 with
IV.t2 inactive and asynchronous overrides idle. In this case D6/D11
qualify the all-high F comparator with net 106 and D3 passes the
upper carry pin to W2. П4 D5 combines decoded lines with W1 and W2.

| РгМ | D5/D19 transfer input |
|---|---|
| 2C | inverted W1 |
| 2D | W1 |
| 2E | W2 |
| 2F | direct БП |

D27 and П6 D31 gate the low counter load at f0. A known taken
condition loads the continuation byte. A known false condition advances
past it. The model stops when the controlling flag is unknown. The
П4 D26 path contributes to the РгСМ write, separate from D5.

For 20–23, П5 D11 and D8 enable the II.t1 transfer. П4 D28
inhibits the plus input for the three AVDC operations. Both models
sample at f0 and commit the saved result and flags as f0 falls
under the D26/D29 and D18.3 interpretation. Verilog clocks the
saved comparison inputs and carry through `p3_flags` at literal
writeback. Invalidating simulator knowledge leaves the physical
preset and clear pins inactive. The trace compares
the accumulator and its known mask separately from the ALU sample.
This subset assumes idle external overrides, idle П5 D33 source
terms and no asynchronous flag set or clear. The decoded П4 D34
(+8) terms for TAB in I.t2 and PK in II.t1 do not establish the
source for the first I.t2 load. A known accumulator by itself
cannot authorize that load.

## Memory

The [processor manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=3)
§7, tables 7–8, defines a word address and lower, upper or full-word
transactions. Byte exchange uses the lower bus lanes even for the upper
half. The model accepts logical levels after decoding the negative bus
polarity. It retains a pending call, commits on answer once and waits
for release. Reset cancels the transaction and preserves stored data.

The original П1 reconstruction has 32 K507RU1 chips. On 5.282.351
sheet 1, X1–X5 of the array take address positions 1–5. Y1–Y5 take
8, 7, 6, 9 and 10. The KiCad DI numbering runs in reverse order
within each byte. Both groups share eight connector lines through the
backplane. The local adapter uses the eleventh coordinate to select one
of the two banks and models the final effect of a word exchange atomically.
This is a logical address after selection. The full CPU address source,
bank polarity, byte sequencing, refresh and П3 D15 delays remain open.

`make memory` drives calls externally. It covers both banks, unwritten
reads, masked data, wide and byte accesses, waits and release. The board
check verifies connector and chip pin order independently.


### Processor side of the memory interface

In the direct group Я experiment, П5 D14.2 pulls X9:32 low at II.t1
f0. Backplane sheet 1 routes this to X3:31, П2 net 131. D21 and D22
sample the eight raw M1 pins. For 25 45 the resulting value is BA.
This only describes the low counter. It does not identify a RAM cell.
Both models evaluate the group Я input of П5 D7 (+22)
at II.t3, followed by D23.3 and D24.1 on X10:43. This is a candidate
set pulse on П3 X6:43. Strict execution now reaches this pulse.

For 25 the candidate П4 D16.1, D14.2 and D34 term selects РгСМ
in II.t2. П3 D25/D26 hold that command into II.t3. The high mux
select reaches П4 D4 through X6:35 to X8:36. In the access case D4
pin 3 selects the РгИО load via X8:6 to X4:1. The model assumes
П6 select zero passes M2 and idle П11 passes M3 to M4. For 24 the
select stays low and the store load is inactive.

П2 D13–D16 and D9–D12 use the [К155ХЛ1 port arrangement](https://elparts.mekweb.eu/ds/%D0%9A%D0%9C155%D0%9B%D0%9D1.pdf#page=49).
The isolated model groups two cells per package. It applies decoded
M4 or МП loads to РгИО and РгСО independently and retains undriven
lanes. Electrical contention, simultaneous writes to a cell and the
generation of those selects are outside this model.

3.030.002 ТО §6.7.1 and appendix 4 name these registers. РгИО is the
регистр информации ОЗУ (RAM data register, `rio` in both models) and
РгСО the регистр страниц ОЗУ (RAM page register, `rso`). The 3.055.147
label above D13 reads РГИО. Earlier revisions of these notes misread
the slanted И as Н and wrote РгНО and RNO.

### Direct byte address candidate

On П2 3.055.147, D25 pin 6 carries the МЛ/СТ command to X4:17.
D25 pin 11 and D26–D28 pins 6 and 11 supply AMP1–7. The direct
port interpretation places AO bit zero on the command and the other
seven bits on these address lines. D9–D12 supply AMP8–15 through
their third ports. Thus the raw word pins are {RSO, AO[7:1]}.
At Reset 25 45 gives AO=BA, AMP=005D with mask 007F, and an
active-low upper lane. Three released high lines and the missing width prevent a strict transaction.

The trace columns direct_amp_n, direct_amp_mask and direct_upper_n
describe the combinational candidate even when its ports are disabled.
The lane uses the W column encoding. The [startup experiment](startup.md) enables RSO only on the second
indirect access. Direct accesses use the resolved released lines.
The separate legacy fixture takes AO as the entire low word byte.
### Register and address controls

On П4 variant (2), D3 pin 4 decodes 37 and 3F. The candidate D6.2
and D34 path selects РгСМ at I.t1. D7.2 and D6.3 assert the write
at I.t2 f0 through X7:41 to X3:39. П2 D9–D12 then capture M4.
This interpretation assumes idle competing sources and the П6 M2
pass-through. The projected 0002 capture has unknown data.

П4 D34.2 drives X8:40 to X4:41. П2 D30.6 inverts this signal for
the third port of D9–D12. I.t2 clocks a low input. At II.t1,
positive group A on X7:37 presets the trigger through D15.2. П4 D33.1 supplies the
complementary trigger at X7:48 to X4:9. Its high state after I.t2
enables D27–D28 during access. The trace packs ML/ST in bit zero
and AMP1–15 above it. The drive column shows enabled outputs.
active_n and active_mask give raw data and known bits. Disabled
outputs have no assigned electrical level.

П2 D29.1 combines this second trigger with arithmetic at X4:37.
With arithmetic low, all four chips take AO. With both inputs high,
the alternative port takes AO[7:4], inverted AO7 and three high
inputs. With only arithmetic high the upper cells hold. The isolated
port tests cover these selections. Arithmetic instruction timing is
still open.

П5 D33 pins on X10:27 and
X10:17 reach П2 X4:18 and X4:19. Their presence alone does not
establish register initialization or the transfer width.

Unknown or nonlocal destinations block strict execution. An unknown
data bit overwrites
the corresponding known mask only on an authorized store answer.

`make memory-diff` supplies synthetic ROMs and both address configurations
to C and HDL. The explicit cases include partial masks. The direct cases
load RSO through 37 or 3F. Each stores the accumulator, overwrites
РгИО at another address and reads the first location. The HDL advances
its own CPU to the access strobe, then drives the П2 and П1 models
through call, wait, answer, call withdrawal and answer release.
The CPU samples read data on withdrawal while the reply is valid.
This follows the ordering in processor manual §7.2.3. Service edges
are uncalibrated. Verify П3 D5 port timing, X6:20 to X4:28, D15 inhibit and
the read consumer before extending strict execution beyond that boundary.

### Read consumer experiment

Run `make readback-integrated-diff` to compare independent C and
Verilog executions of `21 00 3F 23 xx 25 8A 21 00 24 8A 21 01 2C FD`.
The test sweeps every byte. A second program stores its complement
at 8B before reading 8A, so stale RIO data fails the comparison.
It also delays the RAM answer. The C trace in
`build/readback-integrated.txt` supplies expected observations only.

The trial enables `LOCAL_BYTE` and `RELEASED_HIGH` on `machine_core`.
Hold `clk` steady while `hold_cpu` is high and pulse `commit` to service
the call. Unresolved or out-of-range addresses block service. After
release, mode 0 stops with the reply in RIO. Modes 1 and 2 route
the physical RIO byte through M1, M2 and the ALU to the accumulator
with II.t1 disabled. The following 21 01 produces W1 for 2C FD.

With raw accumulator FF and W0 low, idle controls (mode 1) give FF
and the branch falls through. Plus (mode 2) passes RIO and takes
the branch for odd stored bytes. `make readback-diff` sweeps both
ALU inputs and W0 separately. The actual read strobe remains unresolved.

### Electrical resolution and local byte experiment

On П2 3.055.147 revision 1 the lower resistor bank joins rail A
(+5 V). The conservative transcription uses the following matches
to the AMP connector labels on 5.282.351 sheet 1.

| AMP | П2 net | Candidate pull |
|---|---|---|
| 9 | 143 | R9 |
| 10 | 105 | R12 |
| 11 | 226 | R13 |
| 12 | 145 | R14 |
| 15 | 140 | R17 |

The machine uses mask 9E00 with the lane at bit zero. The F0 driven
pins are 0007/000F and the resolved pins are 9E07/9E0F. The C
resolver and HDL strength model preserve a driven unknown under a
pull. Opposing pulls without a driver also give unknown. The trace
represents a released line without bias by a clear known bit and
a clear drive bit. These are digital approximations.

Check continuity on the unpowered board between X3:7 (AMP8),
X3:33 (AMP13) and X3:47 (AMP14) and the signal ends of the
resistors around R10–R16. Verify the ambiguous numerals and check
the +5 V end separately. For П6 D5–D8 inspect pin 14 on each
package for traces, links or a resistor to either rail. Repeat on
pin 15 for D3–D8 for group K. Both П6 drawings leave the upper
select-5 sources unspecified. [TI's Designing With Logic](https://www.ti.com/lit/an/sdya009c/sdya009c.pdf)
describes the high tendency of open bipolar inputs. That makes all
high a useful trial. It cannot establish that these pins are open.

For the local byte trial the high П3 mux selector runs from D25 Q2
through D8.2 to D5 M22. D21 supplies the write trigger on X6:38
to X4:39. The modeled access samples that selector on the access
strobe. With idle competing inputs F0 and 24 read, and 25 writes.
The П2 RIO low port carries the byte for either lane. This assumes
an inactive upper data port and no DMA. The separate 8/16 command
in manual §7 has no verified generator here. In particular the
П5 D33 ML and ST lines alone cannot establish its level. The
experiment rejects a mixture of the local model and external pins.

`make short-memory-diff` sweeps F0–F7 and the П6 pin 14 inputs.
The schematic mask leaves the call blocked. With `RELEASED_HIGH`
and `LOCAL_BYTE`, each trial stores 35 and CA in opposite lanes
before the short read. Compare the reply in RIO with the inverted
stored byte. The check covers delayed answers, Reset during a call
and all [read modes](#read-consumer-experiment).

Confirm D5 port timing against X6:29 to X4:29, call X6:20 to
X4:28 and reply X4:10 to X6:12. Establish the timing of П5 D34
pin 8, X9:37 to X5:37, relative to the register clock before
promoting either RIO consumer to strict execution.
