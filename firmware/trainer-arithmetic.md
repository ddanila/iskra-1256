# Why the trainer prints 1.54687 for 99/64

The exact value is 1.546875. Rounding once to six significant digits,
with a half rounded up, would give **1.54688**. The emulator running the
original trainer ROM prints **1.54687**. D-RUN prints **1.54687500000**.

Try this in ALGOL on the 4 KiB trainer. Enter the program with the usual
`$$` terminator, then DISPLAY. Start afresh and use D-RUN before DISPLAY
for the second trial.

```text
BEGIN
REAL A;
A:=99/64;
ВЫВОД(A)
END
```

Both results have matching cold keyboard replays in the native and
edge models. A physical measurement would independently test our reading
of the decimal instruction's rounding bit.

## Follow the extra unit

[Direct division](trainer/01_runtime.asm) starts at `$0334`. Its first
digit is 1. The next is 5, leaving 0.3 in the working scale. The
[extraction loop](trainer/06_arithmetic.asm) uses two versions of the
divisor shifted by one and two decimal places. It writes digits into
the workspace as it advances.

For the next digit, `$062A` reads the low digit of pair `$0F`, now 6.
At `$0793` the trainer adds 3. It puts the resulting 9 in the high
nibble of A1. The control byte for BCDSUB at `$07A1` is `$90`.
Bit seven adds one unit at the least significant active position to
each subtraction. Four successful subtractions leave the remainder
four units below the value from division by the exact decimal fraction.
The failed subtraction and restoring addition cancel each other.

At `$0664` the group reads `1546874639999999` most significant digit
first. The seventh digit is **4**. Rounding at `$0700` therefore leaves
the six retained digits alone. The digits below the guard position
include workspace residue. They do not form a higher precision answer.
D-RUN extracts more digits before rounding.

The [BigInt calculation](../tools/trainer-arithmetic.mjs) divides the
integer remainder by each aligned divisor in one operation. It uses
the selector digit to account for the extra unit. For each difference
from ideal division, it repeats the calculation with that unit disabled
and requires agreement with the ideal result. This check covers the
generated operands. It makes no claim about arbitrary packed bytes or
unobserved callers. [Quotient splitting](trainer-quotient.md) uses a
different entry and serves a different purpose.

## Why operand order matters in a snapshot

At `$0302` the right multiplier occupies the first group. The call at
`$0304` rounds it before multiplication. At `$0664` the trainer rounds
the normalized result again. For the six-digit derived case `double-3`,
the operands are 3 and 1000005. The latter becomes 1000010. The product
is 3000030. Rounding the exact product 3000015 just once gives 3000020.
Swapping the groups changes which input gets rounded first.

This is an experiment with extra digits inserted into a snapshot.
The keyboard parser can round a literal before it reaches the operator.
Commutativity is checked separately on all signed two-digit pairs.

## Reproduce the campaign

Run from the repository root with the pinned submodules available.

| Command | Evidence |
|---|---|
| `make trainer-arithmetic-smoke` | Small controls in both precisions, reversed order and seven deliberate faults. Included in `make test` |
| `make trainer-arithmetic` | All signed pairs from −99 to 99, all permutations of 12345678 with 7, and directed boundaries |
| `make trainer-arithmetic-verify` | Also repeat in reverse, replay keyboard programs on the edge model and compare selected BCD operations and branches with C, pinned Rattle and RTL |
| `make trainer-arithmetic-bench` | Time one native worker per operator and precision, including batch I/O and excluding reference generation |
| `make trainer-arithmetic-report` | Recheck cached batches against freshly generated expectations and summarize the results |

After building the runner, inspect the control byte and normalized
group in `build/trainer-arithmetic/trace.txt` with

```sh
python3 -m tools.trainer_arithmetic --op div --digits 6 --case pair-99-64
```

Choose `mul` or `div`, and 6 or 12 digits. Omit `--case` for the whole
selection. Use `--fresh --jobs 1` to bypass completed batches and run
serially. The output directory contains `report.md` and per-target
JSON with execution digests, branch masks, guard digits, normalization
shifts, exits and individual differences from ideal rounding. A failure
file gives the inputs and replay commands for unexpected results.

Each batch records an unmodified `9*3` or `9/3` program. Restoring the
operator entry and the final rounding checkpoint must reproduce the
uninterrupted state at `$07F1`. Changed operands are **derived**.
They leave official ROM coverage unchanged. The runner stops at the
return or diagnostic path. Full keyboard replays check the printed
diagnostics separately, including 0115 for division by zero, 0117 for
multiplication overflow and 0127 for division underflow.
