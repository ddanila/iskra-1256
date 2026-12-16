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
