# Rerun the whole suite with memory and undefined-behavior checks in the C programs.
# A different CC rebuilds every cached program, both here and on the next normal run.
SANITIZE = -g -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
.PHONY: lint test-sanitize
lint:
	$(if $(VENV),$(VENV)/)ruff check tools tests cosim
# These programs run once and leave their memory to the system at exit.
test-sanitize:
	ASAN_OPTIONS=detect_leaks=0 $(MAKE) test CC="$(CC) $(SANITIZE)"

.PHONY: docs-check doctor evidence-check publication-check test-fast test-incremental
docs-check:
	$(PYTHON) -m tools.docs_check
doctor:
	$(PYTHON) -m tools.evidence doctor
evidence-check:
	$(PYTHON) -m tools.evidence check
publication-check:
	$(PYTHON) -m tools.evidence publish

test-incremental: build/k-trace build/startup-edges build/keyboard-edges $(TRAINER_RTL)/vectors
	$(PYTHON) -m tools.check_incremental

test-fast: docs-check cosim alu ram asm-test reader-test test-incremental
	$(PYTHON) -m unittest discover -s tests -p test_docs_check.py
	$(PYTHON) -m unittest discover -s tests -p test_research_build.py
	$(PYTHON) -m unittest discover -s tests -p test_evidence.py

# Changes to simulator options also invalidate generated models.
build/keyboard.vvp build/keyboard8.vvp build/keyboard-timed.vvp build/startup-integrated.vvp \
build/startup-cases.vvp build/guarded-cases.vvp $(TRAINER_RTL)/console.vvp \
$(TRAINER_RTL)/media.vvp $(TRAINER_RTL)/peripherals.vvp $(P12)/check.vvp \
$(TRAINER_RTL)/obj/Vstartup_integrated $(TRAINER_RTL)/obj8/Vstartup_integrated \
$(TRAINER_RTL)/obj-timed/Vstartup_integrated $(BATCH_RTL) $(PROFILE_RTL) $(NEXT_RTL): mk/rtl.mk mk/reader.mk mk/native.mk mk/media.mk

.PHONY: research-status research-check
research-status research-check:
	$(PYTHON) -m tools.research_status $(if $(filter research-check,$@),--check)
test-fast: research-check

CONFIDENCE_BUDGET ?= 0
CONFIDENCE_SEED ?= 1256
CONFIDENCE_TARGETS = $(addprefix p7-confidence-,smoke search verify report)
.PHONY: $(CONFIDENCE_TARGETS)
p7-confidence-verify p7-confidence-report: circuit-library-tools
$(CONFIDENCE_TARGETS): p7-audit-baseline
	$(PYTHON) -m tools.p7_confidence $(@:p7-confidence-%=%) --jobs $(AUDIT_JOBS) --budget $(CONFIDENCE_BUDGET) --seed $(CONFIDENCE_SEED) $(if $(ADDRESS),--address $(ADDRESS))

BEHAVIOR = $(foreach group,defects configuration,$(addprefix $(group)-,smoke search verify report))
.PHONY: $(BEHAVIOR)
configuration-verify configuration-report: circuit-matrix
$(filter %-verify %-report,$(BEHAVIOR)): circuit-library-tools
$(BEHAVIOR): functional trainer workload-catalog
	$(PYTHON) -m tools.behavior $@ --jobs $(CIRCUIT_JOBS)

.PHONY: research-proof
research-proof:
	mkdir -p build/research
	sed -n '/^module p2_address(/,/^endmodule/p' rtl/memory.sv >build/research/address.sv
	yosys -ql build/research/proof.log -p 'read_verilog -sv -DISKRA_RESOLVED rtl/p6.sv build/research/address.sv rtl/alu.sv rtl/datapath.sv rtl/flags.sv formal/rtl/research.sv; prep -top research_miter -flatten; sat -verify -prove mismatch 0 -show-inputs -dump_json build/research/counterexample.json'

.PHONY: research-selectors
research-selectors: trainer-rom-audit
	$(MAKE) trainer-rom-prove
	$(PYTHON) -m tools.selector_report

.PHONY: trainer-relocation-verify
trainer-relocation-verify: trainer circuit-library-tools
	$(PYTHON) -m tools.relocation --jobs $(CIRCUIT_JOBS)

.PHONY: branch-controls-verify
branch-controls-verify: functional trainer circuit-library-tools
	$(PYTHON) -m tools.branch_controls

# Write the notice from docs/attribution.md at the top of each program.
.PHONY: credits credits-check
credits:
	$(PYTHON) -m tools.credits
credits-check:
	$(PYTHON) -m tools.credits --check
test-fast: credits-check
