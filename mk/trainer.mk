PERMUTE = build/trainer-permute
$(PERMUTE)/runner: cosim/trainer_permute.c cosim/trainer_arithmetic.h cosim/trainer.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(PERMUTE)
	$(native_build) $(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

.PHONY: trainer-permute trainer-permute-smoke trainer-permute-verify trainer-permute-bench trainer-permute-report
trainer-permute-verify: circuit-library-tools
trainer-permute trainer-permute-smoke trainer-permute-verify trainer-permute-bench trainer-permute-report: $(PERMUTE)/runner
	$(PYTHON) -m tools.trainer_permute $@ --jobs $(CIRCUIT_JOBS)
test: trainer-permute-smoke

ARITH_TARGETS = trainer-arithmetic trainer-arithmetic-smoke trainer-arithmetic-verify trainer-arithmetic-bench trainer-arithmetic-report
.PHONY: $(ARITH_TARGETS)
trainer-arithmetic-verify: circuit-library-tools terminal
$(ARITH_TARGETS): $(PERMUTE)/runner
	$(PYTHON) -m tools.trainer_arithmetic $@ --jobs $(CIRCUIT_JOBS)
test: trainer-arithmetic-smoke

# Local trainer evidence. The reviewed reader archive is a separate, expensive prerequisite.
TRAINER_ROM = build/trainer-rom
TRAINER_FUZZ = build/trainer-fuzz
$(TRAINER_ROM)/probe: cosim/trainer_rom.c cosim/trainer.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(TRAINER_ROM)
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

.PHONY: trainer-rom-audit trainer-rom-gaps trainer-rom-search trainer-rom-mutations trainer-rom-verify trainer-rom-report
trainer-rom-audit: terminal
	$(PYTHON) -m tools.trainer_rom audit --jobs $(CIRCUIT_JOBS)
trainer-rom-gaps: trainer-permute-smoke
	$(PYTHON) -m tools.trainer_rom gaps
trainer-rom-search: terminal $(TRAINER_ROM)/probe
	$(PYTHON) -m tools.trainer_rom search
trainer-rom-mutations: circuit-library-tools
	$(PYTHON) -m tools.trainer_rom mutations
trainer-rom-verify: terminal trainer-permute-smoke $(TRAINER_ROM)/probe circuit-library-tools trainer-rom-smoke
	$(PYTHON) -m tools.trainer_rom verify --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_reach
	$(PYTHON) -m tools.trainer_context
	$(PYTHON) -m tools.trainer_explore targets --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_closure peripherals
	$(PYTHON) -m tools.trainer_media_roles --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_routes --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_keyboard_routes --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_dispatch
	$(PYTHON) -m tools.trainer_closure close
trainer-rom-report:
	$(PYTHON) -m tools.trainer_rom report

$(TRAINER_ROM)/explorer: cosim/trainer_explore.c cosim/trainer.h cosim/contact_schedule.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(TRAINER_ROM)
	$(native_build) $(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

$(TRAINER_ROM)/certificate: cosim/trainer_certificate.c cosim/trainer.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(TRAINER_ROM)
	$(native_build) $(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

TRAINER_ROM_COUNT ?= 4096
TRAINER_ROM_SEED ?= 1256
TRAINER_ROM_KIB ?= 4
.PHONY: trainer-rom-explore trainer-rom-targets trainer-rom-prove trainer-rom-closure trainer-rom-smoke trainer-rom-export
TRAINER_ENGINES = $(TRAINER_ROM)/context-check $(TRAINER_ROM)/media-search $(TRAINER_ROM)/explorer $(TRAINER_ROM)/certificate $(TRAINER_FUZZ)/probe
trainer-rom-smoke: $(TRAINER_ENGINES)
	$(PYTHON) -m unittest discover -s tests -p test_trainer_closure.py
trainer-rom-explore: $(TRAINER_ROM)/explorer terminal circuit-library-tools
	$(PYTHON) -m tools.trainer_explore explore --jobs $(CIRCUIT_JOBS) --ram $(TRAINER_ROM_KIB) --count $(TRAINER_ROM_COUNT) --seed $(TRAINER_ROM_SEED)
trainer-rom-targets: $(TRAINER_ROM)/explorer terminal circuit-library-tools
	$(PYTHON) -m tools.trainer_explore targets --jobs $(CIRCUIT_JOBS) --ram $(TRAINER_ROM_KIB)
trainer-rom-prove: $(TRAINER_ROM)/certificate $(TRAINER_ROM)/context-check
	$(PYTHON) -m tools.trainer_reach
	$(PYTHON) -m tools.trainer_context
trainer-rom-closure: trainer-rom-prove terminal circuit-library-tools
	$(PYTHON) -m tools.trainer_closure peripherals
	$(PYTHON) -m tools.trainer_media_roles --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_routes --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_keyboard_routes --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_dispatch
	$(PYTHON) -m tools.trainer_closure close
trainer-rom-export: publication-check terminal $(TRAINER_ROM)/certificate $(TRAINER_ROM)/context-check
	$(PYTHON) -m tools.trainer_closure export

$(TRAINER_ROM)/media-search: cosim/trainer_media.c cosim/trainer.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(TRAINER_ROM)
	$(native_build) $(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

$(TRAINER_ROM)/context-check: cosim/trainer_context.c cosim/trainer.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(TRAINER_ROM)
	$(native_build) $(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

.PHONY: trainer-rom-media-search trainer-rom-routes
trainer-rom-media-search: terminal $(TRAINER_ROM)/media-search circuit-library-tools
	$(PYTHON) -m tools.trainer_media_search --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_media_search --program --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_routes --discover --jobs $(CIRCUIT_JOBS)

trainer-rom-routes: terminal circuit-library-tools
	$(PYTHON) -m tools.trainer_routes --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_keyboard_routes --jobs $(CIRCUIT_JOBS)
	$(PYTHON) -m tools.trainer_dispatch

TRAINER_SYMBOLIC = build/trainer-symbolic
$(TRAINER_SYMBOLIC)/probe: cosim/trainer_symbolic.c cosim/trainer.h cosim/contact_schedule.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(TRAINER_SYMBOLIC)
	$(native_build) $(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

# These build the engines that the trainer unit tests otherwise skip.
test: $(TRAINER_ENGINES) trainer-symbolic-smoke

TRAINER_SYMBOLIC_COMMANDS = smoke baseline trace solve search verify pilot report
.PHONY: $(addprefix trainer-symbolic-,$(TRAINER_SYMBOLIC_COMMANDS))
trainer-symbolic-verify trainer-symbolic-search trainer-symbolic-pilot: circuit-library-tools
$(addprefix trainer-symbolic-,$(TRAINER_SYMBOLIC_COMMANDS)): trainer-symbolic-%: $(TRAINER_SYMBOLIC)/probe
	$(PYTHON) -m tools.trainer_symbolic $* --jobs $(CIRCUIT_JOBS) $(if $(READER),--reader $(READER)) $(if $(TARGET),--target $(TARGET)) $(if $(BUDGET),--budget $(BUDGET))

.PHONY: trainer-dispatch-proof trainer-dispatch-search trainer-guard-verify trainer-refine
trainer-dispatch-proof trainer-dispatch-search: $(TRAINER_SYMBOLIC)/probe $(TRAINER_ROM)/context-check
trainer-dispatch-proof:
	$(PYTHON) -m tools.trainer_frontier --proof-only
trainer-dispatch-search: circuit-library-tools
	$(PYTHON) -m tools.trainer_frontier --jobs $(CIRCUIT_JOBS) $(if $(READERS),--readers $(READERS)) $(if $(BUDGET),--budget $(BUDGET))
trainer-guard-verify trainer-refine: $(TRAINER_SYMBOLIC)/probe trainer circuit-library-tools
trainer-guard-verify: decimal-physical-verify
	$(PYTHON) -m tools.trainer_guard
trainer-refine:
	$(PYTHON) -m tools.trainer_refine

.PHONY: trainer-entry-proof trainer-selector-proof trainer-selector-search trainer-completion-search trainer-padding-audit trainer-closure-report
trainer-entry-proof: trainer-rom-prove
	$(PYTHON) -m tools.trainer_entry entries
trainer-selector-proof: trainer-entry-proof
	$(PYTHON) -m tools.trainer_entry selectors
trainer-selector-search trainer-completion-search: $(TRAINER_SYMBOLIC)/probe $(TRAINER_ROM)/explorer terminal circuit-library-tools
trainer-selector-search:
	$(PYTHON) -m tools.trainer_holes --jobs $(CIRCUIT_JOBS)
trainer-completion-search:
	$(PYTHON) -m tools.trainer_holes --completion --jobs $(CIRCUIT_JOBS)
trainer-padding-audit: trainer-entry-proof
	$(PYTHON) -m tools.trainer_entry padding
trainer-closure-report: trainer-selector-proof trainer-padding-audit
	$(PYTHON) -m tools.trainer_entry report

$(TRAINER_FUZZ)/probe: cosim/trainer_fuzz.c cosim/trainer.h cosim/contact_schedule.h cosim/daro.h cosim/p12_trial.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(TRAINER_FUZZ)
	$(native_build) $(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

.PHONY: trainer-fuzz
trainer-fuzz: $(TRAINER_FUZZ)/probe terminal circuit-library-tools
	$(PYTHON) -m tools.trainer_fuzz --jobs $(CIRCUIT_JOBS) --seed $(TRAINER_ROM_SEED) --count $(TRAINER_ROM_COUNT) $(TRAINER_FUZZ_ARGS)
