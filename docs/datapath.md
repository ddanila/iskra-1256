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
D14.2 combines 221 and pins 12 and 6 for S0. D14.3 combines 217 and
pins 5 and 6 for S1. S2 complements S0, S3 follows 217 and D9.2
combines 217 and 221 for M. D12 and D13 use the active-high pin
[74181 table](https://ecelabs.njit.edu/student_resources/datas/74181.pdf).
A takes РгСМ, B takes M2 and D12 pin 16 feeds D13 pin 7.
The test treats 129 as the carry input and keeps it unknown until driven.

During II.t1 the control projection drives the following candidate levels.
The table reports electrical values before any instruction interpretation.

| РгМ | Low input | M | S |
|---|---|---|---|
| 20 | 240 | 1 | 9 |
| 21 | 244 | 1 | B |
| 22 | 222 | 1 | E |
| 23 | 221 | 0 | 9 |

The trace packs M above S in the mode field. At 02C9, 21 with the
following byte 01 gives M2=FE. With unknown РгСМ only F bit zero is
known in this experiment. No assumption of cleared RAM or a zero
accumulator is required. A sampled result may enter the projected
accumulator. Unknown side effects invalidate it.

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

The original-ROM run withholds speculative W writes. Resolve the
П5 D7/D8 and D16 timing, the П4 D33 carry controls, the D26 and
net 234 strobes and the memory effects of 24/25 before consuming the
projected flags. The default experiment reports AP activity through
these gaps. The strict run stops before assuming data movement.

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
check verifies connector and chip pin order independently. Firmware has
no automatic memory transaction generator yet.
