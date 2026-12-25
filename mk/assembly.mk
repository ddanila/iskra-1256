.PHONY: asm-reference
asm-reference: assembler
	$(PY) tools/asm_reference.py

.PHONY: firmware-trace firmware-inventory firmware-compare firmware-assemble firmware-analyze firmware-verify firmware-docs firmware-report
firmware-trace: isa-profile
	$(PYTHON) -m tools.firmware_trace
firmware-inventory: firmware-trace
	$(PYTHON) -m tools.recovery inventory
firmware-compare: firmware-inventory
	$(PYTHON) -m tools.recovery compare
firmware-assemble: assembler
	$(PYTHON) -m tools.recovery assemble
firmware-verify: firmware-assemble browser
	node tools/check-recovery.mjs
firmware-analyze: firmware-compare assembler
	$(PYTHON) -m tools.recovery analyze
firmware-docs: firmware-analyze
	@echo "See build/semantic/{p7,trainer}/reference.md"
firmware-report: firmware-docs firmware-assemble
	$(PYTHON) -m tools.journeys

# Keep the trainer research workload separate from the historical ISA baseline.
TRAINER_SEED ?= 1256
TRAINER_COUNT ?= 512
.PHONY: trainer-test trainer-coverage trainer-search trainer-diff trainer-diff-smoke trainer-report
test: trainer-test trainer-manual-test
trainer-test trainer-search trainer-diff trainer-diff-smoke: terminal
trainer-search trainer-diff trainer-diff-smoke: assembler
trainer-coverage trainer-report: firmware-analyze
trainer-diff trainer-diff-smoke trainer-report: circuit-library-tools
trainer-test trainer-search trainer-coverage trainer-diff trainer-diff-smoke trainer-report:
	$(PYTHON) -m tools.trainer_coverage $(patsubst trainer-%,%,$@) --jobs $(CIRCUIT_JOBS) --seed $(TRAINER_SEED) --count $(TRAINER_COUNT) $(if $(TRAINER_CORPUS),--corpus "$(TRAINER_CORPUS)")

.PHONY: trainer-manual-test trainer-manual-report trainer-manual-diff
trainer-manual-test trainer-manual-report trainer-manual-diff: terminal keyprobe
trainer-manual-diff: circuit-library-tools
trainer-manual-test trainer-manual-report trainer-manual-diff:
	$(PYTHON) -m tools.trainer_manual --jobs $(CIRCUIT_JOBS) $(if $(filter trainer-manual-diff,$@),--circuit)
