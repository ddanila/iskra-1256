# CPU comparison on both firmware images

How closely does the instruction core behind the museum agree with the
separate edge model and selected SystemVerilog circuits? Both reach the
[startup boundaries below](#startup) together. The known differences are
flags after an add from RAM, which can change a branch after an immediate
Reset.

The two trainer languages share one П10 + П9 image. The П7 case uses the
[guarded reconstruction](functional.md). The startup numbers describe the
original comparison profile. See [independent boots](circuit-boot.md) for
the extended profile and [flag verification](flags.md) for the reset branch
at 1806.

## Reproduce

Run `make cpu-diff` for both cold starts, or add `FIRMWARE=trainer`,
`p7` or `sparse` to select one. For the full native comparison, prepare the
[restored inputs](../README.md#native-firmware-research) and run
`make cpu-accuracy-report RESTORED=1`. Reports and traces go to
`build/accuracy/`. After committing, `make cpu-accuracy-export` checks the
same evidence against the browser build and packages it for DAC.

## Startup

Reader offsets are local to each 16 KiB image. Each starts at zero on
the lower ROM input. Physical board selection remains open. RAM starts
unknown, filled with 00, FF, AA or 55, or seeded with one of eight
pseudorandom patterns. The functional run reverses the lane bit order
and swaps the physical address lines just as the RAM board does. Its
zero fill on unknown cells supplies no evidence about masked bits.

The P6 route sweep tries 64 upper patterns for select 4 and 16 each for
5 and 6. Only FC, E0 and D0 respectively fit every manual K, A and B
address. This constrains raw levels in that model. The drawings leave
the upper inputs unresolved. Leaving them unknown stops at the first
store. The older high-input experiment writes 0008 instead of 0018
for A0 and 0000 instead of 0020 for B0.

| Power run | Last capture | Captures | RAM events including timeouts | Stop |
|---|---|---:|---:|---|
| П7 retained bytes | 216A | 1,193 | 1,087 | First reconstructed opcode required |
| П7 with reconstruction | 2170 | 1,198 | 1,092 | Unverified subtraction bus controls for 70 |
| П10 + П9 | 0003 | 3 | 2 | Missing П4 D27 M2 control for 30 |

All 13 power runs per image reach those boundaries. A capture includes
the instruction that stops. The comparison checks PC, opcode, known
ACC and RSO bits, known bank, stack position and valid top, operand
reads, ordered RAM events and flags. П5 saves the operand address,
so the comparison increments its low byte for the functional return PC.
A sparse run excludes reset after a missing byte. The independent HDL
memory loop reaches the first ПВ at 001A after 1,122 captures and 1,042
transactions, including 232 indirect stores. The older experiment gives
1,186 and 1,106. The trainer HDL checks two writes then calculates 1640
from the table with architectural dispatch logic. D27 remains unverified.

**Baseline flag differences.** The functional core updates W2 on an add
from RAM. The experimental read strobe only writes ACC. W2 first differs
at 0005 and W1 at 0006, with 321 and 653 differing captures respectively
on the reconstructed power run. The simplified П3 write path qualifies
equality on logic operations. It lacks a verified arithmetic C4 latch.
The comparator records those differences and continues while the branch
inputs agree. With immediate Reset, seven RAM seeds expose a W2 branch
difference at 1806 after ADD at 1804. Five reach 2170. Unknown RAM stops
at 02CB. All 13 resets after the reconstructed power stop reach 2170.

## Instruction evidence

For each session the sampler retains the first retired instance per
opcode, profiling detail and incoming flag pair. It records empty boots
separately. The directed set adds 32 states per byte
at PC 12FF, including return-stack wrap, nonzero retained addresses,
missing RAM and the 30 unused listed encodings. Six unlisted bytes
trap. Six [experimental aliases](undocumented.md) execute in both engines.

The independent architectural replay checks registers, page wrap,
stack effects, ordered accesses, masks, absent RAM and packed decimal
results. Device replies and the newly exposed stack word on return
remain inputs. The 8,576 distinct HDL vectors exercise the П3 binary
ALU, raw digit arithmetic, K preset, logic and П4 conditions. They do
not establish the entire decimal sequencer or write strobes. In 69 of
3,285 П7 and 4 of 164 trainer decimal samples, subtraction from base 16
copies W1 to W2 where full-width no-borrow differs. Section 1.10 specifies
this copy. The [loop replay](flags.md#decimal-arithmetic) checks both outcomes.

## П7 and timing

`p7-map.json` covers all 512 damaged positions. Catalog sessions
read 420 of 455 experimental bytes. Including media, compatibility and
boundary probes raises this to 453. The remaining JMP at 21F8–21F9
would require return from 016B via 21F6. The observed command path
dispatches at 0183. Execution coverage cannot authenticate lost bytes.

All 57 holes stay guarded. For F03 formats 40 and 50, zero, ±1, both
signed magnitude limits and the first positive overflow reach 22FF.
At 2244 the format selects 22FA. The direction bit tested at 22FB is
clear, so 22FD falls through into a one-byte gap before retained 2300.
The manual example should yield ABCD. F02 input tests cover all 256 single-byte
values and 16 two-byte cases. A binary output routine still needs a
verified entry, packing, bounds and return path.

Empty trainer startup produces one five-instruction repeat and one
other wait. Pong generates 100 keyboard interrupts. The Д15 test 3
stream totals 6,417,749 instructions including entry, with a manual
estimate of 16.14–22.81 seconds. These sums use the instruction time
ranges. They exclude external waits and the 1 μs refresh after over
46 μs of continuous RAM accesses. The edge model includes experimental
service edges. Converting those edges directly to 6 MHz elapsed time
would be misleading.
