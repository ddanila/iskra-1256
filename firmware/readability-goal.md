# Goal for firmware readability

A reader new to the Iskra-1256 should be able to follow a command from
keyboard input to its result, explain the algorithm, and identify where to
change it without having to reconstruct the meaning of each instruction.
This goal covers [П7](standard.asm), the [П10 + П9 trainer](trainer.asm)
and the [DAC firmware explorer](https://ddanila.github.io/dac/iskra-1256.html#machine-code).

## First priority — complete the П10 + П9 trainer

Apply the [full checklist](#readability-checklist) to the shared ALGOL 60
and FORTRAN IV firmware first. Both 8 KiB ROMs are present in full.
The [archived r3 and r4 reads](https://github.com/radioegor146/iskra-1256/tree/64263032c38410bc8ebd4e150c11459c2753809b/p-rom-dumper-firmware/software/dumps)
agree byte for byte for each ROM. This lets us investigate every address
without filling gaps. П7 remains in scope and is the next priority.
Keep cross-ROM comparisons and DAC synchronized throughout.

### Trainer baseline

The [verified checkpoint](#verified-checkpoint) covers 636 trainer sessions.
Addresses below are offsets in the combined image. Instruction coverage
counts distinct retired starts divided by declared starts. Byte coverage
counts each address once across instruction, operand and table reads.

| Evidence | П10 ($0000–$1FFF) | П9 ($2000–$3FFF) | Combined |
|---|---:|---:|---:|
| Retired / declared instruction starts | 2,865 / 2,961 | 4,080 / 4,250 | 6,945 / 7,211 |
| Instruction coverage | 96.76% | 96.00% | 96.31% |
| Declared starts never executed | 96 | 170 | 266 |
| Byte coverage | 91.87% | 91.88% | 91.88% |
| Unclassified bytes | 390 | 338 | 728 |
| Conditional sites never visited | 7 | 15 | 22 |
| Visited decisions missing a distinct second successor | 52 | 97 | 149 |
| Names flagged for review | 59 | 140 | 199 |
| Handwritten routine contracts | 77 | 217 | 294 |

### What remains for the trainer

1. Follow one program in each language from keyboard input through
   translation, execution and display. Start with the [9+3 walkthrough](walkthroughs.md).
   Trace calls across the bank boundary and explain where the two languages
   share routines or supply different inputs. Review the flagged names in
   context and document complete routines through their exits.
2. Account for every unclassified byte and unexecuted start. Use the
   [audit candidates](../docs/firmware-audit.md#trainer-entries-still-awaiting-execution)
   to design inputs. For each missing branch outcome, record a replay or
   demonstrate from the callers and flag writers why it cannot occur.
   Keep unsupported interpretations open.
3. Explain how the translator chooses integer conversion modes across
   callers. The [conversion replays](alternate-paths.md#integer-assignment)
   establish both uses of $0950 and reproduce the unexpected ENTIER
   result through all 255 products. Compare scalar and indexed destinations
   before generalizing the observed behavior.

Use the existing manuals, public archives and reproducible emulator runs
without making progress depend on access to physical hardware. Keep the
trainer milestone open while any routine, byte role or branch outcome
remains unexplained. A high coverage percentage alone cannot establish
that a reader can predict the behavior.

## Progress across both images

See [reading paths](reading-paths.md) for the checked examples and evidence
limits. The current naming reports flag 297 П7 and 199 trainer labels.
The reader covers 1,810 and 1,533 named code entries through their first
transfer. Those summaries and the 285 and 294 handwritten contracts cover
different scopes. Full routine semantics remain open where a caller,
exit or data interpretation is unresolved.

## Verified checkpoint

[The assembly and replay inputs](https://github.com/ddanila/iskra-1256/commit/2b96e21)
and [the DAC explorer](https://github.com/ddanila/dac/commit/c60c382)
share the same source revision. The following counts are reproducible
with `make firmware-reader RESTORED=1`.

| Evidence | П7 | Trainer |
|---|---:|---:|
| Declared instruction starts in source and stock listing | 8,828 | 7,211 |
| Distinct instructions retired in the audit | 7,964 | 6,945 |
| Retired starts still represented as raw bytes | 0 | 0 |
| Conditional sites with recorded flag writers | 729 | 692 |
| Conditional sites with no recorded visit | 67 | 22 |
| Visited decisions missing a distinct second successor | 201 | 149 |
| Entries with a recorded example through return | 812 | 531 |
| Unclassified bytes | 790 | 728 |

The 46 step recordings check 7,378,142 instructions. The larger audit has
886 sessions. Its reach extends beyond those step recordings. See
[interpreter decisions](decisions.md) for predictions on 14 busy sites.
The [cassette example](reading-paths.md#follow-a-cassette-field-in-both-directions)
shows why the corpus matters. One additional regression exposed 44
instructions that previously appeared as data.

The [negative ENTIER and short cassette cases](alternate-paths.md)
establish both roles of trainer $0808 and 11 more П7 instructions. The
audit rejects unclassified directives at observed table locations and
stale question marks on executed instructions.

Three disputed targets remain, all in П7. $22F1 and $23C5 lie in
missing bytes. $23CD is an operand with no observed instruction entry.
See [questions 88–90 and 104–107](../docs/open-questions.md). The archive comparison and the
manual specify behavior and provenance. Neither provides missing opcodes.
The remaining work also includes higher-level contracts and the unobserved
decisions above.

## Start with names and routine contracts

At [revision 4e25ef7](https://github.com/ddanila/iskra-1256/commit/4e25ef7),
the naming review flagged 308 П7 names and 206 trainer names for inspection.
These are review hints. A hardware-level name can be the clearest description
when a register serves different purposes in different callers.

Use the per-image `build/semantic/<image>/naming.csv` from
`make firmware-report RESTORED=1`. Start with frequently called routines.
Trace their callers and returning examples, then review one complete path at
a time. The [9+3 walkthrough](walkthroughs.md) gives a starting path in both
images.

## Readability checklist

- [ ] **Semantic names.** Name each routine, branch target and helper for its
  purpose where evidence permits. For a worked example, see the review of
  `stage_variable_index` at П7 $223F (formerly `load_bd_into_b4`).
  Preserve the ban on autogenerated placeholders.
- [ ] **Routine contracts.** Explain each routine’s purpose, inputs, outputs,
  clobbered registers, flags, page and bank assumptions, memory writes and
  device effects. Describe alternate entries and shared returns where their
  contracts differ.
- [ ] **Contextual aliases.** Give registers and RAM offsets names such as
  `digit_count` or `source_cursor` within the scope where that meaning holds.
  Document when the same storage changes roles.
- [ ] **Conditions and constants.** Explain what each conditional branch tests
  and what each outcome means. Identify the operation that produced the flag
  when it is easy to miss. Name or explain significant masks, biases, limits
  and device codes.
- [ ] **Structured tables.** Document record layouts, index calculations,
  lengths, terminators and readers. Express verified grammar records,
  dispatch targets, packed numbers and character sequences in the assembly.
  Preserve overlapping uses and identify unclassified ranges.
- [ ] **Algorithm commentary.** Explain why the arithmetic, carry handling,
  pointer adjustments and loop termination work. Include a worked example
  for non-obvious transformations.
- [ ] **Cross-ROM correspondence.** Link equivalent П7 and trainer routines
  in both directions. Explain differences in representation, control flow
  and behavior, and mark tentative matches.
- [ ] **Pseudocode.** Pair complex routines with structured pseudocode tied
  to source labels. Preserve relevant machine details such as wraparound,
  flag effects and bank selection. Check the pseudocode against recorded runs.
- [x] **DAC navigation.** Let readers follow callers, callees and branch
  destinations, inspect contextual register meanings and move between
  pseudocode, assembly and replay evidence for the same operation.
  The [browser checks](https://github.com/ddanila/dac/blob/c60c382/tests/deployment-smoke.spec.js)
  exercise both condition writers, contextual aliases, cross-ROM links,
  a shared return, unobserved decisions and the cassette round trip.

## Evidence and completion

Keep observations separate from interpretation. Support each interpretation
with a source reference, trace, reproducible input or documented comparison.
If a purpose remains uncertain, state what is known, record the unknown in
[open questions](../docs/open-questions.md) and identify the next experiment.

For each reviewed path, verify that a reader can predict the result and
side effects from the contract, follow both outcomes of each decision or
identify the unobserved one, and reproduce the supporting example.

Preserve ROM bytes, provenance and instruction boundaries during readability
edits. Every observed instruction must appear as an instruction in the
sources and stock listings, including when its operand doubles as table data.
Follow the [firmware audit](../docs/firmware-audit.md) for new discoveries.
Replay retained inputs on the circuit model before revising the assembly.
Run `make test` and the relevant firmware checks. Keep DAC coverage maps,
source links and replayable examples synchronized with verified findings.
