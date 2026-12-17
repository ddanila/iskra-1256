# CPU comparison on both firmware images

The museum runs one instruction core. These measurements compare it with
the separate edge model and selected circuits in SystemVerilog. The two
trainer languages share one П10 + П9 image. The П7 case uses the
[guarded reconstruction](functional.md). No pacing or ROM changes are
needed to repeat the comparison.

[Flag verification](flags.md) isolates the reset branch at 1806 and
replays both decimal loops through RET. The startup numbers below
describe the original comparison profile. See [independent boots](circuit-boot.md)
for the extended profile, terminal traces, Reset outcomes and [whole-library regression](circuit-boot.md#whole-library-regression).

## Reproduce

Run `make cpu-diff` for both cold starts, or add `FIRMWARE=trainer`,
`p7` or `sparse` to select one new comparison. The earlier startup
regression also runs. For museum coverage, follow the
[browser prerequisites](../README.md#museum-browser-build) and run

```sh
make cpu-accuracy-report RESTORED=1 WASI_CC=/path/to/wasi-sdk/bin/clang
```

`make cpu-vectors` runs the session and instruction checks alone with
the same variables. Local evidence lives in `build/accuracy/`. The report
also exports `build/browser/accuracy.json` tied to the exact manifest,
module and source revisions. Repeat the export after committing.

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
for A0 and 0000 instead of 0020 for B0. Both experiments remain available.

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
See `p7.json`, `sparse.json` and `trainer.json` for recent captures, masks,
first flag differences, pending accesses and edge counts.

## Instruction evidence

[81 sessions](isa-profile.md) retire 210,104,124 instructions across 214
listed encodings. Per session the sampler retains the first retired
instance per opcode, profiling detail and incoming flag pair. Empty boots
are recorded separately. The resulting 106,156 П7 and 6,598 trainer
samples include those boots. The directed set adds 32 states per byte
at PC 12FF, including return-stack wrap, nonzero retained addresses,
missing RAM and the 30 unused listed encodings. Eleven unlisted bytes
trap. 39 shares the first decoder lines and cycle pin with 31 but stays
unlisted. See `vectors.json` for all twelve decoder results.

The independent architectural replay checks registers, page wrap,
stack effects, ordered accesses, masks, absent RAM and packed decimal
results. Device replies and the newly exposed stack word on return
remain inputs. The 8,576 distinct HDL vectors exercise the П3 binary
ALU, raw digit arithmetic, K preset, logic and П4 conditions. They do
not establish the entire decimal sequencer or write strobes. In 69 of
3,285 П7 and 4 of 164 trainer decimal samples, subtraction from base 16
copies W1 to W2 where full-width no-borrow differs. These samples are
in `decimal.json`. Section 1.10 specifies this copy. The [loop replay](flags.md#decimal-arithmetic) checks both outcomes.

## П7 and timing

`p7-map.json` covers all 512 damaged positions. Role bits 1, 2 and 4
mean opcode, operand and lookup. Observed predecessors are separate
from possible branch, return and dual-bank call targets. Catalog sessions
read 420 of 455 experimental bytes. Including media, compatibility and
boundary probes raises this to 453. The remaining JMP at 21F8–21F9
would require return from 016B via 21F6. The observed command path
dispatches at 0183. Execution coverage cannot authenticate lost bytes.

All 57 holes stay guarded. For F03 formats 40 and 50, zero, ±1, both
signed magnitude limits and the first positive overflow reach 22FF.
At 2244 the format selects 22FA. The direction bit tested at 22FB is
clear, so 22FD falls through into a one-byte gap before retained 2300.
`f03.json` records candidate big-endian bytes and traces. The manual
example should yield ABCD. F02 input tests cover all 256 single-byte
values and 16 two-byte cases. A binary output routine still needs a
verified entry, packing, bounds and return path.

`timing.json` separates retired polls, blocked attempts, requests,
arming, consumption, interrupt requests and trainer 0F10 wait gaps.
Empty trainer startup produces one five-instruction repeat and one
other wait. Pong generates 100 keyboard interrupts. The Д15 test 3
stream totals 6,417,749 instructions including entry, with a manual
estimate of 16.14–22.81 seconds. These sums use the instruction time
ranges. They exclude external waits and the 1 μs refresh after over
46 μs of continuous RAM accesses. The edge model includes experimental
service edges. Converting those edges directly to 6 MHz elapsed time
would be misleading. The trainer wait rule and browser rate stay unchanged.
