# Keyboard experiments and model limits

Run `make defects-smoke` for the [BOOLEAN test](../firmware/trainer-arrays.md#a-visible-store-without-a-memory-inspector)
and the П7 countdown. Use `make defects-search` for the full native sweep,
then `make defects-report` for independent replay. The report in
`build/research/defects.md` gives the program and output. The JSON file
also preserves contacts, retirement count and the circuit transcript digest.

The following observations are predictions for the modeled configurations.

* With И00 the countdown prints zero before error 7. A subsequent
  `1+2=>А01` succeeds without a reset. With А00 the countdown finishes
  without the diagnostic. Changing register type is the control.
* FORTRAN distinguishes `2**(-1)` from `2.**(-1)`. The decimal point
  changes the printed zero to 0.5. Compare the [power study](w2.md)
  before attributing an arithmetic error to the CPU.
* Both orders of the mixed FOR list sum to 13. This output alone does
  not identify the saved cursors at the range boundary.
* The repeated initializer in experiment 3 stops the edge replay before
  $03EA with $0F in the last byte of the input group. The native error
  after that point has no strict circuit confirmation.
* The 999-element FORTRAN declaration reports TOO BIG even on the larger
  native configurations. This experiment does not identify a physical RAM limit.

## Configuration comparison

Run `make configuration-smoke`, `make configuration-search` or
`make configuration-report`. Both report targets also accept the suffix
`-verify` in place of `-report`. The latter two stages replay the same
deterministic inputs. Inspect `build/research/configuration.json` for the
startup matrix, device settings, contact streams and verified prefixes.
For П7 compare [the 64 KiB precedence example](ram64.md) with the smaller
profiles. The circuit library supports 4 and 8 KiB. Larger RAM observations
are explicitly native only. The startup matrix varies memory contents and
Reset timing on the 4 KiB circuit, independently of the size sweep.
Compare the original listings in examples/figure28.txt and figure32.txt
with the printed numbers before and after the second СЧЕТ.

For contact hold, release, SHIFT and reset transactions run `make keyboard-rtl`.
For a delayed or disconnected printer, compare the emitted paper bytes.
The cassette controls use a recording generated from the ALGOL source,
then vary frame failure, loss of a reply and starting position. A successful
model comparison checks the recorded replies and final block under those
settings. It cannot determine the speed of a physical transport.

## Proof boundaries

`make research-proof` checks the П2 address and lane connections, the
П6 reader with page-local selector wrap and the carry or borrow between
two valid decimal digits. The arithmetic comparison uses a base-ten
reference and excludes invalid nibbles. It cannot decide experiment 3.
See `build/research/proof.log` for the solver result.

`make research-selectors` uses the independently checked trainer context
certificate. For every permitted TABLE or DISPATCH input it records the
reader, bank, flag mask and accumulator. Compare `build/research/selectors.json`
with the [trainer investigation](trainer-rom.md). Unseen refers to the audit
and its bounded prefixes. A permitted input may be infeasible, and later
discoveries can already have a witness outside that baseline.

## Publish the supplement

On a committed revision with the restored inputs run
`make research-export WASI_CC=/path/to/wasi-sdk/bin/clang`. This checks
the keyboard examples against the browser CRT and writes
`build/browser/research.json`. The DAC panel uses the digest of the audit
module. Publish only with a matching module. Use the complete
[firmware publication workflow](firmware-audit.md#publish-to-dac)
when updating the reader or firmware maps.

## Cold branch controls

Run `make branch-controls-verify`. See `build/research/branches/report.json`
for contacts, input media in hex, the instruction limit, selected retirements
and the final keyboard wait. Both 4 KiB engines start independently. They
must agree on the entire output stream including checkpoints, final RAM and
the watched instructions. In a retirement line W uses the simulator's levels
1 for low and 2 for high, with W1 first.

**Format index (E14).** Try `ПЕЧАТЬ(А31(16.0),)` and substitute И15.
For А31 the subtraction at $0438 gives zero. The branch at $043A takes
the return to $0442 with W2 high. Borrow would send it to the error
call at $043C. For И15 the accumulator is zero after PAGE at $076A.
Adding any byte at $076B to zero cannot carry. At $34CB the first
example goes to $34B3 and the second to $34CD. Compare
[the decoder](../firmware/p7/03_editor.asm) with the lowest indices
and widths on both sides of 9 and 15. А32 and И16 give error 1
before reaching either writer in these controls. Other entries into the
decoder remain outside this result.

**Missing fields (E15).** Record AB and CD under the name ИК. Keep
the original and change just one byte of a copy to $17. At zero-based
offset 4 the first read at $364D sees $17. At offset 13 the same test
first accepts A ($41), then sees $17. Both paths visit $3652 twice and
report error 46. The second keeps AB. At offsets 5 and 14 the marker
is inside a field. It appears as data in the printed result and neither
path visits $3652. Compare the [copy loop](../firmware/p7/36_media.asm).
These edited inputs are fault controls.

**Rewind (E16).** Without a mounted device F04(2) reports error 43
before $1F5F. With an empty logical tape and with an emulated 005 drive
after F04(1), the call at $1F7C returns 2. W1 remains high through
$1F7D. The comparisons at $1F83 and $1F88 continue to $1F85 and
$1F8A respectively. The wind command did not elicit a busy reply at
$1F7C. This leaves that reply untested.

**Workspace (E17).** Both [mixed FOR lists](../firmware/trainer-control-flow.md#mixing-a-range-and-an-item)
give only zero and one after $2463. Only zero takes the route through
the stores at $246A and $246E. A different natural mode remains an
open question. To inspect the saves and the subsequent reuse of the
list cursors run `make trainer-control-flow-verify`.
