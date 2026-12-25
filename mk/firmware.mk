.PHONY: firmware-expanded
firmware-grammar: firmware-report trainer-report
	$(PYTHON) -m tools.recovery_probes
	$(PYTHON) -m tools.algorithm_paths

	$(PYTHON) -m tools.interpreters

.PHONY: firmware-grammar firmware-layouts firmware-semantic
firmware-layouts: firmware-grammar
	$(PYTHON) -m tools.interpreters --layouts
.PHONY: firmware-numerics
firmware-numerics: firmware-layouts
	$(PYTHON) -m tools.numerics
firmware-semantic: firmware-numerics
firmware-expanded: firmware-semantic

build/functional/dictionary: cosim/dictionary.c cosim/contact_schedule.h cosim/trainer.h cosim/daro.h cosim/p12_trial.h cosim/device_option.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p build/functional
	$(native_build) $(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

.PHONY: firmware-cassette-smoke
firmware-cassette-smoke: functional circuit-library-tools
	$(PYTHON) -c 'from tools.trainer import prepare; prepare()'
	$(PYTHON) -m tools.trainer_block --smoke --jobs $(CIRCUIT_JOBS)

.PHONY: firmware-cassette-search firmware-cassette-verify
firmware-cassette-verify: circuit-library-tools
firmware-cassette-search firmware-cassette-verify: functional
	$(PYTHON) -c 'from tools.trainer import prepare; prepare()'
	$(PYTHON) -m tools.trainer_cassette $(if $(filter firmware-cassette-verify,$@),--verify)
	$(if $(filter firmware-cassette-verify,$@),$(PYTHON) -m tools.trainer_block --jobs $(CIRCUIT_JOBS))

.PHONY: p7-slices
p7-slices: functional circuit-library-tools
	$(PYTHON) -m tools.p7_slices

.PHONY: firmware-dictionary
firmware-dictionary: build/functional/dictionary
	$(PYTHON) -c 'from tools.trainer import prepare; prepare()'
	$(PYTHON) -m tools.dictionary

.PHONY: firmware-words firmware-word-search
firmware-words firmware-word-search: functional build/functional/dictionary
	$(PYTHON) -c 'from tools.trainer import prepare; prepare()'
	$(PYTHON) -m tools.firmware_words $(if $(filter firmware-word-search,$@),--target "$(TARGET)")

.PHONY: firmware-completion
firmware-completion: functional
	$(PYTHON) -m tools.completion

# Keep the historical catalog separate from the additional audit witnesses.
FIRMWARE_SEED ?= 1256
FIRMWARE_COUNT ?= 2048
.PHONY: firmware-audit firmware-search firmware-audit-verify firmware-audit-report
firmware-search: firmware-trace circuit-library-tools
firmware-audit firmware-audit-verify: trainer-coverage circuit-library-tools build/functional/dictionary
firmware-audit:
	$(PYTHON) -m tools.firmware_audit --baseline --jobs $(CIRCUIT_JOBS)
firmware-search:
	$(PYTHON) -m tools.firmware_search --seed $(FIRMWARE_SEED) --count $(FIRMWARE_COUNT) --jobs $(CIRCUIT_JOBS)
firmware-audit-verify:
	$(PYTHON) -m tools.firmware_audit --jobs $(CIRCUIT_JOBS)
firmware-audit-report: firmware-audit-verify
	@echo "See build/firmware-audit/{p7,trainer}/report.md"

.PHONY: firmware-export p7-audit-export cpu-accuracy-export
