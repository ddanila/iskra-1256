firmware-reader: override RESTORED = 1
firmware-reader: firmware-expanded firmware-listings firmware-audit-report reader-test build/functional/firmware-digits
	build/functional/firmware-digits build/trainer/rom.bin build/functional/p7.bin
	node tools/build-reader.mjs
	node tools/check-decisions.mjs
	$(PYTHON) -m tools.readability --output build/semantic/readability.md

reader-test:
	node --test tools/reader.test.mjs
test: reader-test

# Directed register experiments stay separate from firmware-audit sessions.
build/functional/firmware-digits: cosim/digit_conversions.c $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p build/functional
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

.PHONY: firmware-digits
firmware-digits: trainer functional build/functional/firmware-digits
	build/functional/firmware-digits build/trainer/rom.bin build/functional/p7.bin

build/keyboard-edges: cosim/keyboard_edges.c cosim/contact_schedule.h cosim/daro.h cosim/p12_trial.h $(CORE)/cassette.h cosim/edge_trace.h cosim/power.h $(MACHINE) $(CORE)/screen.c
	mkdir -p build
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(MACHINE) $(CORE)/screen.c

build/keyboard.vvp: cosim/startup_integrated.sv cosim/boot_devices.sv $(wildcard rtl/*.sv) | build/bosgi/masks.hex
	mkdir -p build
	iverilog -g2012 -Wall -s startup_integrated -Pstartup_integrated.GUARDED=1 -o $@ $(filter %.sv,$^)

.PHONY: boot-integrated-diff keyboard-integrated-diff
boot-integrated-diff keyboard-integrated-diff: functional build/keyboard-edges build/keyboard.vvp
	cat build/functional/p7.bin build/functional/valid.bin | ./build/keyboard-edges 1 $(if $(filter keyboard-integrated-diff,$@),1,0) >build/$@.txt
	vvp build/keyboard.vvp +seed=1 +trace=build/$@.txt $(if $(filter keyboard-integrated-diff,$@),+contact)

test: raw-boot-diff keyboard-integrated-diff

.PHONY: boot-integrated-matrix
boot-integrated-matrix: functional build/keyboard-edges build/keyboard.vvp build/startup-edges
	$(MAKE) $$(./build/startup-edges --seeds | sed 's/^/boot-seed-/')

boot-seed-%: build/keyboard-edges build/keyboard.vvp
	cat build/functional/p7.bin build/functional/valid.bin | ./build/keyboard-edges $* 1 >build/$@.txt
	vvp build/keyboard.vvp +seed=$* +trace=build/$@.txt +contact +latency=3 +io_delay=2

build/guarded-cases.vvp: cosim/guarded_cases.sv $(wildcard rtl/*.sv)
	mkdir -p build
	iverilog -g2012 -Wall -s guarded_cases -o $@ $(filter %.sv,$^)

GUARDED_CASES = subtract-integrated-diff fields-integrated-diff peripheral-integrated-diff dispatch-integrated-diff
.PHONY: $(GUARDED_CASES)
$(GUARDED_CASES): build/guarded-cases.vvp
	vvp $< +$(subst -integrated-diff,,$@)

test: $(GUARDED_CASES)

.PHONY: trainer-program-diff trainer-program-provenance trainer-program-verify
trainer-program-diff trainer-program-provenance trainer-program-verify: trainer
	$(PYTHON) -m tools.trainer_program $(subst trainer-program-,,$@) $(if $(filter trainer-program-verify,$@),--jobs $(CIRCUIT_JOBS))
trainer-program-verify: circuit-library-tools

.PHONY: trainer-program-inspect
trainer-program-inspect: trainer-program-diff
	$(PYTHON) -m tools.trainer_program inspect build/trainer-program/a-base.block --execution build/trainer-program/execution.json

.PHONY: trainer-loops trainer-branches trainer-control-flow trainer-control-flow-verify
trainer-loops trainer-branches: trainer
	$(PYTHON) -m tools.trainer_flow $(subst trainer-,,$@)
trainer-control-flow: trainer
	$(PYTHON) -m tools.trainer_flow flow
trainer-control-flow-verify: trainer circuit-library-tools
	$(PYTHON) -m tools.trainer_flow verify --jobs $(CIRCUIT_JOBS)

.PHONY: trainer-array-layout trainer-array-execution trainer-array-errors trainer-arrays trainer-arrays-verify
trainer-array-layout trainer-array-execution trainer-array-errors: trainer
	$(PYTHON) -m tools.trainer_array_cases $(subst trainer-array-,,$@)
trainer-arrays: trainer
	$(PYTHON) -m tools.trainer_array_cases arrays
trainer-arrays-verify: trainer circuit-library-tools
	$(PYTHON) -m tools.trainer_array_cases verify --jobs $(CIRCUIT_JOBS)

.PHONY: trainer-call-layout trainer-call-execution trainer-calls-verify
trainer-call-layout: trainer
	$(PYTHON) -m tools.trainer_computation calls --layout
trainer-call-execution: trainer
	$(PYTHON) -m tools.trainer_computation calls
trainer-calls-verify: trainer circuit-library-tools
	$(PYTHON) -m tools.trainer_computation calls --verify --jobs $(CIRCUIT_JOBS)

.PHONY: trainer-expression-layout trainer-expression-execution trainer-expressions-verify
trainer-expression-layout: trainer
	$(PYTHON) -m tools.trainer_computation expressions --layout
trainer-expression-execution: trainer
	$(PYTHON) -m tools.trainer_computation expressions
trainer-expressions-verify: trainer circuit-library-tools
	$(PYTHON) -m tools.trainer_computation expressions --verify --jobs $(CIRCUIT_JOBS)

.PHONY: trainer-computation trainer-computation-verify
trainer-computation: trainer
	$(PYTHON) -m tools.trainer_computation computation
trainer-computation-verify: trainer circuit-library-tools
	$(PYTHON) -m tools.trainer_computation computation --verify --jobs $(CIRCUIT_JOBS)

.PHONY: trainer-recursion trainer-recursion-verify trainer-recursion-translation trainer-recursion-search trainer-recursion-runtime trainer-recursion-experimental
trainer-recursion: trainer
	$(PYTHON) -m tools.trainer_recursion
trainer-recursion-translation trainer-recursion-search trainer-recursion-runtime trainer-recursion-experimental: trainer
	$(PYTHON) -m tools.trainer_recursion $(@:trainer-recursion-%=%)
trainer-recursion-verify: trainer circuit-library-tools
	$(PYTHON) -m tools.trainer_recursion --verify --jobs $(CIRCUIT_JOBS)

.PHONY: trainer-bindings trainer-locals trainer-memory trainer-runtime trainer-runtime-verify
trainer-bindings trainer-locals trainer-memory: trainer
	$(PYTHON) -m tools.trainer_runtime $(@:trainer-%=%)
trainer-runtime: trainer
	$(PYTHON) -m tools.trainer_runtime
trainer-runtime-verify: trainer circuit-library-tools
	$(PYTHON) -m tools.trainer_runtime --verify --jobs $(CIRCUIT_JOBS)
