# How much does П7 behavior constrain the reconstruction?

Observed behavior constrains most reconstructed bits, but not all of
them, and it cannot show that a byte is original. This audit changes one
reconstructed bit at a time and measures the effect on the current model.
The [source evidence](p7.md) separately describes the two faulty
acquisitions. No experiment writes an archived image, the playable ROM
or the 57 guarded holes.

The [two-byte output search](literature-deep.md) at $20E8–20E9 uses
private overlays outside this audit.

## Results

The 73 П7 museum sessions plus compatibility, media, numerical, startup
and command probes give 302 input configurations. They reach 453 of
455 reconstructed bytes. A separate one-instruction fixture starts at
21F8 with zeroed data and flags. It tests the jump and its operand, the
two remaining locations. Normal executions call 016B at 21F6. None of
the observed continuations reached 21F8. Power and Reset use 0000 and
0100 respectively with zero-filled RAM. The Reset test is a cold entry,
not a warm restart.

| First applicable outcome across evaluated workloads | Bits |
|---|---:|
| Display, print, keyboard boundary or tape changed | 2,581 |
| New or different guard stop | 527 |
| Inconclusive within budget | 196 |
| Timing difference without one of the above | 129 |
| Other internal difference | 95 |
| No fast-state difference observed | 112 |
| Total | 3,640 |

Reset comparisons start with the same $FF completion of the unknown
address latch in both models. The first addressed instruction writes
it before use. The audit checks the unmodified Reset trace separately.

Replacing the byte at 21F0 with BW2 ($2E) changes only the timing of
manual-calls under [logical carry](w2.md). The reconstructed byte remains
in use.

The synthetic fixture contributes 15 internal changes and one guard.
Timing measures step counts and polls at comparable events. It does
not measure wall time or establish physical instruction duration.
The runner compares ordered display and printer bytes, so a change
could be overwritten before the visitor sees the next screen. Error
messages and the existing F03 stop at 22FF are legitimate baseline
results. A changed failure does not establish a correction.

### Alternatives and stronger observations

The 112 bits occur at 78 addresses. Testing all 255 other values there
gives 19,890 substitutions including the original flips. **359** preserve
the compared fast state across the inputs that read them. At 225A
the immediate operand of ANDI is 02. Another 63 masks pass these
inputs. Additional values in the register feeding the AND would
discriminate among them.

Within each assembly fragment, keep instruction lengths and combine
the first passing substitutions at each distinct pair of source
instructions. All 58 tested pairs also pass. This is a bounded search
for sequence alternatives. Other instruction orders, rewrites and
larger combinations remain unexplored.

For each alternative use the shortest supported workload that exercises
its sites, starting both cores from scratch. For the pairs at 20EF/20F2 and
23D4/23D7 the two sites require separate workloads. **Both models agree on
all 417 alternatives** in these selected runs. Their detailed records
include RAM addresses, access masks, defined flags, registers and
ordered device events. Comparing with the original execution gives
a different result for 30 single replacements and 25 pairs. Among
the initial 112 flips, 14 have such a trace difference.

For example, changing 206B from F5 to D5 writes 01 at 001D in probe-080
with mask 0F in place of FF. The resulting RAM byte agrees. At 214F
changing ADDI to XORI preserves both W2 and this trace on the
chosen input. The [comparison](circuit-boot.md) includes every logical
carry after the first flag write.

### Where the models disagree

The 207 additional comparisons select a representative of each observed
failure class per fragment, preferring short supported replays. 200
match and seven diverge. Both engines use the same [logical
drive](cassette.md) and compare its position, transfer state, partial writes
and recorded bytes. The comparisons stop at the recorded failure plus a
short margin or an earlier guard. A matching budget stop only verifies the
bounded prefix.

| Mutated location | Replacement | Input | First discrepancy |
|---|---|---|---|
| 2140 | 30 | manual-input | Dispatch outside the 14-bit image in the functional model |
| 214D | 15 | probe-228 | Edge decimal guard at 1125 |
| 21F8 | 2E | synthetic | Edge branch needs a known flag |
| 226C | 30 | probe-114 | Functional dispatch to C211, edge reaches 0212 |
| 22C7 | 35 | manual-editor | Edge decimal guard at 22C7 |
| 22F9 | 1B | manual-editor | Edge decimal guard at 1125 |
| 23F9 | 30 | probe-255 | Functional dispatch to 5F89 |

These deliberately corrupted programs expose differences in handling
invalid data and incomplete inputs. Keep both behaviors visible until
the corresponding hardware assumptions can be checked.

### Trainer comparison

Scan consecutive observed instruction starts in each image in windows
of 5–16 instructions with at least three distinct tokens. Stop at
page boundaries, unconditional jumps, dispatch and returns. Preserve
opcode and literal identity, normalizing call and branch target reuse.
No matching window overlapped a reconstructed byte with these constraints.
Relaxing operand identity to register families and operand reuse yielded
one five-instruction parallel in the fragment beginning at 216A.

| П7 at 2175 | П10 + П9 at 2681 |
|---|---|
| ADD [$5C] | ADD [$4A] |
| SUB B0 | SUB B0 |
| XORI $00 | XORI $00 |
| BNW1 $2184 | BNW1 $269C |
| CALL13 $02E4 | CALL13 $000A |

This is a candidate idiom. Four of nine bytes differ. Consecutive
observed starts need not have run consecutively in a single session.
The trainer provides no replacement bytes.

## Reproduction

Prepare the [restored inputs](../README.md#native-firmware-research)
and run from the research root.

```sh
make p7-audit ADDRESS=216A BIT=3 RESTORED=1
make p7-audit-report AUDIT_JOBS=6 RESTORED=1
```

The first command checks a single bit and uses a separate cache. The
second runs every stage. `make p7-audit-export RESTORED=1` with
`WASI_CC` set also writes the DAC copy.

Tests capture actual keyboard streams, ADC samples and
tape inputs. Baseline display, paper and successful tape outputs are
checked against the native terminal. Mutations branch from a complete
in-process checkpoint just before the affected fetch, operand or lookup.
Rejoin only after full state equality, keeping mutations active
on later reads. A second unmutated pass checks replay and 207 selected
cold replays verify the resulting event, guard, timing and budget flags.

Cases that never access the site are skipped. A single flip stops at the
first visible difference or guard, an alternative at the first state
difference. A workload stalled 200,000 steps beyond its next expected
event is inconclusive. Other workloads can still establish a visible
difference or guard. The selected witness is the first in schedule order
in the highest priority category, not a globally minimal program. Its
contact counts give the prefix needed to reach the divergence and stop.
Delete `build/p7/audit` for a fresh run.

### Reading the evidence

- `map.csv` covers all 16,384 addresses. See [A6 fields](p7.md#bit-evidence).
  The roles column combines 1 for opcode, 2 for operand and 4 for lookup.
  Other effect columns are hexadecimal masks with D0 least significant.
  They can overlap. Untested covers all bytes outside the natural sweep.
  Synthetic marks the separate fixture. Trace flags changes found in
  the more detailed replay of a fast survivor.
- `p7-audit.json` contains per-bit witnesses, input configurations and
  contacts, matched windows, alternatives and all circuit comparisons.
  Configuration order is RAM KiB, rally pacing, printer, ADC (0 off,
  1 demo, 2 samples), tape and entry PC. Read addresses as decimal
  numbers in records and hex in map keys. The first file at reader
  offset i equals cut[i & ~64]. Ignore ROM filler where valid is zero.
- In witnesses, changed is the first divergent step. Delta bits 0–5
  flag PC, ACC, W, stack, address and RAM. Events 000–0FF indicate
  display, 100–1FF paper, 200–201 keyboard, 300 plus the functional
  result a guard, 400 a missed stop and 501 the synthetic boundary.
  The original and mutated PC and ACC appear side by side. Trace
  records r/w give instruction number, address, data and mask.

## Whole-byte search

`make p7-confidence-report` tests every other byte at every reconstructed
address, including changes that require several bits to flip. Start with
`make p7-confidence-smoke` for the ANDI control at $225A. To focus on one
site use `make p7-confidence-search ADDRESS=225A`. Set `CONFIDENCE_BUDGET`
to sample that many readers per site and pool the selected workloads.
Zero selects all readers. Use `CONFIDENCE_SEED` to reproduce a sample
and `AUDIT_JOBS` to bound parallelism.

Open `build/p7/confidence/full/report.md` and the adjacent JSON report.
The address map separates retained bytes, substitutions and missing data.
The readers field distinguishes instruction, operand and lookup use.
Keep `trials.json` for the first observed distinction behind each
exclusion.

“Unique under sampled-state checks” means all other single-byte values
were distinguished on this corpus. No instruction-sequence uniqueness
or historical authenticity follows. A budget stop is inconclusive.
Survivors receive a separate short supported circuit replay. A trace
difference from the original can remain even when both engines agree
with one another on the modified program.

The synthetic control at $21F8 starts without a real caller. Substituting
$2C can pass the native check while the circuit stops on an unknown
branch condition. Substituting $00 changes the first checkpoint digest
between engines. These are deliberately modified inputs. Keep the
disagreements in the report and compare [question E23](open-questions.md)
before drawing conclusions about a stock return.
