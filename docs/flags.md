# Carry flags on the Iskra-1256

The [logic-unit manual](logic-unit.md) specifies separate carries from the
two four-bit halves of the adder. The C instruction core already implements
the documented transfer for decimal subtraction. The new tests isolate two
assumptions in the experimental **edge model**. They leave the shipping
interpreter, both firmware images and pacing unchanged.

The manual and the drawings call the two flag triggers ω1 and ω2
(omega). These notes, the assembler and both models write W1 and W2
because Verilog identifiers and typed mnemonics need ASCII.

## Binary flags and Reset

The reference is 3.030.002 ТО, appendix 1 §§1.1–1.11, printed pages
36–43, and the original [schematic scans](https://github.com/ddanila/iskra-1256-schematics/tree/40e49b3179ac1166a57a04dc1a2707f0773bb647).
The following readings use the connector levels in those scans.

* On П3 3.093.356, nets 03 and 04 carry the low and high slice outputs.
  D1.3 inverts 106. The D14.1 and D6.2 terms meet at D11.1 on the
  path to D10 pin 12. D1.1 and D3.3 feed D10 pin 2. Net 232 clocks
  both cells. The active-low set and clear inputs are 201/225 and
  233/226. The isolated model treats conflicting overrides as unknown.
* П4 3.093.357 sheet 1 has separate paths for the flag clock (D18.3)
  and accumulator (D26/D29). D5 and D19 consume the flags for a branch.
  П5 3.093.358 sheet 2 qualifies access and source selection. The
  [memory path](datapath.md#processor-side-of-the-memory-interface)
  includes D14.2 for direct addressing and D34 for the RIO consumer.
  The schematic alone has yet to establish the exact clock phase after
  the reply. The indirect pointer fetch must never clock the result flags.
* The candidate settled equation outside IV.t2 is
  `W1 = (AVDC & EQ) | (!AVDC & qualify & C4_n)`, `W2 = C8_n`.
  Carry pins refer to the raw complemented datapath. The C and HDL
  experiments vary low carry qualification and the post-read clock
  separately. Unknown inputs retain their masks. The two switches are
  off by default. The older isolated f0 experiment remains available.

| Trial | П7 power W1 differences | W2 differences | Next PC at 1806 for seven seeds |
|---|---:|---:|---|
| Baseline | 653 | 321 | 1808 |
| 4, pass C4 | 235 | 321 | 1808 |
| 8, clock W after ADD from RAM | 653 | 0 | 18F7 |
| 48, both | 0 | 0 | 18F7 |

Counts refer to known flag values at instruction captures, including
repeated observations between writes. All 13 reconstructed П7 starts in
the combined trial agree through the capture at 2170. The trainer stops
at 0003 before exercising this path. Retained-only П7 stops at 216A.
These boundaries are unchanged.

For the FF seed, 1803 subtracts 1 from zero, leaving FF with W2 clear.
At 1804 adding FF from cell 66 produces FE and C8 high. Without a W
clock at the reply, W2 stays clear. The clock alone changes the 1806
branch. Seven immediate resets then reach 0168 (unmodeled D4 nibble
store), five reach 2170 and unknown RAM stops at 02CB. The AND at 02C9
now agrees on [reconstructed W2](w2.md), unspecified under §1.6.
The comparator verifies the origin of these differences and checks
branches independently. Resolving the model disagreement does not prove
the physical timing.

## Decimal arithmetic

Section 1.10 gives two distinct subtraction rules. РгО1 (08–0F) keeps
W2. РгО2 (10–17) transfers W1 into W2. The tested implementation uses
no borrow from the low digit of the final participating byte for W1,
including all incoming borrows. For example, 10 minus 01 in packed
decimal gives 09. The units borrow and the tens do not. W2 ends low
for РгО2 and high for РгО1.

Run `make decimal-rtl` to check the [transfer controller](../rtl/decimal.sv).
It holds the CPU while П2 reads the source and destination, processes
the units and tens in order and writes the result. It rejects unknown
control bytes and stops at invalid digits. The [trainer check](circuit-boot.md#trainer-through-the-keyboard)
exercises the same path from firmware. Agreement establishes transaction
behavior under the selected profile. The IV.t2 strobes remain unresolved.

The digit test uses a П3 binary slice followed by decimal correction
(+6 on overflow, −6 on borrow). Python separately calculates the decimal
residue and propagates the carry. The instruction replay also checks a
whole-number calculation, including rounding before the low digit.
Across 3,513 selected decimal instructions including directed cases, all
inputs were valid BCD. Non-BCD inputs are counted separately and excluded
from claims about the digit circuit. The exact IV.t2 sequence is open.

| Firmware | Subtract | BW2 | Repeat | Restore | Samples distinguishing W2 rules |
|---|---|---|---|---|---:|
| П7 | 1125 | 1126 | 1120 | 1128 | 69 |
| П10 + П9 | 07A1 | 07A2 | 079C | 07A4 | 4 |

For each selected state the terminal records every subsequent instruction
through RET. The two loops have identical bodies apart from branch offsets.
They count subtractions in B3, stop on a low-nibble wrap or restore the
last subtraction with decimal ADD. The replay verifies each transition,
RAM write, branch and return against the observed suffix. A second
calculation uses full-width no-borrow. In all 73 cases this alternative
repeats instead of restoring, changing both the selected decimal field and
the returned accumulator. The samples share routines and are not independent
hardware observations.

## Decoder and flag matrix

See [all twelve undocumented encodings](undocumented.md) for the downstream trials.

П6 D26 selects the 30 group. П4 D3 decodes the low three bits, ignoring
bit 3 at this stage. Pin 10 controls the УСП path for 31 and 39. In 32
directed runs covering both initial banks, both PC halves and all flag
pairs, both bytes issue one УСП pulse, preserve flags, call into the other
half and return. Neither workload uses 39. It and the other five inferred aliases
(33/3B, 37/3F, 38/30, 3D/35 and 3E/36) run by default. The assembler
keeps their inferred names behind an explicit option.

`make cpu-decode-audit` generates `build/accuracy/flag-matrix.tsv` for all
44 manual rows and `decode.json` for all twelve unlisted encodings. The
matrix separates hold, unspecified, unverified and computed values.
Subtraction no-borrow and the internal digit carry are model interpretations.
The polling and I/O entries describe the selected external signal only.

## Reproduce

Run `make cpu-flags` for the RAM matrix and binary checks. Under
`build/accuracy/`, each image has a `*-flags.json` comparison and one
CSV per trial. Each CSV records the two incoming flags, sampled carries,
outgoing flags and read source. Levels 0, 1, 2 mean unknown, low, high.

Run `make cpu-decimal` with the [native profile options](accuracy.md#reproduce)
for the full catalog. `decimal.json` identifies distinguishing samples,
`loops.json` pairs both predicted paths, and `build/isa-profile/*.loops`
contains the continuous observed suffixes. Addresses in JSON loop records
are integer reader offsets. Result strings retain leading zeros.
`make cpu-accuracy-report` runs all three checks and records the compact
trial summaries and paired loop traces with the existing measurements.

## Correction rails and the invalid-digit boundary

On П3 3.093.356 Э3, read the complemented РгСм outputs as logical
bits b0…b7. In the correction block D11.2, D16 and D22.4 detect
`L = b3 & (b2 | b1)`. The D21 chain includes a term for the low
correction crossing into the high digit. Its upper predicate is
`H = b7 & (b6 | b5 | (b4 & L))`. The output NANDs also see the
inverted D10 outputs and net 109. With that input high, the asserted
rails in the trial are `L | W1` and `H | W2`. Pulling it low forces
both. These are combinational observations under assumed input levels.

The integrated controller runs the low slice twice. For addition it
presents the carry as W1 and adds six when the low rail asserts. For
subtraction it uses the §1.10 borrow rule and adds ten modulo sixteen.
The latter selects the same digit as subtracting six. The old arithmetic
expression remains a comparison in `make decimal-exhaustive`. The П4
D3 pin 6 and pin 5 paths select addition and subtraction respectively
for 35/3D and 36/3E in this profile. Neither the order of the physical
IV.t2 strobes nor the simultaneous D10 and net 109 levels follow from
these static equations. The full-byte high rail is tested separately.

`make decimal-verify` exercises the rails, binary adder, valid digit
results and complete programs. In `build/trainer-rtl/digits.tsv` rows
with valid=0 describe the trial only. Both guarded machines inspect
the entire operand span before capture so a late invalid pair cannot
change earlier bytes. The trainer cases check the last writes, stop PC,
step and RAM. The П7 audit mutations are separate C circuit controls.
See [the A5 case](../firmware/trainer-products.md#when-the-same-call-does-not-reach-a-wait).

### Clocked decimal trial

With `DECIMAL_TIMING` and `DECIMAL` enabled, the RTL requests source
and destination bytes at II.t1 and III.t1. It samples the digits at
III.t3 and IV.t1 and requests the store at IV.t2. The source counter
supplies the trial carry on 225. Latch 234 keeps the II–IV loop active
until the terminal byte. This schedule is a hypothesis pending physical
measurements of the strobes.

`make decimal-timing-verify` checks the phase sequence, stalled transfers,
guard stops and firmware results. Each instruction takes
`12 + 36 × (8 − offset)` clock edges plus RAM service. The C reference
keeps its separate service schedule. Each RTL pass absorbs the two digit
commits into the clock sequence, adding 34 steps relative to C. The
comparator accounts for that difference at each transfer and retirement.
The SAT checks bound the handshake with zero data, arbitrary stalls and
symbolic controls. They check address order, flag values, store data
and terminal carry. A separate reachability check requires a final
second store within the bound. Period feedback is checked independently
through the longest transfer.

### Following the terminal count

The [pin table](decimal-pins.csv) follows П2 revision 1 through sheet 1
of 5.282.351. The three inverted D22 outputs feed D27.3. D20.4 inverts
its result, so low levels on all three raw outputs assert П2 223.
X4:23 leads to П5 X10:25. The label there refers to bits 5–7 of СчАО.
П5 225 qualifies the IV.t2 clear of 234, which returns to П3 on X6:34.
**П3 225 is a separate wire** from П4 X8:27 to the W1 clear input.
Likewise, the W clock at П3 232 comes from П4 X8:34.

The [independent projection](../cosim/decimal_projection.sv) preloads
the complement of the source offset and decrements it after IV. This
choice reproduces the loop length. A direct preload would assert the
detector on the first pass at offset zero instead of seven. Probe the
three D22 pins and X10:25 at those two offsets to settle the mapping.
The subtraction path is easier to distinguish in variant (2) of
3.093.357. The line from П4 D3 pin 5 branches to D7.6 pin 13. Its
inverted output on pin 12 runs up to D32.4 pin 9. D1.6 supplies II.t2
to pin 8. This gives `109 = ~(II.t2 & subtract)` via X7:10 and X5:9
for the arithmetic opcodes. Pin 6 of D3 is the adjacent addition line.
Measure П3 109 together with 232 and the M2 select to establish when
the asserted rails actually reach the adder.

Run `make decimal-timing-proof` to check the transcription's sheet
references, the NAND feedback equations, the bounded transaction order
and the phase comparison. The hashes in `build/trainer-rtl/decimal-nets.json`
identify the scans used for the manual reading. `make decimal-timing-wave`
writes `build/trainer-rtl/decimal.vcd`. Compare the raw detector, sampled
carry, 234 and W commits across a stalled store. The free clock stops
during service in this model. The drawings leave the physical delay open.

### Separating invalid-digit hypotheses

`make decimal-invalid-verify` searches with the native functional core,
then checks the same pre-capture PC, instruction count, control and
operand bytes against the circuit replay. The ordinary guard still
stops before the first store. Only the fork harness continues. One
child corrects each digit independently. The other propagates a second
wrap from correcting the low digit into the upper half of the byte.
Both keep the digit carry and the group-16 subtraction flag rule.

The shortened keyboard sequence in `build/decimal-invalid/search.json`
reaches $03EA with $20 minus $0C in the last pair. Functional division
by ten gives $08. The digit-local trial writes $1E and reaches
`!0017 STOP`. Byte correction writes $0E and reaches `!0104 ERROR`.
These different displays make the contact sequence useful for a hardware
test. Neither experimental result establishes what the original unit did.

Inspect `trials.json` in the same directory for the first differing
event, writes, flags, CRT bytes and stop reason. A budget stop means
250,000 further retirements without reaching a keyboard wait. It does
not prove a loop. `bytes.tsv` covers both operations and both incoming
carry levels. It joins each pair with the actual fast C result for
both source groups. Where the two trials disagree, the functional
result matches neither when comparing byte and flags together.
Keep these exploratory suffixes out of firmware coverage.


### What the gates establish

Run `make decimal-physical-verify`. The [gate projection](../cosim/decimal_physical.sv)
checks the decoder aliases, correction polarity and D12/D13 carry path.
It exercises D10 at a proposed flag clock edge and models feedback
through the M2 correction input. The clock edge is a trial. In particular,
feeding both forced sixes straight back as a subtraction during II.t2
would give $9A for $00 minus $00. This contradicts valid arithmetic.

Yosys proves the independent digit and chained feedback constructions
match their respective trial equations and agree on valid packed input.
The exhaustive sweep compares the trial results and flags with the
functional core. Inspect `correction.vcd`, `add-witness.json` and
`sub-witness.json` under `build/decimal-invalid/`. The witnesses distinguish
the hypotheses. They cannot select the physical feedback order.

### ENTIER after the invalid digit

`make decimal-entier-verify` searches neighboring arguments, minimizes the
contact stream while preserving the original operands and checks the
[−100.01 guard](../firmware/trainer-products.md#when-the-same-call-does-not-reach-a-wait).
Only the two experimental children continue. Each repeats its complete
native circuit state without reaching a keyboard wait. The detector
compares RAM, stack, flags, device state and poll scheduling at retirement.
Elapsed edges and the output-only CRT are excluded. Pending external
input prevents a cycle claim. The generated `build/decimal-entier/report.md`
gives the periods and the reduced contacts. The RTL checker follows both
periods in each case and compares memory at the terminal snapshot.

The first differing write to byte 1 is transient. The first different
branch follows a later write to byte 6. At $070F, adding $67 to $89
or $88 produces $F0 or $EF. Only the former sets W1. W2 stays low so
both reach $0712, where the byte-wide path skips $0714. This explains
the difference between the simulations. It leaves the original
machine's ENTIER result open.
