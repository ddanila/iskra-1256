# Reproducing a measurement

Run `make doctor` to see which tools and generated inputs are available.
Use `make test-fast` for edit cycles and `make test` before publishing. The
latter includes the longer startup and device comparisons. Both can run in
parallel, for example `make -j6 test`. Each file of unit tests is a target of its own, such
as `make unit-fast_self`. Build what it needs with `make test` or the target of its subject.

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

On pushes to main and pull requests, Markdown changes run
`make docs-check research-check`. Changes to other files run lint,
the [workflow routing check](../.github/check_routes.py) and
`make -j6 test-fast research-proof`. A mixed change runs both jobs.
A newer push to the same ref cancels the previous automatic run.

Use **Actions → Run workflow** for deeper checks. There are no scheduled
runs. Choose the [workflow](../.github/workflows/) for the claim you
want to verify before publishing.

| Manual workflow | What to run locally |
|---|---|
| Documentation | `make docs-test` for executable examples and manual tests |
| Native and HDL regression | `make test` and `make test-sanitize`, plus display, tape and control flow checks. Select **compiler** for [self-compilation on RTL](unharvard.md#what-it-takes). |
| Trainer verification | `make trainer-diff-smoke firmware-cassette-smoke`. Select **extended** for cassette replay, corpus search and timing checks. |
| Iskra peripheral checks | `make p12-fidelity-test bosgi-timing-test factory-scan-test`. Select **extended** for synthetic tape replay or **archive** for recorded WAVs. |
| Iskra equivalence, three-way verification and RTL assertions | `make equivalence-ci quorum-ci rtl-formal-ci` with the [prebuilt tools](../formal/equivalence/README.md#reproduce). Equivalence and RTL assertions offer **extended** proofs. |
| Iskra ISA | `make isa isa-audit-report` or select **exhaustive** for `make isa-audit-all`. |

Job summaries identify skipped steps and failed proof cases. Download
the evidence within seven days.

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
