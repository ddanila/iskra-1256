# Following trainer loops and conditions

On the trainer, a cursor can revisit the same assignment operator with a
different operand. In `a-flow-list`, the static record starts with
`I:=1`. The interpreter reads the operator three times. The completed
stores show what it actually assigned. Compare the [first DO test](trainer-bounds.md#what-the-first-do-compares)
to see why changing the step can change whether the body runs at all.

| Body entry | I | A before | A after |
|---|---:|---:|---:|
| First | 1 | 0 | 1 |
| Second | 2 | 1 | 3 |
| Third | 4 | 3 | 7 |

## Reproduce a decision

Run from the Iskra root with the pinned submodules. Each program enters
through keyboard contacts and RECORD. A separate machine receives the
[recorded block](trainer-program.md), TAPE and DISPLAY.

```sh
make trainer-control-flow
python3 -m tools.trainer_program inspect build/trainer-program/a-flow-list.block \
    --execution build/trainer-program/flow-execution.json
python3 -m tools.trainer_program inspect build/trainer-program/f-flow-sign0.block \
    --execution build/trainer-program/flow-execution.json --json
make trainer-control-flow-verify
```

For faster experiments use `make trainer-loops` or `make trainer-branches`.
Their trace indexes are `loops-execution.json` and `branches-execution.json`.
The combined run also covers nested loops and loops with conditions.
Each program's JSON contains the contacts, translation writes and playback
evidence. The verification target replays both machines on the independent
C circuit and checks the bus transcript, output, memory and final medium.
The fast CPU supplies the detailed stack and cursor observations.

## What counts as an update

The inspector matches a trace by block digest. Without a matching trace,
only the stored structure is available. The private trace covers all
4 KiB during DISPLAY. The report retains the program, stack and pointer
events used by the inspector. Addresses below are hexadecimal.

* A read at 2133 returning to 2230 observes the byte through pointer two.
  The interpreter fetch at 290A and operand reads can visit the same byte.
  The JSON field `assignmentReads` preserves these operator observations.
* The inspector follows each variable's live two-byte link as it changes.
  At six-digit precision a typed store writes three packed pairs at 3E55,
  then the sign and exponent at [3E83](trainer/3d_translator.asm).
  All four writes must address consecutive cells in order. The return
  through 3F90 distinguishes this path from scratch copies. The callers
  at [3BF6 and 3277](trainer/32_expressions.asm) distinguish an assignment
  from an increment in these runs.
* Each `updates` entry retains the original writes, masks, step numbers,
  PCs and return stack. The first observed store has no previous value.
  An ambiguous binding or incomplete store cannot establish an update.
  Invalid packed digits remain undecoded. See [decimal layouts](numerics.md).
* Each iteration starts when the cursor reads the body block header.
  Its counter and update references are retirement steps into `updates`.
  Parent steps identify enclosing loop visits. A skipped conditional body
  can leave an iteration with no stores.

## Why the list advances

At [2C1B](trainer/28_execution.asm) the translator emits 92 between ALGOL
list values. Each separator precedes an 8A patch to the body at 00DE.
The final DO has a separate patch at 00DB to the exit at 00EB.
These forward addresses are low byte first.

On entry, 38AF saves the loop cursor 00C9. The path through
[3C69](trainer/3c_fortran.asm) saves 00CD, 00D2 and 00D7 in turn.
They address the three different operand records. The descending stack
receives the low byte first. The pop reads the high byte first.
`savedCursors` pairs those events only when both addresses and both bytes
agree without an intervening overwrite. In `a-flow-double` the outer
pair occupies 0FF7–0FF8 and the inner pair occupies 0FF1–0FF2.

| Probe | Observation |
|---|---|
| `a-flow-ascending` and `a-flow-descending` | Both print six. The counters enter the body in opposite orders. |
| `a-flow-while1` | The candidate one is stored, the first test fails and the body never runs. |
| `f-flow-default` | Selector 93 separates the initial value and bound. The final increment writes four after the third body entry. |
| `f-flow-stride` | Selector 94 introduces the explicit increment. Body entries use one, three and five. |
| `f-flow-past` | With initial value three and bound one, this ROM executes the body once, then stores four. |
| Both `step` probes | The body changes the step variable. The next candidates are three and six. Only one and three enter the body. |
| Both `bound` probes | Reducing the bound inside the body shortens the run. ALGOL enters twice and FORTRAN enters once in these programs. |

These observations apply to the supplied firmware and inputs. The
inspector leaves other descriptor sequences unresolved.

## Conditional paths

In `a-flow-else2` the read of THEN at 00C1 is followed by 00C5.
In `a-flow-else1` the interpreter reads 8A, takes its two operands via
36FB and reaches ELSE at 00CC. Changing both arms to assign nine still
gives distinguishable paths. The logical FORTRAN IF uses the same
fall-through versus forward-patch distinction after the closing parenthesis.

Arithmetic IF stores three label references in negative, zero and positive
order. Markers 98 and 99 introduce the second and third references.
The label links are high byte first. The selected destination must occur
in the cursor trace. In `f-flow-sign0` it is 00DB. The inspector leaves
shared destinations ambiguous. It names individual taken and skipped
assignments only for simple arms and reports nested decisions separately.

## Mixing a range and an item

Run `make trainer-control-flow-verify` and compare `a-flow-range-first`
with `a-flow-item-first`. Both start with A equal to zero and execute
`DO A:=A+I`. The list `1 STEP 1 UNTIL 3,7` enters the body with I equal
to 1, 2, 3 and 7. The list `7,1 STEP 1 UNTIL 3` visits 7, 1, 2 and 3.
Both print 13.

Follow the paired stores and reads in `savedCursors`. The trainer saves
$00C9 at $0FF7–$0FF8 and $00CD at $0FF5–$0FF6. It reads back $00CD,
then $00C9, before reusing $0FF5–$0FF6. The new pair holds $00DB for
the range first and $00D3 for the item first. Neither initial pair
remains pending across the transition in these two recordings.
