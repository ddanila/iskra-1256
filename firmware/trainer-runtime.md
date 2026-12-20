# What survives a trainer procedure call?

The caller recovers both memory pointers. A formal can still point to
its most recent actual. On the next ordinary call the firmware writes
a new link before entering the body. In the [edited recursion
experiment](trainer-recursion.md), the outer body resumes without
rebinding. A later read of its parameter then reaches the deepest copy.

## Follow one argument

In `rt-forward`, P receives A and passes X to Q. The path from Y
runs through X to A. Q increments the value at $0129 from two to
three. After Q returns, P reads three there and adds three. The
inspector follows declaration tags, so equally spelled locals in
different scopes remain distinct.

[Selection at $3B9A](trainer/32_expressions.asm) precedes installation
of the actual address in the formal at tag + 2. [The pop sequence at
$3C96](trainer/3c_fortran.asm) processes the last argument first.

* With a named variable the link selects a declaration. In `rt-alias`
  both formals share A. In `rt-values` each receives its own copy.
* The FORTRAN expression in `rt-temporary` uses a copy plus a four-byte
  descriptor. The ALGOL expression in `rt-rejected` fails translation
  with 0073. The mixed-language controls preserve the difference between
  name and VALUE in separate ALGOL definitions called from FORTRAN.
* In `rt-array-parameter` the bounds tables differ but the element
  read reaches the caller's data.

## Local storage

At $331A the ALGOL scalar receives a link into the growing workspace.
The first byte written during initialization is $FF. In `rt-unset`
the first call assigns seven. The next call reuses the address,
initializes it again and reports 0102 on the unassigned read.
In `rt-enclosing` an inner procedure modifies the enclosing local.
In `rt-both` two active declarations of Y occupy different cells.

In the FORTRAN subroutine in `rt-fortran`, Y already points to $0140
in the recording, below the initial workspace pointer. Only the first
call assigns seven. The second reads seven again and produces fifteen.
This establishes persistence for this layout. A reused RAM address
alone would be insufficient evidence.

## Space required

Measure pointer zero ($66–$67, descending stack) minus pointer three
($6C–$6D, growing workspace) at each observed checkpoint. The smallest
simultaneous gap matters. The separate extremes can occur at different
times.

From the call-site read to the body marker, the stack descends four
bytes and the workspace grows by three plus private argument storage.
A numeric copy takes four bytes in RUN or seven in D-RUN. At $3A11
pointer three has retreated past the copies. At the resumed delimiter
both pointers match the call site. These are net changes. Argument
evaluation and the body require additional space.

For the specific programs in `tools/trainer_runtime.py`, subtract the
following demands from the first observed gap. Here w is the numeric
width and n is the element count.

| Program | Peak demand in bytes |
|---|---|
| One REAL or INTEGER local assigned seven and read back | 30 + 2w |
| Two REAL locals assigned and summed | 32 + 4w |
| Increment one named argument | 26 + 2w |
| Increment one VALUE argument | 26 + 3w |
| Local REAL vector, store and load element two | 40 + (n + 3)w |
| `2+3*4`, `2*(3+4)`, `2*((3+4))` | 15 + 3w, then one extra byte per parenthesis pair |

The vector tests include the translated bound in the starting pointer.
RUN succeeds through 942 elements and D-RUN through 537. Both leave
two bytes at their closest approach. The next size reaches equality.
The [collision checks](trainer/20_pointers.asm) preserve different
partial writes.

| Trial | Branch | What happened before 0013 |
|---|---|---|
| `rt-array-943` | $225A | The workspace pair was stored before pointer three reached $0FE6. |
| `rt-array-945` | $2168 | The stack low byte reached $0FEA. The high byte was withheld at $0FE9. |
| `rt-array-946` | $20C1 | The stack moved to $0FED and skipped the byte store. |
| `rt-edited-178` | $225A | The append called at $3AFB wrote zero at $09AD. Both pointers reached $09AE. |

## Reproduce

Run `make trainer-runtime` or select `trainer-bindings`, `trainer-locals`
or `trainer-memory`. The `rt-edited-*` trials change a recorded link
and checksum only. `make trainer-runtime-verify` also compares keyboard
and playback sessions on the circuit model. The pointer snapshots and
derived lifetimes come from the fast core.

```sh
python3 -m tools.trainer_program inspect build/trainer-runtime/rt-forward.block \
    --execution build/trainer-runtime/bindings-execution.json
```

Add `--json` for link history, cell accesses and allocation events.
Use `--run rt-value-wide` to distinguish a wide run of the same block.
The large countdowns retain growth and limit evidence in their own
reports without expanding every frame.
