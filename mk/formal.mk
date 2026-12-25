.PHONY: equivalence-decimal equivalence-decimal-digit equivalence-decimal-step equivalence-decimal-rtl
.PHONY: equivalence-decimal-invalid equivalence-decimal-firmware
equivalence-decimal-invalid: decimal-invalid-exhaustive
equivalence-decimal-firmware: cpu-decimal rattle-prove
equivalence-decimal: equivalence-decimal-invalid equivalence-decimal-firmware
equivalence-decimal equivalence-decimal-digit equivalence-decimal-step equivalence-decimal-rtl equivalence-decimal-invalid equivalence-decimal-firmware:
	$(PYTHON) -m tools.equivalence $(@:equivalence-%=%)

.PHONY: equivalence equivalence-reference equivalence-c equivalence-rtl equivalence-negative equivalence-arithmetic equivalence-memory equivalence-coverage equivalence-report equivalence-ci
equivalence: equivalence-report
equivalence-reference equivalence-c equivalence-rtl equivalence-negative equivalence-arithmetic equivalence-memory equivalence-coverage equivalence-report:
	$(PYTHON) -m tools.equivalence $(@:equivalence-%=%)
equivalence-ci:
	$(PYTHON) -m tools.equivalence ci --standalone --jobs 3

.PHONY: rattle-restore rattle-spec rattle-check rattle-prove rattle-diff rattle-bench rattle-report
rattle-restore rattle-spec rattle-check rattle-prove rattle-diff rattle-bench rattle-report:
	$(PYTHON) -m tools.rattle $(@:rattle-%=%)

build/rattle/native: cosim/rattle.c $(CORE)/alu.c $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p build/rattle
	$(native_build) $(W2CC) -O3 $(filter %.c,$(filter %.c,$^))

.PHONY: w2-tools logic-flags power-test w2-audit w2-compare w2-report
W2CC = $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE)
w2-tools:
	mkdir -p build/w2
	$(W2CC) -DW2_RESEARCH -DREFERENCE cosim/library.c $(CORE)/functional.c $(CORE)/keyboard.c $(CORE)/screen.c $(CORE)/alu.c -o build/w2/fast
	$(W2CC) -DW2_RESEARCH cosim/library.c $(MACHINE) $(CORE)/screen.c -o build/w2/edge
logic-flags:
	mkdir -p build/w2
	$(W2CC) cosim/logic_flags.c $(CORE)/alu.c $(CORE)/functional.c $(CORE)/keyboard.c -o build/w2/flags
	build/w2/flags >build/w2/pins.hex
	iverilog -g2012 -Wall -s logic_flags -o build/w2/check rtl/alu.sv rtl/datapath.sv rtl/flags.sv cosim/logic_flags.sv
	vvp build/w2/check
power-test w2-audit w2-compare w2-report: w2-tools
w2-audit w2-compare w2-report: firmware-inventory circuit-matrix
w2-report: flag-timing
power-test w2-audit w2-compare w2-report:
	$(PYTHON) -m tools.w2 $@ --jobs $(CIRCUIT_JOBS)

.PHONY: flag-timing
flag-timing: logic-flags
	mkdir -p build/convergence
	iverilog -g2012 -s flag_timing -o build/convergence/timing cosim/flag_timing.sv rtl/alu.sv rtl/control.sv rtl/datapath.sv rtl/flags.sv rtl/p6.sv rtl/timing.sv
	vvp build/convergence/timing

.PHONY: reset-lockstep cpu-lockstep convergence convergence-report
reset-lockstep: circuit-diff circuit-matrix
cpu-lockstep: cpu-flags cpu-decimal flag-timing reset-lockstep
convergence: cpu-lockstep trainer-diff power-test circuit-library
convergence-report: cpu-lockstep trainer-report w2-report circuit-library
