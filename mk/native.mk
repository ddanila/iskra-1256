CORE ?= third_party/dac-emulation/machines/iskra1256
cosim: steps
	mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -I$(CORE) cosim/vectors.c $(CORE)/p6.c $(CORE)/decode.c -o build/vectors
	./build/vectors > build/vectors.txt
	$(CC) -std=c11 -Wall -Wextra -Werror -I$(CORE) cosim/address.c $(CORE)/p6.c -o build/address
	./build/address > build/offsets.txt
	iverilog -g2012 -Wall -s check -s address_check -o build/check.vvp rtl/p6.sv rtl/control.sv cosim/check.sv
	vvp build/check.vvp

.PHONY: probe board-check
probe: rom-analysis
	$(CC) -std=c11 -Wall -Wextra -Werror -I$(CORE) cosim/probe.c $(CORE)/p6.c $(CORE)/decode.c -o build/probe
	./build/probe build/candidate/rom.bin > build/candidate/decode.csv
	head -n 9 build/candidate/decode.csv

board-check:
	mkdir -p build
	kicad-cli sch export netlist --format kicadxml -o build/p7.xml third_party/hardware/p7-board-v3/p7-board-v3.kicad_sch
	kicad-cli sch export netlist --format kicadxml -o build/p1-original.xml third_party/hardware/p1-board/p1-board.kicad_sch
	$(PYTHON) tools/wiring.py build/p7.xml build/p1-original.xml

.PHONY: keyprobe
keyprobe: rom-analysis
	$(CC) -std=c11 -Wall -Wextra -Werror -I$(CORE) cosim/keyprobe.c $(CORE)/keyboard.c -o build/keyprobe
	./build/keyprobe < build/candidate/rom.bin

.PHONY: steps
SEQUENCER = $(addprefix $(CORE)/,timing.c sequencer.c decode.c p6.c)
steps:
	mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -I$(CORE) cosim/steps.c $(SEQUENCER) -o build/steps
	./build/steps > build/steps.txt
	iverilog -g2012 -Wall -s step_check -o build/steps.vvp rtl/*.sv cosim/step_check.sv
	vvp build/steps.vvp

.PHONY: fetch
fetch: rom-analysis signals
	$(CC) -std=c11 -Wall -Wextra -Werror -I$(CORE) cosim/fetch.c $(CORE)/fetch.c $(SEQUENCER) -o build/fetch
	./build/fetch < build/candidate/rom.bin > build/candidate/fetch.csv
	iverilog -g2012 -Wall -s fetch_check -o build/fetch.vvp rtl/*.sv cosim/fetch_check.sv
	vvp build/fetch.vvp

.PHONY: signals
signals:
	$(PYTHON) tools/signals.py

EDGES ?= 4096
BREAK_AT ?= 32768
MACHINE = $(SEQUENCER) $(CORE)/datapath.c $(CORE)/alu.c $(CORE)/machine.c $(CORE)/keyboard.c $(CORE)/memory.c $(CORE)/ram.c
.PHONY: trace trace-diff rom-map
trace: rom-analysis signals
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/trace.c $(MACHINE) -o build/trace
	./build/trace $(EDGES) $(BREAK_AT) < build/candidate/rom.bin > build/candidate/trace.csv

trace-diff: trace
	iverilog -g2012 -Wall -s trace_check -o build/trace.vvp rtl/*.sv cosim/trace_check.sv
	vvp build/trace.vvp

rom-map: trace
	$(PYTHON) tools/rom_map.py build/candidate/trace.csv

trace-nested: trace-diff
	mkdir -p build/nested
	$(PYTHON) cosim/nested.py
	./build/trace < build/nested/rom.bin > build/nested/trace.csv
	vvp build/trace.vvp +prefix=build/nested

.PHONY: stack-diff
stack-diff: trace-nested
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/stack_trace.c $(MACHINE) -o build/stack-trace
	./build/stack-trace < build/nested/stack.bin > build/nested/stack.txt
	iverilog -g2012 -Wall -s stack_check -o build/stack.vvp rtl/*.sv cosim/stack_check.sv
	vvp build/stack.vvp

test: stack-diff

.PHONY: p6-mux-diff
p6-mux-diff:
	mkdir -p build
	iverilog -g2012 -Wall -s p6_mux_check -o build/p6-mux.vvp rtl/p6.sv cosim/p6_mux_check.sv
	vvp build/p6-mux.vvp

boot-progress: p6-mux-diff

.PHONY: trace-nested

.PHONY: alu
alu:
	mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -I$(CORE) cosim/alu.c $(CORE)/alu.c -o build/alu
	./build/alu > build/alu.txt
	iverilog -g2012 -Wall -s alu_check -o build/alu.vvp rtl/alu.sv cosim/alu_check.sv
	vvp build/alu.vvp

.PHONY: ram
ram:
	mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -I$(CORE) cosim/ram.c $(CORE)/ram.c -o build/ram
	./build/ram > build/ram.txt
	iverilog -g2012 -Wall -s ram_check -o build/ram.vvp rtl/ram.sv cosim/ram_check.sv
	vvp build/ram.vvp

.PHONY: datapath
datapath:
	mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -I$(CORE) cosim/datapath.c $(CORE)/datapath.c $(CORE)/alu.c -o build/datapath
	./build/datapath > build/datapath.txt
	iverilog -g2012 -Wall -s datapath_check -o build/datapath.vvp rtl/datapath.sv rtl/alu.sv cosim/datapath_check.sv
	vvp build/datapath.vvp

.PHONY: memory
memory:
	mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -I$(CORE) cosim/memory.c $(CORE)/ram.c $(CORE)/memory.c -o build/memory
	./build/memory > build/memory.txt
	iverilog -g2012 -Wall -s memory_check -o build/memory.vvp rtl/ram.sv rtl/memory.sv cosim/memory_check.sv
	vvp build/memory.vvp

.PHONY: boot-trace boot-diff rom-disassembly cpu-coverage
boot-trace: trace
	./build/trace $(EDGES) $(BREAK_AT) 1 < build/candidate/rom.bin > build/candidate/strict.csv
	$(PYTHON) tools/rom_map.py build/candidate/strict.csv

boot-diff: boot-trace trace-diff
	vvp build/trace.vvp +strict +tracefile=build/candidate/strict.csv

rom-disassembly: rom-map
	$(PYTHON) tools/boot_report.py build/candidate/rom-map.json

cpu-coverage: rom-disassembly

.PHONY: branch-report instruction-map boot-long
branch-report: rom-analysis
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/branches.c $(MACHINE) -o build/branches
	./build/branches < build/candidate/rom.bin > build/candidate/branch-report.csv

instruction-map: cpu-coverage boot-trace
	$(PYTHON) tools/instruction_map.py build/candidate

boot-long: trace
	./build/trace 10000000 32768 1 < build/candidate/rom.bin > build/candidate/long.csv

.PHONY: memory-diff
memory-diff:
	mkdir -p build
	iverilog -g2012 -s p2_route_check -o build/p2-route.vvp rtl/*.sv cosim/p2_route_check.sv
	vvp build/p2-route.vvp
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/memory_cpu.c $(MACHINE) -o build/cpu-memory
	./build/cpu-memory > build/cpu-memory.txt
	iverilog -g2012 -Wall -s memory_cpu_check -o build/cpu-memory.vvp rtl/*.sv cosim/memory_cpu_check.sv
	vvp build/cpu-memory.vvp

.PHONY: boot-sequence boot-summary boot-dependencies
boot-sequence: rom-analysis
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/sequence.c $(MACHINE) -o build/sequence
	./build/sequence < build/candidate/rom.bin > build/candidate/sequence.csv

boot-dependencies: boot-sequence boot-diff rom-map branch-report boot-smoke
	$(PYTHON) tools/boot_dependencies.py build/candidate

boot-summary: boot-dependencies

.PHONY: readback-diff memory-control-diff cold-start-diff boot-progress
readback-diff:
	mkdir -p build
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/readback.c $(MACHINE) -o build/readback
	./build/readback > build/readback.txt
	iverilog -g2012 -Wall -s readback_check -o build/readback.vvp rtl/*.sv cosim/readback_check.sv
	vvp build/readback.vvp

.PHONY: readback-integrated-diff
readback-integrated-diff:
	mkdir -p build
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/readback_trace.c $(MACHINE) -o build/readback-trace
	./build/readback-trace > build/readback-integrated.txt
	iverilog -g2012 -Wall -s readback_integrated -o build/readback-integrated.vvp rtl/*.sv cosim/readback_integrated.sv
	vvp build/readback-integrated.vvp >build/readback-integrated.log 2>&1 || { cat build/readback-integrated.log; exit 1; }
	cat build/readback-integrated.log

.PHONY: cycle-feedback-diff
cycle-feedback-diff:
	mkdir -p build
	iverilog -g2012 -Wall -s cycle_feedback_check -o build/cycle-feedback.vvp rtl/*.sv cosim/cycle_feedback_check.sv
	vvp build/cycle-feedback.vvp

boot-progress: readback-integrated-diff cycle-feedback-diff

memory-control-diff: memory-diff boot-diff

cold-start-diff: boot-diff
	$(PYTHON) cosim/cold_start.py

boot-progress: boot-summary cold-start-diff memory-control-diff readback-diff electrical-diff

.PHONY: boot-smoke memory-auto-diff read-consumer-diff
boot-smoke: rom-analysis
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/experiments.c $(MACHINE) -o build/experiments
	./build/experiments < build/candidate/rom.bin > build/candidate/experiments.csv

memory-auto-diff: memory-diff cold-start-diff electrical-diff
read-consumer-diff: readback-diff boot-smoke

.PHONY: short-memory-diff
short-memory-diff:
	mkdir -p build
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/short_memory.c $(MACHINE) -o build/short-memory
	./build/short-memory > build/short-memory.txt
	iverilog -g2012 -Wall -s short_memory_check -o build/short-memory.vvp rtl/*.sv cosim/short_memory_check.sv
	vvp build/short-memory.vvp

boot-progress: short-memory-diff

.PHONY: electrical-diff reset-diff
electrical-diff:
	mkdir -p build
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/electrical.c $(MACHINE) -o build/electrical
	./build/electrical > build/electrical.txt
	iverilog -g2012 -Wall -s electrical_check -o build/electrical.vvp rtl/*.sv cosim/electrical_check.sv
	vvp build/electrical.vvp

reset-diff: electrical-diff

.PHONY: netlist-check variant-diff k-diff
netlist-check:
	mkdir -p build
	$(PYTHON) tools/netlist.py > build/variant-diff.txt

variant-diff: netlist-check
	cat build/variant-diff.txt

k-diff: netlist-check
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/group_k.c $(MACHINE) -o build/group_k
	./build/group_k > build/group_k.txt
	iverilog -g2012 -Wall -s k_check -o build/group_k.vvp build/pins.sv rtl/control.sv rtl/datapath.sv rtl/alu.sv cosim/group_k.sv
	vvp build/group_k.vvp

.PHONY: k-integrated-diff
build/k-trace: cosim/k_trace.c $(MACHINE)
	mkdir -p build
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $(filter %.c,$^)

# One target per preset, C4 level and pin state lets make -j spread the simulations.
K_CASES = $(foreach preset,1 2,$(foreach c4,0 1,$(addprefix k-$(preset)-$(c4)-,xxxxxx 000000 101010 1x01x0 111111)))
.PHONY: $(K_CASES)
k-integrated-diff: $(K_CASES)
$(K_CASES): k-%: build/k-trace
	@set -e; echo build/$@; \
	set -- $(subst -, ,$*); \
	./build/k-trace $$1 $$2 $$3 > build/$@.txt; \
	iverilog -g2012 -Wall -s k_check_integrated -Pk_check_integrated.PRESET=$$1 \
	  -Pk_check_integrated.C4=$$2 "-DK_PINS=6'b$$3" \
	  -o build/$@.vvp rtl/*.sv cosim/k_check_integrated.sv; \
	vvp build/$@.vvp +trace=build/$@.txt

K_BOOTS = k-boot-1 k-boot-2
.PHONY: k-boot-diff $(K_BOOTS)
k-boot-diff: $(K_BOOTS)
$(K_BOOTS): k-boot-%: build/k-trace rom-analysis
	@set -e; ./build/k-trace $* 0 111111 boot < build/candidate/rom.bin > build/$@.txt; \
	iverilog -g2012 -Wall -s k_check_integrated -Pk_check_integrated.PRESET=$* \
	  -o build/$@.vvp rtl/*.sv cosim/k_check_integrated.sv; \
	vvp build/$@.vvp +boot +trace=build/$@.txt

boot-progress: k-integrated-diff k-boot-diff

.PHONY: boot-trials
boot-trials: rom-analysis netlist-check
	$(CC) -Ibuild -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/boot_trials.c $(MACHINE) -o build/boot_trials
	./build/boot_trials < build/candidate/rom.bin > build/candidate/trials.csv

.PHONY: firmware-map hypothesis-report
firmware-map: probe boot-trials
	$(PYTHON) tools/firmware.py

hypothesis-report: firmware-map
	$(PYTHON) tools/hypotheses.py

boot-progress: k-diff hypothesis-report

.PHONY: startup startup-check startup-core boot
startup-core: rom-analysis
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/startup.c $(MACHINE) -o build/startup

boot: startup-core
	$(PYTHON) tools/startup.py --power $(if $(P7),--p7 "$(P7)")

startup: startup-core
	./build/startup --matrix < build/candidate/rom.bin > build/candidate/startup.csv

startup-check: startup netlist-check
	$(PYTHON) tools/startup.py
	iverilog -g2012 -Wall -s startup_check -o build/startup.vvp build/pins.sv rtl/alu.sv rtl/datapath.sv rtl/memory.sv rtl/ram.sv cosim/startup_check.sv
	vvp build/startup.vvp

.PHONY: startup-integrated-diff startup-integrated-matrix
build/startup-edges: cosim/startup_edges.c cosim/edge_trace.h cosim/power.h $(MACHINE)
	mkdir -p build
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(MACHINE)

build/startup-integrated.vvp: cosim/startup_integrated.sv $(wildcard rtl/*.sv)
	mkdir -p build
	iverilog -g2012 -Wall -s startup_integrated -o $@ rtl/*.sv $<

startup-integrated-diff: rom-analysis build/startup-edges build/startup-integrated.vvp
	./build/startup-edges 0 <build/candidate/rom.bin >build/startup-edges.txt
	vvp build/startup-integrated.vvp

.PHONY: raw-boot-diff
raw-boot-diff: rom-analysis build/startup-edges build/startup-integrated.vvp
	./build/startup-edges raw <build/candidate/rom.bin >build/raw-boot.txt
	vvp build/startup-integrated.vvp +raw +trace=build/raw-boot.txt

startup-integrated-matrix: rom-analysis build/startup-edges build/startup-integrated.vvp
	@set -e; seeds=$$(./build/startup-edges --seeds); for seed in $$seeds; do \
	  trace=build/startup-seed-$$seed.txt; \
	  ./build/startup-edges $$seed <build/candidate/rom.bin >$$trace; \
	  awk 'NF>1' $$trace >build/startup-path-$$seed.txt; \
	  cmp build/startup-path-0.txt build/startup-path-$$seed.txt; \
	  for latency in 0 4; do \
	    vvp build/startup-integrated.vvp +seed=$$seed +latency=$$latency +trace=$$trace; \
	  done; \
	done

boot-progress: startup-check startup-integrated-diff

.PHONY: writeback-diff indirect-diff group-b-diff timeout-diff
build/startup-cases.vvp: cosim/startup_cases.sv $(wildcard rtl/*.sv)
	mkdir -p build
	iverilog -g2012 -Wall -s startup_cases -o $@ rtl/*.sv $<

writeback-diff indirect-diff group-b-diff: build/startup-cases.vvp
	vvp $< +$(subst -diff,,$@)

timeout-diff: build/startup-cases.vvp
	vvp $< +timeout
	iverilog -g2012 -Wall -s startup_cases -Pstartup_cases.ALLOW=0 -o build/no-timeout.vvp rtl/*.sv cosim/startup_cases.sv
	vvp build/no-timeout.vvp +timeout

test: writeback-diff indirect-diff group-b-diff timeout-diff
