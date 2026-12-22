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
