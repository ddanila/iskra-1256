# Reproducing a measurement

Run `make doctor` to see which tools and generated inputs are available.
Use `make test-fast` for edit cycles and `make test` before publishing. The
latter includes the longer startup and device comparisons. Both can run in
parallel, for example `make -j6 test`.

Both suites require Yosys and Icarus Verilog.
After changing C code here or in the core, run `make -j6 test-sanitize`. It
repeats the suite and stops at the first invalid memory access or undefined
operation, which a matching trace can hide. After changing Python, run `make lint`.

| Optional tool | Needed for |
|---|---|
| KiCad (`kicad-cli`) | `make board-check` |
| AnTT | `make rattle-spec` |
| NumPy | `make cassette-test`. The [П12 archive checks](p12.md#reproduce-the-checks) also need SciPy |
| Git LFS | `make cassette-fetch`, 909 MB of audio |
| WASI SDK | [browser builds](../README.md#museum-browser-build) |
| `Markdown` in `.venv` | `make asm-reference` |

To test a development core, set `CORE` to the directory containing `p6.c`.

## Continuous integration

The [workflows](../.github/workflows/) select checks by changed path.
A Markdown change runs the documentation checks. Executable ISA sources
also trigger the ISA audit. Other changes run lint and `make test-fast`.
The [routing checks](../.github/check_routes.py) exercise representative
push and pull request paths with PyYAML.

| When | Checks to reproduce locally |
|---|---|
| Trainer inputs or tools | `make trainer-diff-smoke firmware-cassette-smoke` |
| Tape or display | `make p12-fidelity-test bosgi-timing-test factory-scan-test` |
| CPU and proof inputs | `make equivalence-ci quorum-ci rtl-formal-ci` with the [prebuilt tools](../formal/equivalence/README.md#reproduce) |
| ISA | `make isa isa-audit-report` |
| Nightly | `make test`, `make test-sanitize`, `make trainer-diff firmware-cassette-verify`, `make bosgi-timing-report cassette-physical-test` and the full standalone equivalence report |

On Saturdays the regression also checks selectors and control flow.
On Mondays the trainer searches an additional corpus, checks it with
the fixed deck and exercises timing. Manual trainer verification includes
this search. Manual peripheral verification uses synthetic tapes unless
you select **archive** to download and check the WAV transfers.

The trainer smoke reports are `build/trainer-coverage/smoke.json` and
`build/firmware-cassette/p12-smoke.json`. Full comparisons keep their
own filenames. Job summaries identify skipped steps and failed proof
cases. Download the evidence within seven days. Only push and pull
request runs supersede earlier runs for the same workflow and ref.

## Strict circuit experiments

These targets write to `build/`, mostly under `build/candidate/`.
Strict and projected results stay in separate columns or files. The trials
never change the normal execution profile.

| Question | Target |
|---|---|
| Where do power and Reset stop, and on which input? | `make boot-progress boot-summary` |
| Does a strict run get further with a ten-million-edge budget? | `make boot-long` |
| Which bytes were captured as instructions or operands? | `make rom-disassembly cpu-coverage` |
| Which captures are strict and which are projected? | `make instruction-map branch-report` |
| What would each byte strobe **if** it entered РгМ? | `make probe` |
| How do line bias, short accesses and Reset retention behave? | `make electrical-diff` |

`make trace-diff rom-map` accepts `EDGES=120` or `BREAK_AT=0x2c7` to bound the
run or stop before a capture. The `make probe` sweep does not distinguish code,
operands or tables.

To test another ROM read or address order, use `tools/rom.py`. Address and data
bit lists map each output bit to a source bit, low first, so
`--data-bits 1,0,2,3,4,5,6,7` swaps D0 and D1. `--find 303132333435` locates
digit tables. To find a signal on the drawings, run
`python3 tools/archive.py search 'СчАП'`. It searches OCR text, which may be wrong.

## Reusing observations

Integrated RTL coverage, the combined discovery baseline, the firmware audit,
the П7 report and the full compatibility report have sidecars ending in
`.evidence.json`. Each records the producing revision, tool versions, input
hashes, options and output digest. The source hashes exclude Markdown and the
parent commit, so editing prose does not invalidate a measurement.

Run `make evidence-check` to diagnose incompatible measurements. A report
without provenance cannot establish what ran, so regenerate it:

- `make rtl-coverage-verify` for program coverage
- `make rtl-verify` for integrated coverage
- `make rtl-extended-verify` for the extended baseline

Preserve the original options and catalog when comparing a historical result,
and keep separate builds for different catalogs.

Cached C programs record the headers each translation unit used. Run
`make test-incremental` after adding a cached executable or changing build rules.

Run `make publication-check` before exporting. It requires a clean checkout at
the committed revision, which keeps local experiments out of an exhibit.
