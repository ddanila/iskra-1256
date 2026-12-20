# Follow a computation across calls

In `a-computation-nested` the caller evaluates `P(Q(3))`. Q adds one,
then P squares the result. Q has already returned when P enters. Compare
`a-calls-inner`, where P calls Q from inside its own body. Only the
second example has two active frames at once.

```sh
make trainer-computation
python3 -m tools.trainer_program inspect build/trainer-program/a-computation-nested.block \
    --execution build/trainer-program/computation-execution.json
```

Omit `--execution` to see the translated records alone. Add `--json`
for byte ranges, operand groups, stack reads, stores and links between
results and consumers. A block can run in either precision. If multiple
executions match its digest, select a key explicitly.

```sh
python3 -m tools.trainer_program inspect build/trainer-program/a-computation-precision.block \
    --execution build/trainer-program/computation-execution.json \
    --run a-computation-precision-wide
```

## From a call site to a frame

A translated heading starts with $F7, $F8 or $F9 for PROCEDURE,
SUBROUTINE or FUNCTION. The [separate units](trainer-units.md) retain
their own language. An ALGOL КОД heading can link to a FORTRAN
definition. In the supported recordings a cursor read of the definition's
$80 marker establishes entry. The saved return cursor is one byte past
the delimiter. The [restore at $3A08](trainer/32_expressions.asm) backs
up before the caller reads that delimiter again.

At $3B9A the formal control selects the passing mode. In `a-calls-two`
the firmware selects X then Y and [binds them](trainer/3c_fortran.asm)
in reverse order. For each binding, compare the two popped words with
the bytes written at formal tag + 2. A named argument can share caller
storage. A computed argument passed by name uses a temporary descriptor
pointing at its numeric copy. For a VALUE argument, inspect the copy
itself. In the loop, the workspace at selection can still hold the
preceding operand.

In `f-computation-modify`, T has a separate bounds table while T(1)
and X(1) use the same element. Follow the [indexed transfers](trainer-arrays.md)
to see the caller read three after the callee changes one to three.

## Read the decimal groups

At $39FF the restored left operand occupies $0F down to $08 and the
right operand $07 down to $00. Headers are at $23 and $22 respectively.
In `B+C*D` the scalar loads occur in B, C, D order. The first reduction
multiplies three by four. The next adds two to twelve. The inspector
matches the operator cursor read and the firmware selector with the
translated tree. A result needs a matching return to the dispatcher.

For `2/3`, [the guard test](trainer/06_arithmetic.asm) at $0705 sees six
and sets carry. The six-digit result is 0.666667. In `1/3*3` the first
difference between RUN and D-RUN already appears in the quotient. Both
paths discard a three. The products retain six or twelve nines.
Division by zero reports 0115 and has no successful quotient.

See [procedure storage](trainer-runtime.md) for forwarding, local lifetimes
and the space needed by a call.

## Evidence and limits

Run `make trainer-computation-verify` to replay the same keyboard and
medium inputs on the circuit model. The comparison covers bus activity,
output, final RAM and media. Intermediate snapshots come from the fast
core. The checks for rejected argument lists, unresolved calls and the
recursive factorial example preserve translation diagnostics separately.

This decoder covers the observed short 4 KiB layouts and numeric paths.
Unknown operators and unsupported headings remain in the translated
bytes. A missing link, incomplete return or ambiguous storage address
leaves the corresponding observation unresolved. See the [recursion tests](trainer-recursion.md)
for the tag check behind 2251 and the limits of parameter restoration
when an edited recording re-enters a function.
