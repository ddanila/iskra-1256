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

For the workload at [the verified checkpoint](#verified-checkpoint),
addresses below are offsets in the combined image. Instruction coverage
counts distinct retired starts divided by declared starts. Byte coverage
counts each address once across instruction, operand and table reads.

| Evidence | П10 ($0000–$1FFF) | П9 ($2000–$3FFF) | Combined |
|---|---:|---:|---:|
| Retired / declared instruction starts | 3,004 / 3,010 | 4,304 / 4,319 | 7,308 / 7,329 |
| Instruction coverage | 99.80% | 99.65% | 99.71% |
| Declared starts never executed | 6 | 15 | 21 |
| Byte coverage | 95.72% | 97.51% | 96.61% |
| Unclassified bytes | 225 | 153 | 378 |
| Conditional sites never visited | 0 | 2 | 2 |
| Visited decisions missing a distinct second successor | 20 | 28 | 48 |
| Names flagged for review | 54 | 90 | 144 |
| Handwritten routine contracts | 105 | 303 | 408 |

### What remains for the trainer

1. Follow one program in each language from keyboard input through
   translation, execution and display. Start with the [9+3 walkthrough](walkthroughs.md).
   Trace calls across the bank boundary and explain where the two languages
   share routines or supply different inputs. Review the flagged names in
   context and document complete routines through their exits.
2. Account for every unclassified byte and unexecuted start. Use the
   [byte audit](../docs/firmware-audit.md#source-decisions) to design
   inputs. For each missing branch outcome, record a replay or
   demonstrate from the callers and flag writers why it cannot occur.
   Keep unsupported interpretations open.
3. Follow the [procedure arguments and results](trainer-arguments.md)
   through nested calls. The named VALUE argument bypasses $3F9B, while
   an INTEGER procedure result reaches mode two and retains 2.5. Trace
   the caller's next read after an out-of-range assignment. Check the
   remaining [scale limits](trainer-scales.md) and unobserved table slots.
   Keep the [ENTIER example](alternate-paths.md) as a check on all 255
   products through the separate mode-zero path.

Use the existing manuals, public archives and reproducible emulator runs
without making progress depend on access to physical hardware. Keep the
trainer milestone open while any routine, byte role or branch outcome
remains unexplained. A high coverage percentage alone cannot establish
that a reader can predict the behavior.

## Progress across both images

See [reading paths](reading-paths.md) for the checked examples and evidence
limits. The [generated report](../tools/readability.py) distinguishes
named entries through their first transfer from handwritten contracts.
The latter describe the routine as a whole. Separate entry notes describe
alternate entries outside the catalog routine records. Full routine semantics remain
open where a caller, exit or data interpretation is unresolved.

## Verified checkpoint

[The assembly and replay inputs](https://github.com/ddanila/iskra-1256/commit/056332e)
and [the DAC explorer](https://github.com/ddanila/dac/commit/c786595)
share the same source revision. At that revision, reproduce the tables
with `make firmware-reader RESTORED=1`. Run `python3 -m tools.readability --check`
to check the report against the generated reader and audit.

| Evidence | П7 | Trainer |
|---|---:|---:|
| Declared instruction starts in source and stock listing | 8,828 | 7,329 |
| Distinct instructions retired in the audit | 7,964 | 7,308 |
| Retired starts still represented as raw bytes | 0 | 0 |
| Conditional sites with recorded flag writers | 729 | 718 |
| Conditional sites with no recorded visit | 67 | 2 |
| Visited decisions missing a distinct second successor | 201 | 48 |
| Entries with a recorded example through return | 820 | 861 |
| Unclassified bytes | 790 | 378 |

Step recordings cover a subset of the full audit. See
[interpreter decisions](decisions.md) for checked predictions.
The [cassette example](reading-paths.md#follow-a-cassette-field-in-both-directions)
shows why the corpus matters. One additional regression exposed 44
instructions that previously appeared as data.

[Following a declaration](trainer-declarations.md) shows why the
asterisk in a FORTRAN initializer can run the store more than once.
All 32 listing lengths and 16
character entries have reads. A [SWITCH comparison](trainer-transfers.md#how-a-jump-changes-the-next-listing)
explains a changed listing after a jump into a loop.

The [capacity comparisons](capacity.md) show which writes precede a
collision. Twelve trainer programs add 12 instruction starts and six
second outcomes. Three П7 prompts explain the 21-byte repetition that
turns six letters into 180 writes. The assembly now holds the routine
contracts that the reader previously supplied separately.

[Following a jump](trainer-transfers.md) covers 50 more trainer inputs.
They reach 34 additional instruction starts. The step recordings link
grammar calls to their targets and show how the same name can be legal
in a SWITCH and rejected in a direct GO TO. Two bounded comparisons
check a repeating link scan and stay outside the session count.

[Reconstructing a listing](trainer-editor.md) follows the name map in
both directions. The editor examples account for 45 additional retired
starts. Forty appeared as raw bytes in the previous source. The character
and length tables have checked index bounds even for slots without reads.

The [COMMON comparisons](trainer-storage.md) explain a collision between
an array element and another variable. The [Reset recordings](../docs/firmware-audit.md#keyboard-reset-after-a-run)
reach $0100 through the modeled keyboard switch after a cold start.
All eight entry candidates from the original trainer comparison have
witnesses. The unvisited starts above still need separate explanations.

The [argument and result recordings](trainer-arguments.md) include a
successful FORTRAN array call and a shorter array that restarts RUN.
The [digit conversions](trainer-scales.md) have a separate directed
test for all two-digit inputs in both images. That test cannot promote
an unobserved instruction.

The [negative ENTIER and short cassette cases](alternate-paths.md)
establish both roles of trainer $0808 and 11 more П7 instructions. The
audit rejects unclassified directives at observed table locations and
stale question marks on executed instructions.

Three disputed targets remain, all in П7. $22F1 and $23C5 lie in
missing bytes. $23CD is an operand with no observed instruction entry.
See [questions 88–90 and 104–116](../docs/open-questions.md). The archive comparison and the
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
  The [browser checks](https://github.com/ddanila/dac/blob/c786595/tests/deployment-smoke.spec.js)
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
