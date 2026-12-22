# Iskra-1256 research roadmap

Both firmware images boot and run programs on the [functional machine](docs/functional.md)
and on the [circuit models](docs/circuit-boot.md). What remains is to
authenticate the damaged П7 region, explain the rest of the firmware and
confirm the electrical assumptions on a real board.

Run `make research-status` for the [open questions](docs/open-questions.md)
grouped by the evidence they need. Work through the local and formal groups first.

## Experiments we can run now

1. Reproduce the [BOOLEAN displacement](firmware/trainer-arrays.md#boolean-displacement)
   and the countdown and power cases in the [hardware checklist](docs/hardware-tests-ru.md).
   `make defects-report` compares the visible difference and the first
   differing store.
2. Compare [format widths, tape markers and device replies](docs/behavior.md#cold-branch-controls)
   with `make branch-controls-verify`. Use
   `make trainer-relocation-verify trainer-control-flow-verify` to distinguish the
   [cold tape start](firmware/trainer-program.md#locating-a-cold-recording)
   from the cursor after DISPLAY and to follow mixed FOR lists.
3. Investigate the [trainer ROM](docs/trainer-rom.md) with
   `make trainer-rom-prove` and `make trainer-rom-routes`. Keep stock,
   damaged-media and edited-media witnesses separate. A failed search
   leaves the question open.
4. Run `make configuration-report` and compare
   [historical applications](docs/literature.md) with recorded results.
   Check the first divergence before changing arithmetic or tolerances.
   Retain the original listing alongside any adaptation.

## П7 reconstruction

The [acquisitions](docs/p7.md) have an A6 fault. Under the low-half placement,
power at 216A and post-power Reset at 23E3 both enter missing regions. Keep
replacements explicit and stop on unknown reads. `make p7-audit-report`
compares alternative bytes. Execution agreement alone cannot authenticate the
original contents.

## Standard of evidence

- Repeat a result from a cold start and preserve the shortest known input.
- Replay it on the independent circuit model before revising the assembly.
- For a proof, record its assumptions, access roles and bounds. For a guard,
  record the last matching instruction.
- Tie source links, contacts and coverage to one committed revision when
  [publishing](docs/firmware-audit.md#publish-to-dac).

## Museum criterion

A museum run should reach the upper-left colon and cursor after power and
Reset, accept keyboard input and complete a guided calculation on the CRT.
On the 4 KiB П7 profile, compare ЛИСТ with 2912 and Figure 5 with 302.91608.
Keep the reconstructed profile visible until independent evidence settles it.

Board selection, released inputs, peripheral timing and physical Reset
retention depend on the machine revision. Label every observation with the
drawing and test configuration. Local work can continue without a machine.
