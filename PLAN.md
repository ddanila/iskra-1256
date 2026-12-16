# Iskra-1256 museum release

Target a documented reference machine using the public drawings, ROM reads
and [museum specimen](https://retro-computer.ru/Lists/ItemList/DispForm.aspx?ID=359).
Record the physical revision of each source separately.

The [boot progress snapshot](docs/progress.md) records the current
evidence and the next circuit checks for steps 2 and 3.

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
   and cursor after power and initial Reset within the manual's one-minute
   window (processor manual p. 36). Verify glyph sources and compare a
   calculation with the documented results. Keep unavailable devices idle.
5. Register a DAC session only once execution is meaningful. Add bounded
   steps, observation, native/WASM parity, power/reset and focus-loss tests.
   Keep the model master in 3d-models and pin a tested worker build in DAC.
6. Release when a visitor can cold boot, type and complete a guided calculation
   on the CRT using original firmware. Use local media loading unless distribution
   rights are established. Defer cassette, printer, plotter and expanded memory.
