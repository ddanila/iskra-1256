# Iskra-1256 research

Keep the submodules pinned. Changes to drawings and OCR belong in the
schematics fork. Changes to the portable C components belong in dac-emulation.
Keep this repository for original research, reference logic and comparison tools.
Use build/ for generated evidence, ROMs and exports. Keep observations separate
from interpretation and identify the drawing variant behind a signal name.
Run make test for the native and HDL checks.

Commit and push the core in dac-emulation, then update the gitlink here
before pushing harness changes that need it. Keep scripts that produce
evidence in tools/ or cosim/. Anything under build/ may be deleted.
Record each new unknown as a row in docs/open-questions.md.

## Firmware coverage and presentation

Run coverage searches with the fast native C core in dac-emulation. Keep
workload generation and analysis here. Replay retained discoveries on the
circuit model before using them to revise the assembly. Preserve the inputs
so others can reproduce the evidence.

Keep DAC and browser builds out of the per-candidate search loop. The
current [audit workflow](docs/firmware-audit.md) still uses the browser
catalog during setup. Treat DAC as an essential part of presenting the
research. When significant findings are verified, update its coverage
maps, source links and replayable examples together.
