# The twelve bytes missing from Table 12

[3.030.002 ТО](logic-unit.md), printed p. 44, lists 44 rows covering 244
encodings. There are six experimental aliases and six unresolved bytes.
An alias here means equivalent decoded controls within the tested model.
No physical CPU trace establishes how a real board responds to these
instructions. Default listings use `.byte` for all twelve. The interpreter
and circuit boot accept six aliases, bringing executable coverage to
250/256. The six open outputs stop before capture in normal execution.

## Default execution and replay

Run `make alias-replay RESTORED=1 WASI_CC=build/sdk/bin/wasm32-wasip1-clang`
to generate build/undocumented/aliases.json. The 81 catalog cases
exercise 1,211 distinct sites for the documented instructions. Select
the first site in each occupied ROM half per image and instruction,
visiting shorter sessions first and breaking ties by ID. Include all
29 reconstructed BANK sites. Three require additional keyboard probes
from the П7 audit. The 49 temporary one-byte substitutions compare the
original and altered images on each engine, with independent cold
starts. The library comparison covers rolling architectural and RAM
access digests, device output, input boundaries and final memory.
No substitution changes the distributed ROM.

| Alias | Listed | П7 sites | Trainer sites | Overlays across both images |
|---|---|---:|---:|---:|
| RET.33 | 3B | 343 | 280 | 4 |
| PAGE.37 | 3F | 97 | 37 | 4 |
| DISPATCH.38 | 30 | 55 | 177 | 4 |
| BANK.39 | 31 | 155 | 57 | 33 |
| BCDADD.3D | 35 | 3 | 3 | 2 |
| BCDSUB.3E | 36 | 2 | 2 | 2 |

The SAT check also tests the absolute decoder strobes so equal but
missing selects fail. The independent edge model uses the original
decoder outputs. Only the fast interpreter maps instruction meanings.
The original opcode stays on the ROM bus. For aliases, preflight
rejects unwritten stack slots, missing dispatch operands or slots,
pages above 3F and invalid packed digits before architectural changes.
Those checks are emulator policy. Invalid input behavior on a board
and physical decimal timing remain unknown. The [П7 audit](p7-audit.md)
measures the effect of this policy on deliberately altered code.

## Drawing audit

Use the pinned [П6 interface](p6.md#following-the-strobes), 5.282.351
interconnect and [П4/П5 control paths](control.md). Both scans of each
control board show the same connections at the decoder outputs below.
D identifiers label components. The plus numbers on the drawings label
placements. Bit positions here start at zero. The fourth РгМ bit on
the drawings is bit 3 here.

П6 3.055.150 D10 provides the high nibble and its complement. D26
selects net 131 for 2x (X12:38) and 132 for 3x (X12:43), both active low.
On П4 3.093.357 and П5 3.093.358, D1 takes all four low bits. П4 D3
uses only bits 0–2. The fourth bit is still present on other inputs,
including the П6 page mux when select 7 is active. That path requires
ПВ (00–1F), disabled here. The other group decoders on П5 are also
disabled. The model tests these enables before ignoring bit 3.

| Byte | Mate | Decoder output asserted low | Downstream evidence and remaining limit |
|---|---|---|---|
| 2A, 2B | none | П4 D1 (+4) and П5 D1 (+30), outputs 10 and 11 respectively | Separate outputs without visible outgoing wires. Neither activates D5 branch tests or the exchange, poll or device call terms. |
| 32, 3A | each other | П4 D3 (+25) pin 11 | No visible outgoing wire on either drawing. |
| 34, 3C | each other | П4 D3 pin 7 | No visible outgoing wire on either drawing. |
| 33 | 3B ВВ | П4 D3 pin 12 | D27 AP load, D32 return count and stack down, П6 D27/D33 stack select 1, D18–21 saved address, D16.1 restored УСП. |
| 37 | 3F УСМ | П4 D3 pin 4 | D7 and D6 qualify the РгСМ source and active-low РгСО load at I.t2. Test observes page write and cleared accumulator. |
| 38 | 30 ПК | П4 D3 pin 9 | Net 227 to П3, D27 AP path, П6 select 0. The M2 save and reload sequence follows the [dispatch trial](circuit-boot.md). |
| 39 | 31 УСП | П4 D3 pin 10 | I.t2 bank strobe. The [existing 32 BANK/CALL/RET sequences](flags.md#decoder-and-flag-matrix) also test the following call and return. |
| 3D | 35 ЦСЛ | П4 D3 pin 6 | Arithmetic group on П5 D14.1. The experimental decimal engine uses addition. |
| 3E | 36 ЦВЧ | П4 D3 pin 5 | Same group. Probe selects subtraction from pin 5 instead of testing the complete opcode for 36. |

П4 X7:23 and X7:30 reach П5 X9:24 and X9:29. D14.1 drives
П3 3.093.356 net 231. Net 105 comes from the П4 D12 cycle decision.
On П3 the D7 phase counter clocks D30/D31 through the D23/D24 terms.
The independent SystemVerilog projection runs with net 234 tied each
way. It checks all four W1/W2 combinations, the selected raw decoder
lines, 105/227/231, cycle phases, branch and AP terms, page and bank
strobes, decimal selects, direct bus drivers and group enables.
The underlying П6 pulse and mux model follows drawing (1). The (2)
scan serves as a wiring cross-check. Neither variant supplies a complete
independent gate-level CPU. Untraced strobes, asynchronous transitions,
bus conflicts outside the selected terms and delays remain open.

### Results and exceptions

- The six unresolved bytes show only the common I.t1 count term
  (П4 D25 through D23) among the selected effects. No second increment
  through D23/D22 appeared. The free-running counter returns to phase
  zero after 24 half cycles with either level on 234. This suggests a
  one-byte advance over two periods. It does **not** establish a NOP.
  The strict C probe captures the byte, then stops before committing
  the unsupported bus transition. The HDL projection is a separate
  experiment beyond that stop.
- RET, PAGE and BANK return to the initial timing state in 12 half
  cycles and DISPATCH in 36. The raw decimal path returns after 48
  half cycles with 234 low. With 234 high it has no return within 96.
  Neither constant level models the actual correction feedback. The
  C decimal trial holds timing during digit transactions and has its
  own edge count. Agreement on decimal results leaves timing open.
- DISPATCH uses the target slot at PC + 2 + ACC within the current
  page. ACC=FE reads the opcode itself. In both PC halves the tentative
  38 selects low byte 38 and the documented 30 selects 30. Only this
  predicted AP difference is allowed after the lookup. Substituting
  opcode bytes in a ROM can therefore change its behavior.

## Firmware and historical search

The original catalog traces record no instruction fetch of any of the
twelve values. The [bounded keyboard programs](#firmware-witnesses)
now reach some of them as the next PC. Among known П7 bytes in the
catalog analysis, 450 match, with 251 observed operands,
111 lookup sites and 88 unobserved. The trainer has 573 matches, 209
operands, 94 lookup sites and 270 unobserved. Counts describe distinct
locations. The six reconstructed matches at 20C5, 2256, 2260, 2267,
23E6 and 23EA are all observed operands. The 57 missing positions
remain unknown. No change to П7 follows from this search.

The static walk starts at power, Reset and observed instruction starts
with both possible banks. It follows both branch outcomes, assumes calls
may return, follows only observed indexed targets and stops at known
data, holes and unlisted bytes. Its possible PCs are leads only.
П7 3308 and 3318 follow 30 and look like dispatch page bytes. 1A4A
follows 05 and could be a call operand. Trainer 0E83 and 0E84 are inside
the digit sequence 30–39. These examples show why speculative paths
cannot establish execution. Full lists are in the report.

The pinned logic manual and OCR searches of 3.050.187 ТО and the 97
scans of 1.320.118 Д15 turned up no explicit assignment of these values
to diagnostic or reserved operations. The latter is a collection of
test programs. OCR can miss labels and image-only sections. Nothing
here establishes design intent or excludes use by other software.

## Reproduce

After `make sources`, run

```sh
make undocumented
make undocumented OPCODE=3e
make undocumented-hdl
make undocumented-report RESTORED=1
```

Only the report needs the [restored catalog inputs](../README.md#native-firmware-research).
The CPU accuracy report includes it automatically. Results go under
build/undocumented. Each lowercase hex log contains the representative
trial, starting at 12FF with ACC=01. T records give edge, zero-based
period and phase, bus before and after the tick, event mask, ACC,
W1/W2 (1 low, 2 high), SP, bank, RAM page, raw M2/F, RAM address and
data, write flag and decimal phase. Read RAM data only on answer.
S gives guarded stops. C gives trial, retirement, stop and self-read
counts. The Markdown and JSON summaries use one-based periods and
phases. The two TSVs mark validity (1 retained, 2 reconstructed),
observed role bits (1 opcode, 2 operand, 4 lookup) and static candidates.

Valid aliases run through both default engines for one instruction.
The probe compares retirement registers, defined flags, decimal RAM
transactions and the next PC. A separate raw decoder trial bypasses
the preflight guard for negative controls. The 512 deterministic cases per
byte cover every accumulator
value in both PC halves, page wrap, flag pairs, stack positions, both
banks, valid packed digits from a seeded generator and all decimal
controls. Each mate runs through its own edge model with the ordinary
decoder guard. Compare state after every edge, excluding the opcode
latch, probe switch and documented self-read exception. Fail on
divergence, unexpected I/O or a 256-edge budget. Additional checks
exercise two nested returns across SP wrap, an unwritten stack slot,
absent dispatch operand and slot, and invalid decimal input for both
operations. Shared model code limits the independence of these pairs.
The separate HDL checks the control subset described above.

## Sequence experiments

Run from the research root with Icarus Verilog and Yosys on PATH.

```sh
make undocumented-deep
make undocumented-deep OPCODE=2a
make undocumented-sequences
make undocumented-formal
```

The first command includes the guarded trials. The second filters the
sequences and guarded C runs. SAT still covers all twelve. The full
`undocumented-report` adds both firmware walks to the browser evidence.
See [deep-pins.csv](deep-pins.csv) for the selected fan-out and
[signals.csv](signals.csv) for backplane endpoints. A plus joins drawing
variants, a dot names a section or D1 output, and a colon identifies a pin.
“Open” records the limit of visible wiring. П11 replies are a boundary
model. No new physical measurement is available.

**Supported by the models.** For each byte, run 244 listed predecessors,
244 listed successors and one repeated probe. End each case with 20.
The C harness installs synthetic ROM windows at retirement boundaries,
keeps both machines running and compares their state at every tick.
It excludes the experimental switches and separately checks the captured
byte at retirement. Checks cover register masks, the whole stack, RAM,
request and command lines, and access ordering. Hold ROM, RAM and device
replies for two ticks when requested. A keyboard request is seeded on odd
neighbors. This checks pending state only. It cannot measure IRQ latency.
Initial ACC is the low three neighbor bits except for K stores, which
start at 45. RAM bytes 08–17 contain 40. An extra run with 58 and
ACC=10 stores 0F at address zero. Both 35/3D and 36/3E then stop at
the first invalid destination digit.

**Results.** 5,868 pairs completed, covering 452,744 C progress ticks,
77,496 held ticks and 21,120 RAM calls per side. The HDL repeats the
instruction order with free-running clocks and checks the projected
signals on every half cycle. It also checks the C period and phase
stream during the nondecimal probes. HDL has no full register file,
device latency or instruction data path here. For decimal it uses the
actual entering offset and checks the separate recurrence below.
The SAT miter compares selected decoder, mux, driver, control and
latch outputs for arbitrary flags and phase inputs. Simultaneous
set/reset is excluded from latch equality. Four-state simulation checks
that conflict, unknown carry, and X/Z on the fourth bit. It preserves
ambiguity between the D1 outputs for 2A and 2B.

**Probable, still guarded.** The opt-in `probe_common` assumes no
untraced load on the six open outputs. Each is paired with another
open output. Each independently has exactly one count, preserves ACC,
W1/W2, stack and memory and returns after 24 half cycles. Common clocks
clear W0, restore the ROM request, release the РгСО gate and leave
ТгР high. This differs from simply skipping a byte. A strict raw probe
still stops on missing bus evidence. The six other bytes retain their
listed control mates, subject to the 38 self-read exception above.

**Distinguishing experiments.** At 31FF, ACC=07, W1=W2 high, inject
one change after the unresolved probe at a time. With 20 as consumer,
an extra count changes the next PC from 3102 to 3103. With 23 21, an
ACC clear changes 28 to 21. With 2D 21 or 2E 21, flipping the selected
flag changes 3121 to 3102. Changing RAM[21] to 01 changes the result of
24 21 from 07 to 08. Extra I/O and dropped keyboard requests are visible
at the boundary. These mutations contradict the common-clock model.
Hardware could distinguish the hypotheses by recording those consumers
alongside X8:34, X7:35 and the П2 call and write lines. Also compare
D16.1 and the return stack across 31/39 and 3B/33, X7:41 for 3F/37
and both ROM reads for 30/38. No alias is physically confirmed.

The files under `build/undocumented` include `sequence.vec`, `sat.log`,
`sequences.json` and one `.edges` trace per tested byte. The trace starts
at 31FF. Columns give tick, zero-based period and phase, PC, ACC, W1/W2,
ROM request, SP, УСП and event mask in hex. The trailing 20 and changes
injected in separate trials are excluded from this trace.

## Cycle latch

On both 3.093.358 drawings П5 D26.2 pin 6 feeds D23.3 pin 10 and
X10:34. D23.3 pin 8 returns to D26.2 pin 5. The 5.282.351 interconnect
takes ТгЦ to П3 X6:34, distinct from the W clock at П4 X8:34.
3.030.002 ТО, printed p. 16, table 3 row 2 gives the arithmetic set
term at III.t3. The manual's D24 designation differs from the drawing.
Page 11 describes IV returning to II while ТгЦ is set.

The trial clears at I.t1, sets via D14.4, and clears via D26.1 on
IV.t2 with assumed positive carry on 225. This leaves 8 minus offset
passes through II–IV. For offsets 0 through 7 the ideal durations are
300, 264, 228, 192, 156, 120, 84 and 48 half cycles. SAT unrolls
the П3 JK network and latch for 25 periods and checks the first return
for every offset. This supplements the tied-low and tied-high runs.
The C decimal service engine still schedules transactions separately.
Measure 225 and 234 through IV.t2 during a delayed RAM answer to
resolve the physical timing and priority.

## Firmware witnesses

The [pointer-three programs](../firmware/trainer-position.md#where-both-models-stop)
now give a way to reach the guard from power on without changing the
ROM or inserting an instruction. In both precisions the circuit and
interpreter stop with the same next address, byte and last retirement.

| Program | Last retired PC | Next fetch | Existing use of that byte |
|---|---|---|---|
| place-c0, place-c5 | $2929 | $292A = $2B | Directory entry for class F |
| place-c3 | $3816 | $3825 = $34 | ADDI operand |
| place-c6 | $3816 | $3823 = $2A | CALL operand |
| place-c7 | $3816 | $38F6 = $32 | ADDI operand |

These are reachable decoder inputs. They give no evidence for the
result **after** the fetch. In particular, treating the unconnected
output as a no-op would introduce an unmeasured continuation.
In [the scanned table](logic-unit.md#table-12-and-the-measured-workloads)
on printed p. 44, $29 and $2C…$2F leave a gap at $2A…$2B. The
entries $30, $31, $35 and $36 leave $32 and $34 unassigned.
Keep the offset or operand in the source until an operation is established.
Use `python3 -m tools.trainer_position` for the paired fetch boundaries.

### Earlier static searches

The loose walk allows both banks at executed addresses and assumes calls
return. The second walk starts at 0000 and 0100, tracks УСП, wraps AP
within a page, follows both branch outcomes, and propagates returns only
from reachable ВВ within the corresponding callee and depth. It stops
before overwriting the 16-entry ring. Both use observed dispatch edges,
respect known operand-only and lookup-only locations and stop at holes.

None of the 15 loose candidates in that workload survives the second walk. П7 stops at
22F1, 22FF and 23C5 on speculative paths. The walks cut calls at 292
distinct П7 sites and 55 trainer sites at the depth limit. Unknown
dispatch slots and missing bytes preclude a proof of unreachability.
The JSON gives path suffixes as PC/bank=byte, raw context centered on
the candidate and same-page dispatch offsets that could select it.
For example, П7 3308 and 3318 follow 30 and fit page operands, 1A4A
fits a call operand, and trainer 0E83–0E84 sit in a digit string.
These interpretations are speculative. The local Д15 diagnostic OCR
search yielded no explicit test specifying these opcodes. OCR gaps
and coverage of peripheral tests limit that negative result.
