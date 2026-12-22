# Iskra-1256 research roadmap

## What works

The [functional machine](docs/functional.md) boots to keyboard input and
runs the published calculations. Try `make demo`. The [edge model](docs/circuit-boot.md)
independently executes both firmware images with modeled peripherals.
Use `make cpu-diff` for the startup comparison and `make trainer-diff`
for programs. The [early strict stops](docs/progress.md) describe the
revisions and electrical assumptions in that snapshot.

## Experimental reconstruction

The [П7 acquisitions](docs/p7.md) have an A6 fault. Power at 216A and
post-power Reset at 23E3 both enter missing regions under the low-half
placement. Keep replacements explicit and stop on unknown reads. Compare
alternative bytes with `make p7-audit-report` and distinguish changes to
the display from internal state changes. Execution agreement alone cannot
authenticate the original contents.

## Experiments we can run now

Run `make research-status` and open `build/research/status.md`. The
[question register](docs/open-questions.md) retains the drawing, candidates
and discriminating observation. Work through the local and formal groups first.

1. Reproduce the [BOOLEAN displacement](firmware/trainer-arrays.md#boolean-displacement)
   and the countdown and power cases in the [hardware checklist](docs/hardware-tests-ru.md).
   Run `make defects-report` to compare the visible difference and the
   first differing store.
2. Run `make branch-controls-verify` to compare [format widths, tape
   markers and device replies](docs/behavior.md#cold-branch-controls).
   Use `make trainer-relocation-verify trainer-control-flow-verify` to
   distinguish the [cold tape start](firmware/trainer-program.md#locating-a-cold-recording)
   from the cursor after DISPLAY and to follow mixed FOR lists.
3. Investigate the [trainer ROM](docs/trainer-rom.md) with
   `make trainer-rom-prove` and `make trainer-rom-routes`. Keep stock,
   damaged-media and edited-media witnesses separate. A failed search
   leaves the question open.
4. Run `make configuration-report` and compare
   [historical applications](docs/literature.md) with recorded results.
   Check the first divergence before changing arithmetic or tolerances.
   Retain the original listing alongside any adaptation.

## Increasing confidence

Repeat a result from a cold start, preserve the shortest known input,
and replay it on the independent circuit model before revising assembly.
For a proof record its assumptions, access roles and bounds. For a guard
record the last matching instruction. Use the [build checks](docs/reproducibility.md)
and [publication workflow](docs/firmware-audit.md#publish-to-dac) to keep
source links, contacts and coverage tied to the same committed revision.

## Physical uncertainties and museum criterion

Board selection, released inputs, peripheral timing and physical Reset
retention still depend on the machine revision. Label the drawing and
test configuration with any observation. A museum run should reach the
upper-left colon and cursor, accept keyboard input and complete a guided
calculation on the CRT. On the 4 KiB П7 profile compare ЛИСТ with 2912
and Figure 5 with 302.91608. Keep the reconstructed profile visible
until independent evidence settles it. Local work can continue throughout.
