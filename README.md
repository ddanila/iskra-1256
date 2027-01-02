# Iskra-1256

Hardware and firmware reconstruction of the Soviet desktop computer
Искра-1256, for Danila’s Archive of Computing.

A [functional emulator](docs/functional.md) cold-boots both firmware images,
the П7 calculator and the П10 + П9 ALGOL/FORTRAN trainer, and runs unmodified
programs from the manuals. Independent C and Verilog
[circuit models](docs/circuit-boot.md) check it.

Read the [П7 programming book project](book/README.md) for the original machine.

**The П7 image is partly reconstructed.** Both available reads have a stuck
address line, so [part of the ROM is experimental](docs/p7.md). Access to an
unresolved byte stops the emulator. The [strict circuit model](docs/control.md),
which assumes nothing about undrawn or released signals, stops at the first
memory access with X1:30 high.

[Play it in the browser](https://ddanila.github.io/dac/iskra-1256.html), or
[set up a checkout](#reproduce) and run:

```sh
make demo                          # Figures 31 and 32 of the manual
make play                          # П7 console: LIST, then 36*8.25+35 SQR=>A00
make play PROGRAM=treasure-island  # 1988 magazine game: @06 right, @02 down
make trainer                       # ALGOL 60 and FORTRAN IV
```

## Documentation

**The machine**

- [Instruction set manual](isa/README.md) with a [Lean 4 model](isa/lean/Iskra/Step.lean) ·
  [PDF, offline HTML and reference card](https://github.com/ddanila/iskra-1256/releases/tag/isa-v0.2.2)
- [Русское издание](isa/ru/README.md) · [PDF](https://github.com/ddanila/iskra-1256/releases/download/isa-v0.2.2/iskra-isa-ru.pdf) ·
  [памятка](https://github.com/ddanila/iskra-1256/releases/download/isa-v0.2.2/iskra-card-ru.pdf)
- [Logic-unit manual](docs/logic-unit.md), [datapath and memory](docs/datapath.md),
  [control](docs/control.md), [control signals](docs/control-signals.md), [flags](docs/flags.md), [undocumented opcodes](docs/undocumented.md)
- [Keyboard](firmware/keyboard.md), [БОСГИ display](docs/bosgi.md),
  [005-33 cassette](docs/cassette.md) and its [П12 controller](docs/p12.md)
- [Tape slots and experimental screen timing](docs/scanout.md)
- [Alternate processor drawings](docs/revision.md), [analog converter](docs/conversion.md)
- [Films from cassette and the experimental video ROM](docs/video-feasibility.md) · [credits](NOTICE.md)

**Firmware**

- [Recovered assembly and chapters](firmware/README.md)
- [Which ROM bytes ran](docs/firmware-audit.md), [the trainer ROM](docs/trainer-rom.md)
- [П7 recovery](docs/p7.md) and its [sensitivity audit](docs/p7-audit.md)

**Programming and software**

- [FAST native compiler and benchmarks](docs/fast.md)
- [A first-person dungeon in FAST](docs/dungeon.md)
- [Keyboard programming and interpreter benchmarks](docs/interactive.md)
- [UnHarvard writable program memory and circuit simulation](docs/unharvard.md)
- [Write your first program](docs/assembly.md), [instruction reference](docs/assembly-reference.md)
- [Trainer](docs/trainer.md) and the [1986 FORTRAN manual](docs/fortran-1986.md)
- [Games to play in the browser](https://ddanila.github.io/dac/iskra-games.html)
  and their [rules and typing guides](docs/distribution.md)
- [Software survey](docs/compatibility.md), [photographed games](docs/games.md),
  [cassettes and RAM](docs/media.md), [recovered tapes](captures/cassettes/recovered/),
  [Электроника-60 exchange programs](captures/rostov/README.md),
  [a photographed emitter program](captures/izluchatel/README.md)

**Historical research**

- [Literature and source guide](docs/literature.md) · [Публикации о применении «Искры»](docs/literature-ru.md)
- [Искра in Информатика и образование and МПСС](docs/ino.md) · [Magazine workshop](docs/workshop.md) · [School lab](https://ddanila.github.io/dac/iskra-school.html)
- [Iskra 125 (1250) and 1256 language comparison](docs/iskra125.md) · [Сравнение языков](docs/iskra125-ru.md)
- [Programs from the Iskra 125 (1250) manual, side by side with the 1256](docs/iskra125-programs.md) · [Программы из инструкции](docs/iskra125-programs-ru.md)
- [Card search on the Iskra 1251, 1978](docs/iskra1251.md) · [Поиск по карточкам](docs/iskra1251-ru.md)
- [1982 museum archive](docs/museum.md)

**Verification**

- [CPU comparison](docs/accuracy.md), [circuit boots](docs/circuit-boot.md),
  [keyboard experiments](docs/behavior.md)
- Formal checks: [instruction rules](formal/equivalence/README.md), [RTL](formal/rtl/README.md),
  [C, Rattle and RTL](formal/quorum/README.md), [carry rule](formal/rattle/README.md)
- [Проверки на реальных машинах](docs/hardware-tests-ru.md)

[The roadmap](PLAN.md) and [open questions](docs/open-questions.md) say what remains.

## Reproduce

You need Git, Make, Python 3.11+ with venv, a C11 compiler, Icarus Verilog
and Node. On a Mac with an older system Python, pass
`PYTHON=/opt/homebrew/bin/python3` to the first `make sources`. Later targets use
the Python and the pinned Z3 that it installs in `.venv`.

```sh
make sources    # submodules and a local virtual environment
make doctor     # which tools and inputs are available
make -j6 test
make viewer     # schematics at http://127.0.0.1:8081
```

Each document names the command behind its findings. Generated evidence goes to
`build/`. See [reproducing a measurement](docs/reproducibility.md) for the
optional tools, strict circuit experiments and cached evidence.

### Native firmware research

Targets that take `RESTORED=1` need the full workload catalog,
`build/workloads.json`. Prepare both [workbook readings](docs/compatibility.md#analytical-chemistry-workbook-1993),
then run `make compatibility FETCH=1` for the community listing. The catalog
checks the restored inputs against pinned digests. The
[audit guide](docs/firmware-audit.md#run-the-investigation) continues from there.

### Museum browser build

With WASI SDK 34 and Node installed, run
`make check-browser WASI_CC=/path/to/wasi-sdk/bin/clang`. It compares the
browser screen and cursor with the native machine at every standard keyboard wait.

For a DAC release:

1. Prepare the [restored inputs](#native-firmware-research) and commit the source.
2. Run `make check-browser` and [`make cpu-accuracy-export`](docs/accuracy.md)
   with `RESTORED=1` and the same `WASI_CC`.
3. Copy `accuracy.json`, `bosgi.svg`, `island.tap`, `iskra.wasm`, `machine.json`
   and `NOTICE.txt` from `build/browser/` to DAC’s `public/iskra-1256/`.
4. For the machine-code lab, also copy `iskra-toolchain.js` and the
   `iskra-flow.json` from the firmware listings. Keep both with the matching
   Wasm build and manifest.

Firmware maps have [their own export](docs/firmware-audit.md#publish-to-dac).

## Sources and ownership

This is a modern project about a machine of the 1980s. New programs, tools
and documents are © LLM, Danila Sukharev, 2026. Period programs and manuals
belong to their authors. [Who made what, and when](docs/attribution.md)
credits each one, and every artifact carries its own notice.

Submodules pin [Valerii Klachkov's drawings and viewer](https://github.com/vklachkov/iskra-1256-schematics)
through [Danila's fork](https://github.com/ddanila/iskra-1256-schematics), the
[hardware, reader and ROM evidence](https://github.com/radioegor146/iskra-1256)
and [DAC Emulation](https://github.com/ddanila/dac-emulation). Consult each
upstream license separately.

The [recovered assembly](firmware/README.md#provenance) contains historical
machine code with modern commentary. Raw dumps, generated listings and scanned
manuals stay outside this repository.
