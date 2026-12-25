# Iskra-1256 research

Keep the submodules pinned. Changes to drawings and OCR belong in the
schematics fork. Changes to the portable C components belong in dac-emulation.
Keep this repository for original research, reference logic and comparison tools.
Use build/ for generated evidence, ROMs and exports. Keep observations separate
from interpretation and identify the drawing variant behind a signal name.
Run make -j6 test for the native and HDL checks, make test-sanitize after
changing C and make lint after changing Python.

Commit and push the core in dac-emulation, then update the gitlink here
before pushing harness changes that need it. Keep scripts that produce
evidence in tools/ or cosim/. Anything under build/ may be deleted.
Record each new unknown as a row in docs/open-questions.md.

## Firmware coverage and presentation

Run coverage searches with the fast native C core in dac-emulation. Keep
workload generation and analysis here. Replay retained discoveries on the
circuit model before using them to revise the assembly. Preserve the inputs
so others can reproduce the evidence.

Iskra owns the research. Keep native profiling, search, circuit replay,
Verilog checks, firmware analysis and reports runnable without a DAC checkout,
browser artifacts, WASI or WebAssembly. Use `build/workloads.json` for shared
inputs. Node may run local assembler and trace checks. Keep browser digests
and display verification in explicit export targets.

DAC is the human workbench and museum. Publish verified findings with
`make firmware-export` from a committed revision. Update coverage maps,
source links and replayable examples together. See the [audit workflow](docs/firmware-audit.md).

## Documentation

Write for someone trying to understand or reproduce the machine’s behavior.
Explain decisions, evidence, uncertainty and how to verify a claim. Keep
addresses, limits, worked values and measurements that explain a finding.
For a historical comparison, identify the revision or workload.

Describe the current state. Keep an old version, a rejected experiment or a
fixed fault only when its result still teaches the reader something. Git
history keeps the rest.

Do not restate what a recipe, flag, output column or listing already shows.
Give the one command that reproduces a finding and link to the tool. Tell
each finding in one document and link to it from the others. List a new
firmware chapter in firmware/README.md, and make other documents reachable
from README.md. Run make docs-check after editing prose.

Keep changing inventories and progress totals in generated reports. Link
to the source, command or DAC view instead of copying counts of routines,
tests, sessions, labels or coverage into prose. Check consistency in code.
Adding a routine, test or replay should only need a documentation edit
when it changes what a reader needs to know or do.

## Working on main

Work directly on `main` by default. Keep commits scoped to the task and
preserve concurrent work. Use a separate branch only when the user asks
or a specific, exceptional need requires isolation.
