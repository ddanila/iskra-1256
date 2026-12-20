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

Use the [generated report](#verified-checkpoint) to compare П10 and П9.
Instruction coverage divides distinct retired starts by declared starts.
Byte coverage counts each address once across instruction, operand and
table reads. A table read can improve byte coverage without proving code.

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
3. Use the [caller’s next read](trainer-calls.md#after-error-0104)
   to check which errors resume through the execution cursor and which
   return on the hardware stack. Use [the moved block](trainer-links.md)
   and [the last displayed name](trainer-cursors.md) as controls.
   Compare the [ordinary field return](trainer-waits.md#interrupt-a-number)
   with the [return through $2296](trainer-waits.md#how-tape-reaches-2296).
   Preserve the distinction between an intact medium and a payload fault.
4. Check the [scale limits](trainer-scales.md) and unobserved
   table slots. Trace [two routes to 0114](trainer-bounds.md) to
   the same error code in different columns. Compare the [wide fields](trainer-format.md#why-f-can-print-an-exponent)
   that send 95 and 96 to the packer. Follow a [zero digit count](trainer-format.md#when-the-width-wraps)
   through the last read at $88 and the next DISPLAY.
   Compare the [two exits from division](trainer-quotient.md#why-int-can-use-the-other-exit)
   before assigning the П7 INT interpretation to a trainer entry.
   In [ENTIER](alternate-paths.md) distinguish the conversion mode at
   $087A from the index at $07D8. Check that the product count survives
   [an error inside the loop](trainer-products.md#why-an-error-does-not-end-the-loop).
   Follow
   [out-of-range digits](trainer-arguments.md#where-the-invalid-digits-come-from)
   as far as the circuit evidence permits.

Use the existing manuals, public archives and reproducible emulator runs
without making progress depend on access to physical hardware. Keep the
trainer milestone open while any routine, byte role or branch outcome
remains unexplained. A high coverage percentage alone cannot establish
that a reader can predict the behavior.

## Progress across both images

Follow the [reading paths](reading-paths.md) to compare the evidence for
each image. A named entry describes a path through its first transfer.
A routine contract also needs callers, effects and exits. Check predictions
against [recorded decisions](decisions.md) and vary the input. For example,
the [cassette replay](reading-paths.md#follow-a-cassette-field-in-both-directions)
revealed instructions previously represented as data.

## Verified checkpoint

Run `make firmware-reader RESTORED=1` and open
`build/semantic/readability.md` for the revision, coverage and review
totals. Run `python3 -m tools.readability --check` to compare the report
with the local audit and reader inputs. The audit includes sessions
without a step recording.

The [bounded recordings](trainer-tags.md#how-to-verify-the-boundary)
are checked separately. Require a source instruction even if the only
retirement is in a bounded trace. At $3501 that means retaining both
the CALL operand and the PAGE entry. Follow [the shared CALL at
$38B4](trainer-position.md#the-instruction-between-two-instructions)
through the stores at $2924…$2929. Check the last retirement separately
from the next fetch. Count only completed sessions in
the coverage percentages. Compare [the keyboard maps](keyboard.md)
before attributing an unused offset to a physical switch.
At cold start, contrast [the two ways to enter 9+3](trainer-startup.md).
Explain why the closing parenthesis can finish a program and why a
question mark makes the next key print as octal.

When instructions overlap [the DIMENSION table](trainer-operands.md#a-call-made-of-priorities),
check both readings. In the table view, follow a byte to its instruction.
In the replay, explain how the caller can reach that instruction and
where each return leads. Compare a [repeated column read](trainer-products.md#when-the-same-call-does-not-reach-a-wait)
with a long scan that eventually reaches a keyboard wait.

Use the [source decisions](../docs/firmware-audit.md#source-decisions)
to distinguish observed execution from directed tests. For example,
[following a declaration](trainer-declarations.md) shows why an asterisk in
a FORTRAN initializer can run the store more than once. The [SWITCH comparison](trainer-transfers.md#how-a-jump-changes-the-next-listing)
explains why a jump into a loop changes the next listing.
Try [two indices after error 0013](trainer-switch.md). Predict the
destination from the previous value in pointer twelve. Compare
[two ways of computing the same power](trainer-power.md) and follow
the first differing digit through the display conversion in both ROMs.

Compare [the second carry for SH and TH](trainer-scientific.md) in both
images. Check the first selected half and the continuation through
$041B or $3EB8. Compare the stored value with the displayed one.

Follow [a FORTRAN call to an ALGOL procedure](trainer-units.md) and
predict whether the caller’s variable changes. Compare a [name and
an expression after a parameter delimiter](trainer-delimiters.md#a-name-after-the-word).
Use **Link to both steps** to preserve the two visits being compared.
For [Boolean initializers and nested input lists](trainer-lists.md),
identify the last writer of the element used in the result.

[The grammar and execution listing](trainer-debug.md) connect a
letter key to its display code. Compare the two assignments that
produce 1571 and the page test in **nest-self-28**. Check the
class-one listing slot at $2942 separately from the [bounded read at
$291C](trainer-cursors.md#reaching-the-class-one-entry).

[The printer controls](printer.md) distinguish missing replies,
faults and busy polls. Compare the interrupted LIST with a direct
WRITE, then follow both the console and buffer paths in П7.

Save 9+3 in each language and [load the bytes into a fresh trainer](trainer-block.md).
Check why B0 enters the checksum but A0…A7 do not. In the
[changed checksum recording](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=15AF&recording=p12-checksum#machine-code)
predict what DISPLAY does after 0145 from the order of the stores.
For [a lost reply at the end of RECORD](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1F62&recording=p12-end-poll#machine-code)
trace the selected device across the first 0143. Compare the consequences
of losing a reply before and after the checksum is committed.
In [the return after TAPE](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2296&recording=p12-wait-bound#machine-code)
follow both stack slots, then check why a grammar argument can become
the first byte of a call. Compare it with the unchanged payload and
the checksum-only error.
For [COMMENT and EXTERNAL](trainer-record-fields.md), compare two
copies of the same recording. Find the first instruction that uses
the changed byte and check which later store it changes.
[Pause before a semicolon](trainer-pause.md) and check why changing
$3C and changing the saved copy at $0FE0 give different answers at
$24D6. Trace the retry at $2EF3 back to the heading of a function.
Separate both fault replays from ordinary translation. Follow
[the skipped actions](trainer-skip.md) to see why reaching $23B4
excludes column four from the next dispatch.
[Compare a missing slash with a missing F](trainer-offsets.md) and
follow the count into the second field. Trace the saved workspace
address [from COMMON to the power vector](trainer-grammar-faults.md).
Read $1680…$1685 as records and as instructions. Explain why the two
zeros returned through $163E require no table read.

[The PR lookup](../docs/firmware-audit.md#how-the-trainer-prints-pr)
shows why coverage of the letters in PROGRAM is insufficient.
The reads after CALL overlap instructions. Check the directory
limit and the branch that lets the name scan cross it.

Three disputed targets remain, all in П7. $22F1 and $23C5 lie in
missing bytes. $23CD is an operand with no observed instruction entry.
See [the open questions](../docs/open-questions.md). The archive comparison and the
manual specify behavior and provenance. Neither provides missing opcodes.
The remaining work also includes higher-level contracts and the unobserved
decisions in the report.

## Start with names and routine contracts

Treat naming flags as review hints. A hardware-level name can be the
clearest description when a register serves different purposes in
different callers.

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
  The [browser checks](https://github.com/ddanila/dac/blob/ecdf9f5/tests/deployment-smoke.spec.js)
  exercise both condition writers, contextual aliases, cross-ROM links,
  slot reuse, shared returns, unobserved decisions and the cassette round trip.
  Use **Link to step** for a repeated instruction. Compare [the second
  field](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=13A2&recording=editfield-twice&step=114555#machine-code)
  with [the second group](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=13A2&recording=editfield-repeat&step=123625#machine-code).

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
