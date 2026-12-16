# Iskra-1256 museum release

The [functional core](docs/functional.md) boots to keyboard input and
reproduces the published calculations in Figures 5, 31 and 32. Use
these runs as comparison cases for the circuit model. Check the
provisional returns, track new П7 reads and test reset retention
before treating this as the original machine.

The [software survey](docs/compatibility.md) now exercises all 17 Д14
worked examples, five passing factory sessions including КЛАВ and 18 manual
sessions. Compare П01 recursion, negative steps and omitted input counts
with hardware. Calibrate Д15 timing and check physical display behavior.
Use `make p7-coverage` to prioritize new evidence for the 240 guarded gaps.

Target a documented reference machine using the public drawings, ROM reads
and [museum specimen](https://retro-computer.ru/Lists/ItemList/DispForm.aspx?ID=359).
Record the physical revision of each source separately.

The [boot progress snapshot](docs/progress.md) records the current
evidence and the next circuit checks for steps 2 and 3.

The [autonomous power trace](docs/startup.md) now clears and sizes RAM
in an experimental configuration. Check the mirrored П7 selection
before trusting control flow into the terminal code.

The [open questions](docs/open-questions.md) list each unknown with its
drawing, candidates and the measurement that would settle it.

1. Reproduce the inventory, OCR search and ROM comparisons with make all.
2. Extend the [initial fetch](docs/fetch.md) beyond the first period.
   Resolve the high ROM selection and compare reset and cold-start paths.
   Map П4/П5 controls to П6 strobes, page register, return stack and mux
   selectors. Trace unknown transitions to the drawing before assigning
   instruction lengths or mnemonics. Stop on unresolved controls.
3. Reconstruct П3 arithmetic, П1/П2 memory and П11 I/O. Compare the C core
   against independent HDL at each settled transition. Diagnose the first
   divergence. Validate boot with 4 KiB RAM and the factory tests in
   Документация/Комплект контрольных тест-программ.djvu.
4. Connect the 007-30 and БОСГИ-1024. Check for the upper-left colon
   and cursor using the [documented startup procedures](docs/museum.md).
   Test ЛИСТ for 2912 free bytes, figure 5 for 302.91608 and keyboard
   RESET for retention. Verify glyph sources. Keep unavailable devices idle.
5. Register a DAC session only once execution is meaningful. Add bounded
   steps, observation, native/WASM parity, power/reset and focus-loss tests.
   Keep the model master in 3d-models and pin a tested worker build in DAC.
6. Release when a visitor can cold boot, type and complete a guided calculation
   on the CRT using original firmware. Use local media loading unless distribution
   rights are established. Defer cassette, printer, plotter and expanded memory.

## Approaches under consideration

The [first implementation](docs/boot-trials.md) covers a board slice,
a capture request and importer, experimental profiles, firmware analysis
and a RAM seed sweep. A shared group K decode error was corrected in
both cores. Unverified data effects remain opt-in. The remaining work
includes the physical capture, power loop and terminal path.

- **Board netlist as the primary artifact (steps 2 and 3).** Record chips,
  pins and nets per board and drawing variant, as KiCad schematics or a
  table. Generate the simulation inputs from it with a small К155 library.
  Lint every undriven input and diff variants (1) and (2). This separates
  a pin without a drawn source from a pin not yet transcribed.
- **Measurement request (step 2).** Share the prepared request with the owners
  of the physical boards. Prefer one logic analyser capture after power
  and Reset over many continuity checks.
- **Open input profile (step 2).** Add a named profile in which a К155
  input confirmed unconnected reads high. Use it to find later stops while
  the strict run waits for evidence.
- **Firmware as an oracle (step 2).** Make the projected profile an explicit
  instruction-level hypothesis model. Score each hypothesis over the whole
  ROM: call targets on instruction boundaries, a balanced return stack,
  coherent use of `F0`–`F7` under each address completion and plausible
  entry code for each X1:30 level.
- **Uninitialised RAM policy (step 3).** Choose between unknown cells and
  several concrete seeds before the firmware's first RAM loop.
- **Work back from the colon (step 4).** Find the code that writes the
  colon to the БОСГИ and the П11 signals it needs.
- **Fast core (step 5).** At about 24 edges per instruction the one-minute
  window may need a large edge count. Plan an instruction-level core
  checked in lockstep against the gate-level model.
