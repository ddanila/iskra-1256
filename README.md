# Iskra-1256

Hardware reconstruction for Danila’s Archive of Computing.

[Historical applications, classroom exercises and Side 2 BASIC](docs/literature.md)

[Instruction set architecture](isa/README.md) · [English manual, offline HTML and reference card](https://github.com/ddanila/iskra-1256/releases/tag/isa-v0.2.0) · [Lean 4 model](isa/lean/Iskra/Step.lean)

[Русское издание](isa/ru/README.md) · [Справочник в PDF](https://github.com/ddanila/iskra-1256/releases/download/isa-v0.2.0/iskra-isa-ru.pdf) · [Памятка](https://github.com/ddanila/iskra-1256/releases/download/isa-v0.2.0/iskra-card-ru.pdf)

[Проверки на реальных машинах · П7 и П10 + П9](docs/hardware-tests-ru.md)

[Explore firmware execution coverage](docs/firmware-audit.md) for both
images, including both jump outcomes, ПРОГР 1 ПЕЧАТЬ and trainer PAUSE.

**The functional emulator cold-boots to a keyboard prompt and runs
unmodified programs from the manual.** After `make sources`, try
`make demo` for Figures 31 and 32 or `make play` for the console.
Enter `LIST` and then `36*8.25+35 SQR=>A00` to check memory and arithmetic.

The [logic-unit manual and OCR](docs/logic-unit.md) document the shared CPU.
See [instruction coverage](docs/isa-profile.md) for the comparison of П7
with the П10 + П9 trainer.

The [functional reconstruction](docs/functional.md) uses experimental
bytes in the damaged П7 region. Access to an unresolved byte stops the
emulator. The original dumps stay unchanged.

Play Пётр Гангнус’s 1988 magazine game with `make play PROGRAM=treasure-island`.
Enter `@06` to move right or `@02` to move down. See [cassettes and RAM](docs/media.md)
and the [1987 port engineering probe](examples/mooring/README.md).

Try `make play PROGRAM=adc` for the [two-channel ADC replay](docs/compatibility.md#two-channel-acquisition-1988).
Run `make compatibility` for the [software survey](docs/compatibility.md).
Try `make play PROGRAM=library-03` to enter the vector product example
from Д14, including its six inputs.

Try `make trainer` for the [П10/П9 programming trainer](docs/trainer.md),
including FORTRAN, ALGOL, engineering studies and calibration examples.
Run `make trainer-manual-test` for the [1986 FORTRAN manual and verified examples](docs/fortran-1986.md).
See [trainer coverage and circuit comparisons](docs/trainer-coverage.md).
Run `make convergence-report` for the [logical carry study](docs/w2.md),
strict replay of both images and [Reset matrix](docs/circuit-boot.md).

[Check RTL assertions and synthesis equivalence](formal/rtl/README.md)
with `make rtl-formal`. This suite runs without ROMs or a compiler build.

[Compare C, Rattle and RTL directly](formal/quorum/README.md) with
`make quorum-ci`. This uses a pinned executable and writes per-field
agreement and replay evidence under `build/quorum/`.

[Check C and Verilog against the formal instruction rules](formal/equivalence/README.md)
with `make equivalence`. The generated `build/equivalence/evidence/coverage.md`
indexes logic, branches, binary and packed decimal arithmetic, and memory checks by opcode.
Use `make equivalence-decimal` for the local decimal checks with firmware replay
and an exhaustive comparison of invalid inputs.

The [optional Rattle experiment](formal/rattle/README.md) checks the П3 carry
rule and its consequences for conditional branches. Run `make rattle-spec`
with AnTT to check the model independently of the executable.

## Circuit model

With X1:30 high, strict execution
stops at the first memory access on both power and Reset. The
[boot progress snapshot](docs/progress.md) separates those stops from
experimental reads, writes and projected branches.
See the [control traces](docs/control.md) and [datapath and memory notes](docs/datapath.md)
for the C and Verilog comparisons.
Run **`make boot`** for the [autonomous cold-start experiment](docs/startup.md).
The C and Verilog models agree through RAM clearing and sizing. Power
then reaches a suspect mirrored П7 region at `216A`. An independent
16 KiB reader file can be tested with `make boot P7=/path/to/read.bin`.

Use `make raw-boot-diff` to check the stop before that fetch. With
reconstructed П7, `make keyboard-integrated-diff` checks the
[integrated Verilog boot and S2 response](docs/circuit-boot.md#integrated-verilog).

Run `make p7-reconstruct` to export [sparse П7 images and test D6 placement](docs/p7.md).
Use `make p7-audit-report` for the [reconstruction sensitivity audit](docs/p7-audit.md).

Run `make hypothesis-report` for the [original-ROM trials, firmware map
and hardware capture procedure](docs/boot-trials.md). Use `make k-diff`
for the generated group K gate comparisons.
See [board evidence](docs/p6.md) and [release criteria](PLAN.md).

Run `make museum` for the [1982 archive, factory checks and guided calculation](docs/museum.md).

See [keyboard experiments and configuration comparisons](docs/behavior.md) for executable predictions, circuit limits and the research workbench.

## Reproduce

See [reproducible builds and evidence](docs/reproducibility.md) for tool checks, cached measurements and publication.

Use Git, Make, Python 3.11+ with venv, a C11 compiler and Icarus Verilog.
Install Node for the local assembler and reader tests in `make test`.
On a Mac with an older system Python pass PYTHON=/opt/homebrew/bin/python3
to make sources. The setup installs the pinned viewer's declared dependencies
in a local virtual environment.

```sh
make sources
make all
make test
make manual
make board-check    # optional, requires kicad-cli
make viewer         # original interactive viewer at http://127.0.0.1:8081
```

- `make inventory` records the submodule revisions and hashes of research inputs.
- `make schematic-index` indexes the fork's catalog using its own OCR parser.
  Run `python3 tools/archive.py search 'СчАП'` for filenames, labels and
  bounding boxes in the viewer's 0–10000 coordinate system. OCR may be wrong.
- `make rom-analysis` compares the original reads via the hardware project's
  verifier, assembles a local candidate, counts bytes and repeated sequences,
  and displays glyphs from the hardware project's table. Ambiguous letter
  pairs use the Cyrillic alternative. Unknown cells are dots.
- `python3 tools/rom.py --find 303132333435` locates digit tables.
  Address and data bit lists map each output bit to a source bit, low first.
  For example `--data-bits 1,0,2,3,4,5,6,7` swaps D0 and D1.
  Permuted outputs use build/experiment, separate from build/candidate.
- `make fetch` traces power and Reset at both X1:30 levels in
  build/candidate/fetch.csv. The experiment stops after the first
  period decision. Its external control assumptions are listed in
  [the circuit notes](docs/fetch.md).
- `make trace-diff rom-map` compares settled states and produces
  build/candidate/trace.csv and rom-map.json. Set EDGES=120 or
  BREAK_AT=0x2c7 to bound the experiment or stop before a capture.
- `make boot-trace` adds a conservative trace in build/candidate/strict.csv.
  `make boot-diff` compares both runs against the reference logic.
- `make instruction-map branch-report` separates strict and projected captures
  in instruction-map.json and writes hypothetical branch paths to branch-report.csv.
  The trials never change the normal execution profile.
- `make boot-summary` runs power followed by Reset on each machine and
  writes sequence.csv, experiments.csv, boot-summary.txt and boot-dependencies.json under
  build/candidate. Two fixtures compare explicit word coordinates with
  the candidate register-derived address. Both supply experimental inputs.
- `make boot-progress` adds `cold-start-diff` for F0–F7,
  `memory-control-diff` for AO/RSO and explicit addressing, and
  `readback-diff` for the two hypothetical read pulses. See the
  [control notes](docs/control.md) for the current stop conditions.
- `make boot-smoke` records original ROM trials separately from a synthetic
  power prefix and an isolated 02C7 branch probe. See the [experiment
  notes](docs/control.md#power-followed-by-reset) for the assumptions.
- `make electrical-diff` checks line bias, short accesses and Reset
  retention. `make memory-auto-diff` also covers CPU-driven transactions
  and `make read-consumer-diff` includes the experimental branch tests.
- `make memory-diff` checks CPU-driven stores and reads against HDL with
  synthetic ROMs using both address configurations.
- `make boot-long` gives each strict run a ten-million-edge budget and stops
  on the first missing input. The output is build/candidate/long.csv.
- `make rom-disassembly cpu-coverage` generates capture-listing.txt and
  cpu-coverage.json under build/candidate. The listing annotates only
  captured bytes and sampled operands. A question mark means an unknown bit.
- `make alu ram datapath memory` checks the arithmetic, routing and memory models.
  `make test` also exercises synthetic calls and all initial РгМ bytes.
- `make steps` compares the timing network and externally driven
  sequencer. `make signals` checks the connector map.
- `make probe` produces build/candidate/decode.csv for both X1:30 levels.
  Each row predicts the strobes **if** that byte enters РгМ. This sequential
  sweep does not distinguish code, operands or tables.
- `make cosim` compares the pinned C implementation against independent
  Verilog. For development override CORE with the directory containing p6.c.

## Sources and ownership

[Valerii Klachkov's drawings and viewer](https://github.com/vklachkov/iskra-1256-schematics)
are pinned through [Danila's fork](https://github.com/ddanila/iskra-1256-schematics).
[Hardware, reader and ROM evidence](https://github.com/radioegor146/iskra-1256)
and [DAC Emulation](https://github.com/ddanila/dac-emulation) are also submodules.
Gitlinks record the exact revisions. Generated evidence stays in build/.
Consult each upstream license and notice separately. The [recovered assembly](firmware/README.md)
contains historical machine code with modern commentary. Raw dumps, generated
listings and scanned manuals remain outside this repository.

## 005-33 cassette research

[Run the timed П12 controller](docs/p12.md) with `make cassette-physical-test`.
After fetching the recordings, `make cassette-physical-report` checks
WAV-derived pulses against the ROM, RTL and recovered files.

[Record, inspect and recover synthetic CRB waveforms](docs/cassette.md).
Run `make cassette-test` with NumPy installed for the seven ROM replays.
Load the [recovered П7 programs and text](captures/cassettes/recovered/) directly.
Download and verify the [original cassette recordings](captures/cassettes/)
with `make cassette-fetch` (optional, 909 MB, requires Git LFS).

## 007-30 keyboard

`make keyprobe` uses the pinned C device to select address 01, arm a read
with command D and poll status 4 for each of the first 16 contacts. It
finds candidate translation tables in the ROM and looks up the contacts
S3, S13 and S4 (2+3). The host performs the table lookup. There is no
emulated arithmetic or CRT output yet.

See the [keyboard manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=5)
pp. 6–9 and 16–19. The contact numbers follow the appendix.
Drawing 3.040.261 exchanges S108 and S111 relative to the appendix for
Reset and Рус/лат. Preserve this distinction in a future physical adapter.

Run `make undocumented` for the [undocumented opcode investigation](docs/undocumented.md).
The extended sequence and SAT checks (`make undocumented-deep`) and
the full CPU accuracy report also require Yosys. Both engines execute
244 documented bytes and six inferred aliases. Six remain guarded.
Run `make alias-replay` to compare one-site firmware overlays on both engines.

## Native firmware research

Run `make isa-profile` for the offline examples. The native tools and the
browser exporter use the same keyboard streams from `build/workloads.json`.
For the full research baseline, prepare both [workbook readings](docs/compatibility.md#analytical-chemistry-workbook-1993)
and run `make compatibility FETCH=1` for the community listing. The catalog
checks the restored inputs against their pinned digests.

Use `make firmware-search` to explore inputs on the fast C core and replay
retained candidates on the circuit model. Run `make firmware-audit-report`
to verify the checked-in evidence or `make firmware-reader` to build the
annotated traces. These targets select the restored catalog automatically.
The assembler and reader use Node locally. See the [audit guide](docs/firmware-audit.md#run-the-investigation)
for reproduction and [DAC publication](docs/firmware-audit.md#publish-to-dac).

## Museum browser build

[Play Iskra at DAC](https://ddanila.github.io/dac/iskra-1256.html).
With WASI SDK 34 and Node installed, run
`make check-browser WASI_CC=/path/to/wasi-sdk/bin/clang`.
This builds the pinned C core with the guarded image and compares the
browser screen and cursor with the native machine at every standard keyboard wait.
See [БОСГИ](docs/bosgi.md) for the raster comparison, character atlas and
the partial Д15 display diagnostic.
For the DAC release, prepare the [restored inputs](#native-firmware-research)
and add `RESTORED=1` to the check-browser command.
Run [`make cpu-accuracy-export`](docs/accuracy.md) with the same options. This includes
[standalone circuit boots](docs/circuit-boot.md) and startup trials, plus the
[parallel catalog regression](docs/circuit-boot.md#whole-library-regression).
Copy `accuracy.json`, `bosgi.svg`, `island.tap`, `iskra.wasm`, `machine.json` and `NOTICE.txt` from `build/browser/` to
the museum's `public/iskra-1256/` after committing the source and rebuilding.
The JSON records revisions, keyboard and character maps, worked sessions
and the module digest. The generated header stays local.

## Machine code

[Write your first program](docs/assembly.md) · [Instruction reference](docs/assembly-reference.md) · [Open the lab](https://ddanila.github.io/dac/iskra-1256.html?lesson=02-count#machine-code)

Use `make asm-test` to check the native tools and `make check-browser`
with the WASI compiler to compare the 19 lessons. Run
`.venv/bin/python -m pip install Markdown` and `make asm-reference` to
regenerate the opcode tables and the printable DAC guide. The browser
export supplies `iskra-toolchain.js` and the firmware listings supply
`iskra-flow.json` for DAC’s worker. Keep both with the corresponding
Wasm build and manifest.

[Four photographed game listings and restoration notes](docs/games.md)
cover Очко, table tennis, Питон и мыши and Тараканьи бега.
