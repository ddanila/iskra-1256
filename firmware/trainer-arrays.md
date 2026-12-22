# Following a trainer array from tape to RAM

In the ALGOL sum, the first pass reads two from $0137. The second
reads five from $013B and changes A from two to seven. The last reads
eight from $013F and stores fifteen. Run the same recording with the
[program inspector](trainer-program.md) to compare the cursor, index,
memory transfers and [loop counters](trainer-control-flow.md).

```sh
make trainer-arrays
python3 -m tools.trainer_program inspect build/trainer-program/a-array-sum.block \
    --execution build/trainer-program/arrays-execution.json
```

Omit `--execution` for the declaration alone. Add `--json` for the
evidence in `arrays` and `arrayEvents`. The execution digest must match
the block. Use `make trainer-arrays-verify` to compare the native RECORD
and cold playback runs with the circuit model. The arity error occurs
during translation, before playback.

## From declaration to allocation

The translated name ends at tag $83. The next byte gives the type
($00 INTEGER, $10 REAL or $20 BOOLEAN) plus the rank. Marker $CB
introduces ALGOL bounds, $CC introduces FORTRAN extents with implicit
lower bound one. The inspector handles literal one- and two-dimensional
declarations in short 4 KiB recordings. Other bound expressions stay raw.

DISPLAY fills three big-endian words relative to the tag.

| Offset | Writer | Meaning |
|---|---|---|
| +7 | [3826](trainer/32_expressions.asm) | Address of the lower bound and extent records for each dimension |
| +5 | [3CBC](trainer/3c_fortran.asm) | Product of the extents |
| +2 | [331A](trainer/32_expressions.asm) | First element after the bounds table |

Each numeric record uses [four bytes or seven](trainer-fields.md#where-the-indexed-result-goes).
For twelve digits, press D-RUN **after** TAPE. The gap between the
bounds table and the first element identifies the precision.

## Verify an access

Subtract the lower bound in each dimension to obtain i and j. For a
matrix with extents m and n, ALGOL uses i × n + j and FORTRAN uses
i + m × j. Multiply by the element width and add the base. In the
two-by-three `order` probes, subscripts (1,2) and (2,1) select offsets
one and three in ALGOL, two and one in FORTRAN.

At [3A6F](trainer/32_expressions.asm) the fast core samples the packed
index before subtraction. Pointer seven can still point at the scalar
index. The lower bound and extent reads identify the dimension after
the pointer restore. Compare the prediction with pointer seven at
[3F75](trainer/3d_translator.asm), then require a complete ordered
transfer. A pending assignment can span both reads in X[1]+X[1].
The inspector preserves both reads and reports the later write separately.

The `row` and `column` probes report 0105 in different dimensions.
The fractional index reports 0104. Neither diagnostic establishes a
write, even when execution reaches 3F75. An uninitialized read sees
$FF and reports 0102. A wrong subscript count reports 2376 in translation.

## BOOLEAN displacement

In `a-array-alias`, initialization fills $0104–$0106 with $FF and A
begins at $0107. X[2] would occupy $0105 at one byte per element.
Instead the firmware writes and reads $01 at $0108, within A. In
`a-array-alias-wide`, D-RUN allocates four BOOLEAN bytes from $010A.
A begins at $010E and X[2] reaches $0111, seven bytes from the base.
The circuit replays match both native runs. The inspector reports the
pointer mismatch, retains the byte transfer and leaves ownership unresolved.
Compare `a-array-boolean` at index one,
where the displacement is zero.

### A visible store without a memory inspector

[Experiment 6](../docs/hardware-tests-ru.md#6-п10--п9--алгол--запись-в-логический-массив)
sets A to one **before** assigning TRUE. It then prints A without reading
the array back. The shorter text changes the allocation addresses relative
to `a-array-alias`. On the 4 KiB model the byte written at $223F is $01
in all four cases. For index one the destination is $00F0 in RUN and
$00F6 in D-RUN. Index two moves the store to $00F4 and $00FD respectively.
The change from one to 1.00100 or 1.00000000100 is visible on the screen.

Run `make defects-report` to compare the keyboard session, the write itself
and the final memory snapshot on both CPUs. A control at the first index
leaves A equal to one. Changing the array bound moves the adjacent variable.
With five slots only the longer stride changes the displayed number.
Hardware confirmation remains open as E22.
