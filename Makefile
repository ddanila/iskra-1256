PYTHON ?= python3
PY = .venv/bin/python
SCANS = third_party/schematics
.PHONY: all sources inventory schematic-index rom-analysis viewer test manual cosim
all: boot-progress inventory schematic-index probe keyprobe cosim fetch boot-diff cpu-coverage alu ram datapath memory

sources:
	git submodule update --init --depth 1
	$(MAKE) .venv/ready

.venv/ready: $(SCANS)/serve.py
	$(PYTHON) -c 'import sys; assert sys.version_info >= (3,11), "set PYTHON to Python 3.11+"'
	$(PYTHON) -m venv .venv
	$(PY) -c 'import tomllib,pathlib,subprocess,sys; meta=pathlib.Path("$<").read_text().split("# /// script\n")[1].split("# ///")[0]; subprocess.check_call([sys.executable,"-m","pip","install",*tomllib.loads(meta.replace("# ",""))["dependencies"]])'
	touch $@

viewer: .venv/ready
	$(PY) $(SCANS)/serve.py

inventory schematic-index: .venv/ready
	$(PY) tools/archive.py $@

manual:
	$(PYTHON) tools/archive.py manual

rom-analysis:
	$(PYTHON) tools/rom.py

test: keyprobe boot-progress cosim fetch trace-nested boot-diff instruction-map branch-report alu ram datapath memory
	$(PYTHON) cosim/sweep.py
	$(PYTHON) -m unittest discover -s tests -v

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
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $^ -o $@

k-integrated-diff: build/k-trace
	@set -e; for preset in 1 2; do for c4 in 0 1; do \
	  for pins in xxxxxx 000000 101010 1x01x0 111111; do \
	    out=build/k-$$preset-$$c4-$$pins; echo $$out; \
	    ./build/k-trace $$preset $$c4 $$pins > $$out.txt; \
	    iverilog -g2012 -Wall -s k_check_integrated -Pk_check_integrated.PRESET=$$preset \
	      -Pk_check_integrated.C4=$$c4 "-DK_PINS=6'b$$pins" \
	      -o $$out.vvp rtl/*.sv cosim/k_check_integrated.sv; \
	    vvp $$out.vvp +trace=$$out.txt; \
	  done; done; done

.PHONY: k-boot-diff
k-boot-diff: build/k-trace rom-analysis
	@set -e; for preset in 1 2; do \
	  out=build/k-boot-$$preset; \
	  ./build/k-trace $$preset 0 111111 boot < build/candidate/rom.bin > $$out.txt; \
	  iverilog -g2012 -Wall -s k_check_integrated -Pk_check_integrated.PRESET=$$preset \
	    -o $$out.vvp rtl/*.sv cosim/k_check_integrated.sv; \
	  vvp $$out.vvp +boot +trace=$$out.txt; \
	done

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
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(MACHINE) -o $@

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

.PHONY: p7-reconstruct
p7-reconstruct:
	$(PYTHON) tools/p7.py $(if $(DONOR),--donor "$(DONOR)")

.PHONY: museum
museum:
	$(PYTHON) tools/museum.py $(if $(OCR),--ocr) $(if $(TESSDATA),--tessdata "$(TESSDATA)")

.PHONY: functional terminal trainer
functional: terminal
	$(PYTHON) tools/functional.py

trainer: terminal
	$(PYTHON) -m tools.trainer

terminal:
	mkdir -p build/functional
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/terminal.c $(CORE)/functional.c $(CORE)/keyboard.c $(CORE)/screen.c -o build/functional/terminal.$$$$ && mv build/functional/terminal.$$$$ build/functional/terminal

.PHONY: play demo boot-functional
test: functional
play: functional
	$(PYTHON) tools/console.py $(if $(PROGRAM),--program "$(PROGRAM)")
boot-functional: functional
	./build/functional/terminal build/functional/p7.bin build/functional/valid.bin </dev/null
demo: functional
	$(PYTHON) tools/console.py <examples/figure32.txt

.PHONY: software-index compatibility compatibility-report
software-index:
	$(PYTHON) tools/compatibility.py --index

compatibility compatibility-report: functional
	$(PYTHON) tools/compatibility.py $(if $(CASE),--case "$(CASE)") $(if $(filter 1,$(FETCH)),--fetch-bottles)

.PHONY: workload-catalog browser
workload-catalog:
	$(PYTHON) tools/workloads.py $(if $(filter 1,$(RESTORED)),--restored)

WASI_CC ?= wasm32-wasi-clang
browser: workload-catalog build/bosgi/reference
	$(PYTHON) tools/bosgi_atlas.py
	$(PYTHON) tools/browser.py "$(WASI_CC)"

.PHONY: check-browser
check-browser: asm-test trainer browser compatibility build/bosgi/reference
	node tools/check-browser.mjs
	node tools/check-lab.mjs

.PHONY: p7-coverage
p7-coverage: compatibility-report
	@echo "See build/compatibility/coverage.md and coverage.json"

.PHONY: mooring
mooring: functional
	$(PYTHON) tools/mooring.py

.PHONY: isa-profile
isa-profile: functional workload-catalog
	$(PYTHON) tools/isa_profile.py

.PHONY: bosgi
test: bosgi
build/bosgi/reference: cosim/bosgi.c $(CORE)/screen.c $(CORE)/screen.h $(CORE)/bosgi.h
	mkdir -p build/bosgi
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/screen.c -o $@

build/bosgi/masks.hex: build/bosgi/reference
	$< masks > $@

bosgi: build/bosgi/reference build/bosgi/masks.hex
	$< vectors > build/bosgi/vectors.hex
	iverilog -g2012 -Wall -s bosgi_check -o build/bosgi/check.vvp rtl/bosgi.sv cosim/bosgi_check.sv
	vvp build/bosgi/check.vvp

.PHONY: assembler disassemble firmware-listings asm-test
assembler: build/asm/assembler
build/asm/assembler: cosim/assembler.c $(CORE)/assembly.c $(CORE)/assembly.h $(CORE)/isa.h
	mkdir -p build/asm
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/assembly.c -o $@
	$@ --isa >build/asm/isa.tsv
functional browser: assembler
disassemble firmware-listings: isa-profile
	$(PYTHON) tools/assembler.py firmware
test: asm-test
asm-test: assembler
	$(PYTHON) tools/assembler.py test
	node tools/test-toolchain.mjs
	$(PYTHON) tools/asm_reference.py --check

.PHONY: cpu-diff cpu-vectors cpu-accuracy-report
build/accuracy/boundary: cosim/boundary.c cosim/sample.h $(CORE)/functional.c $(CORE)/functional.h cosim/power.h
	mkdir -p build/accuracy
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -Wno-unused-function -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

cpu-diff: startup-check functional build/accuracy/boundary
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/bias.c $(MACHINE) -o build/accuracy/bias
	build/accuracy/bias
	$(PYTHON) -c 'from tools.trainer import prepare; prepare()'
	$(PYTHON) tools/cpu_diff.py $(FIRMWARE)

cpu-vectors: cosim isa-profile build/accuracy/boundary
	$(PYTHON) tools/cpu_vectors.py
	iverilog -g2012 -Wall -s accuracy_check -o build/accuracy/check rtl/alu.sv rtl/datapath.sv cosim/accuracy_check.sv
	vvp build/accuracy/check

cpu-accuracy-report: undocumented-report circuit-library cpu-flags cpu-decimal cpu-decode-audit circuit-memory circuit-dispatch circuit-io circuit-matrix
	$(PYTHON) -m tools.accuracy_report

.PHONY: cpu-flags cpu-decimal cpu-decode-audit
build/accuracy/flags: cosim/flags.c $(MACHINE) $(CORE)/functional.c $(wildcard $(CORE)/*.h)
	mkdir -p build/accuracy
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(MACHINE) $(CORE)/functional.c -o $@

cpu-flags: cpu-diff build/accuracy/flags
	build/accuracy/flags binary
	iverilog -g2012 -Wall -s flags_check -o build/accuracy/flags.vvp rtl/alu.sv rtl/datapath.sv rtl/flags.sv cosim/flags_check.sv
	vvp build/accuracy/flags.vvp
	$(PYTHON) tools/cpu_flags.py

cpu-decimal: cpu-vectors build/accuracy/flags
	build/accuracy/flags decimal
	$(PYTHON) tools/cpu_decimal.py
	iverilog -g2012 -Wall -s decimal_check -o build/accuracy/decimal.vvp rtl/alu.sv rtl/datapath.sv rtl/flags.sv cosim/flags_check.sv
	vvp build/accuracy/decimal.vvp

cpu-decode-audit: cosim build/accuracy/flags build/accuracy/boundary
	build/accuracy/flags banks
	$(PYTHON) tools/cpu_flags.py decode

CIRCUIT = build/circuit
.PHONY: circuit-tools
circuit-tools:
	mkdir -p $(CIRCUIT)
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/circuit.c $(MACHINE) $(CORE)/screen.c -o $(CIRCUIT)/edge
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -DREFERENCE -I$(CORE) cosim/circuit.c $(CORE)/functional.c $(CORE)/keyboard.c $(CORE)/screen.c -o $(CIRCUIT)/reference

.PHONY: circuit-boot circuit-diff circuit-matrix circuit-memory circuit-dispatch circuit-io circuit-report
circuit-boot circuit-diff circuit-matrix: circuit-tools functional trainer
	CIRCUIT_JOBS=$(CIRCUIT_JOBS) $(PYTHON) tools/circuit.py $(subst circuit-,,$@) $(FIRMWARE)

circuit-memory circuit-dispatch:
	mkdir -p $(CIRCUIT)
	iverilog -g2012 -Wall -s $(subst -,_,$@) -o $(CIRCUIT)/$@ rtl/ram.sv rtl/memory.sv rtl/p6.sv rtl/datapath.sv rtl/alu.sv cosim/circuit_check.sv
	vvp $(CIRCUIT)/$@

circuit-io: circuit-diff
	iverilog -g2012 -Wall -s circuit_io -o $(CIRCUIT)/io cosim/circuit_check.sv
	vvp $(CIRCUIT)/io +file=$(CIRCUIT)/p7.vec
	vvp $(CIRCUIT)/io +file=$(CIRCUIT)/trainer.vec

circuit-report: cpu-accuracy-report

.PHONY: circuit-library-tools
circuit-library-tools:
	mkdir -p $(CIRCUIT)
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/library.c $(MACHINE) $(CORE)/screen.c -o $(CIRCUIT)/library-edge
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -DREFERENCE -I$(CORE) cosim/library.c $(CORE)/functional.c $(CORE)/keyboard.c $(CORE)/screen.c -o $(CIRCUIT)/library-reference

CIRCUIT_JOBS ?= 6
.PHONY: circuit-library
circuit-library: circuit-library-tools isa-profile
	$(PYTHON) tools/circuit_library.py --jobs $(CIRCUIT_JOBS)

UNDOC = build/undocumented
.PHONY: undocumented undocumented-hdl undocumented-report
$(UNDOC)/probe: cosim/undocumented.c $(CORE)/functional.c cosim/stop.h $(MACHINE) $(wildcard $(CORE)/*.h)
	mkdir -p $(UNDOC)
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(MACHINE) -o $@

$(UNDOC)/controls.vvp: cosim/undocumented_check.sv rtl/probe.sv rtl/p6.sv rtl/control.sv rtl/timing.sv rtl/datapath.sv
	mkdir -p $(UNDOC)
	iverilog -g2012 -Wall -s undocumented_check -o $@ $^

undocumented-hdl: cosim $(UNDOC)/controls.vvp
	$(PYTHON) tools/undocumented.py --hdl

undocumented: cosim $(UNDOC)/probe $(UNDOC)/controls.vvp
	$(PYTHON) tools/undocumented.py $(if $(OPCODE),--opcode $(OPCODE))

undocumented-report: override OPCODE =
.PHONY: alias-replay
alias-replay: circuit-library-tools isa-profile p7-audit-baseline
	mkdir -p $(UNDOC)
	PYTHONPATH=. $(PYTHON) tools/aliases.py

undocumented-report: alias-replay undocumented-formal undocumented-sequences cosim isa-profile $(UNDOC)/probe $(UNDOC)/controls.vvp
	$(PYTHON) tools/undocumented.py --report

$(UNDOC)/deep: cosim/deep.c cosim/power.h cosim/stop.h $(MACHINE) $(wildcard $(CORE)/*.h)
	mkdir -p $(UNDOC)
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(MACHINE) -o $@

PROBE_RTL = rtl/probe.sv rtl/p6.sv rtl/control.sv rtl/timing.sv rtl/datapath.sv
$(UNDOC)/seq.vvp: cosim/probe_seq.sv $(PROBE_RTL)
	mkdir -p $(UNDOC)
	iverilog -g2012 -Wall -s probe_seq -o $@ $^

.PHONY: undocumented-formal
undocumented-formal:
	mkdir -p $(UNDOC)
	yosys -ql $(UNDOC)/sat.log -p 'read_verilog -sv $(PROBE_RTL) cosim/decimal_projection.sv cosim/probe_sat.sv; prep -top probe_sat -flatten; sat -verify -prove bad 0 -show-inputs'

.PHONY: undocumented-sequences undocumented-deep
undocumented-sequences: $(UNDOC)/deep $(UNDOC)/seq.vvp
	$(PYTHON) tools/deep.py $(if $(OPCODE),--opcode $(OPCODE))

undocumented-deep: undocumented-sequences undocumented-formal undocumented

.PHONY: p7-evidence
p7-evidence:
	$(PYTHON) -m tools.p7_evidence

AUDIT = build/p7/audit
$(AUDIT)/runner: cosim/p7_audit.c cosim/rally.h cosim/adc.h $(CORE)/functional.c $(CORE)/keyboard.c $(CORE)/screen.c $(wildcard $(CORE)/*.h)
	mkdir -p $(AUDIT)
	$(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c $(CORE)/screen.c -o $@

AUDIT_JOBS ?= 6
.PHONY: p7-audit-baseline p7-audit p7-audit-alternatives p7-audit-circuit p7-audit-report
p7-audit-baseline: $(AUDIT)/runner functional workload-catalog
	$(PYTHON) -m tools.p7_corpus
	$(PYTHON) -m tools.p7_audit baseline --jobs $(AUDIT_JOBS)

p7-audit: p7-audit-baseline
	$(PYTHON) -m tools.p7_audit bits --jobs $(AUDIT_JOBS) $(if $(ADDRESS),--address $(ADDRESS)) $(if $(BIT),--bit $(BIT))

p7-audit-alternatives: override ADDRESS =
p7-audit-alternatives: override BIT =
p7-audit-alternatives: p7-audit
	$(PYTHON) -m tools.p7_audit alternatives --jobs $(AUDIT_JOBS)

p7-audit-circuit: p7-audit-alternatives circuit-library-tools
	$(PYTHON) -m tools.p7_audit circuit --jobs $(AUDIT_JOBS)

p7-audit-report: p7-audit-circuit firmware-listings
	$(PYTHON) -m tools.p7_report

test: $(AUDIT)/runner

.PHONY: cassette-fetch
cassette-fetch:
	git lfs pull -I "captures/cassettes/**" -X ""
	cd captures/cassettes && sha256sum -c SHA256SUMS

.PHONY: cassette-hdl cassette-test
build/cassette/crb: cosim/crb.c $(CORE)/crb.h
	mkdir -p build/cassette
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< -o $@

cassette-hdl: build/cassette/crb
	$(PYTHON) -c 'from pathlib import Path; import subprocess; Path("build/cassette/cells.bin").write_bytes(b"".join(subprocess.check_output(["$<","encode",o,p],input=bytes(range(256))) for o in ("msb","lsb") for p in ("even","odd")))'
	iverilog -g2012 -Wall -s crb_check -o build/cassette/check rtl/crb.sv cosim/crb_check.sv
	vvp build/cassette/check

test: cassette-hdl

CASSETTE_PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,$(PYTHON))
.PHONY: cassette-analyze cassette-recover cassette-recovery-test
cassette-analyze:
	$(CASSETTE_PYTHON) -m tools.capture_signal

cassette-recover: cassette-analyze functional circuit-library-tools
	$(CASSETTE_PYTHON) -m tools.capture_recovery

cassette-recovery-test: cassette-analyze functional circuit-library-tools
	$(CASSETTE_PYTHON) -m unittest tools.capture_checks
	$(CASSETTE_PYTHON) -m tools.capture_recovery --check

cassette-test: cassette-hdl functional
	PYTHONDONTWRITEBYTECODE=1 $(CASSETTE_PYTHON) -m tools.cassette_checks
	PYTHONDONTWRITEBYTECODE=1 $(CASSETTE_PYTHON) -m tools.cassette_replay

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
.PHONY: trainer-test trainer-coverage trainer-search trainer-diff trainer-report
test: trainer-test trainer-manual-test
trainer-test trainer-search trainer-diff: terminal
trainer-search trainer-diff: assembler
trainer-coverage trainer-report: firmware-analyze
trainer-diff trainer-report: circuit-library-tools
trainer-test trainer-search trainer-coverage trainer-diff trainer-report:
	$(PYTHON) -m tools.trainer_coverage $(patsubst trainer-%,%,$@) --jobs $(CIRCUIT_JOBS) --seed $(TRAINER_SEED) --count $(TRAINER_COUNT) $(if $(TRAINER_CORPUS),--corpus "$(TRAINER_CORPUS)")

.PHONY: trainer-manual-test trainer-manual-report trainer-manual-diff
trainer-manual-test trainer-manual-report trainer-manual-diff: terminal keyprobe
trainer-manual-diff: circuit-library-tools
trainer-manual-test trainer-manual-report trainer-manual-diff:
	$(PYTHON) -m tools.trainer_manual --jobs $(CIRCUIT_JOBS) $(if $(filter trainer-manual-diff,$@),--circuit)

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
	$(PYTHON) -m tools.equivalence ci --standalone

.PHONY: rattle-restore rattle-spec rattle-check rattle-prove rattle-diff rattle-bench rattle-report
rattle-restore rattle-spec rattle-check rattle-prove rattle-diff rattle-bench rattle-report:
	$(PYTHON) -m tools.rattle $(@:rattle-%=%)

build/rattle/native: cosim/rattle.c $(CORE)/alu.c $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p build/rattle
	$(W2CC) -O3 $(filter %.c,$^) -o $@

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
	$(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

.PHONY: firmware-cassette-search firmware-cassette-verify
firmware-cassette-verify: circuit-library-tools
firmware-cassette-search firmware-cassette-verify: functional
	$(PYTHON) -c 'from tools.trainer import prepare; prepare()'
	$(PYTHON) -m tools.trainer_cassette $(if $(filter firmware-cassette-verify,$@),--verify)
	$(if $(filter firmware-cassette-verify,$@),$(PYTHON) -m tools.trainer_block --jobs $(CIRCUIT_JOBS))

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
firmware-audit firmware-search firmware-audit-verify: override RESTORED = 1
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
cpu-accuracy-export: cpu-accuracy-report browser
	$(PYTHON) -m tools.export_audit accuracy

firmware-export: override RESTORED = 1
firmware-export: firmware-reader firmware-verify
	node tools/check-audit.mjs
	$(PYTHON) -m tools.export_audit firmware

p7-audit-export: p7-audit-report browser
	$(PYTHON) -m tools.export_audit p7

.PHONY: firmware-reader reader-test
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
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

.PHONY: firmware-digits
firmware-digits: trainer functional build/functional/firmware-digits
	build/functional/firmware-digits build/trainer/rom.bin build/functional/p7.bin

build/keyboard-edges: cosim/keyboard_edges.c cosim/contact_schedule.h cosim/daro.h cosim/p12_trial.h $(CORE)/cassette.h cosim/edge_trace.h cosim/power.h $(MACHINE) $(CORE)/screen.c
	mkdir -p build
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(MACHINE) $(CORE)/screen.c -o $@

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
	iverilog -g2012 -Wall -s guarded_cases -o $@ $^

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

# Four-state boot checks always use Icarus. Accelerate long resolved
# sessions with Verilator when available. Set TRAINER_SIM=iverilog to opt out.
TRAINER_SIM ?= $(if $(shell command -v verilator),verilator,iverilog)
TRAINER_JOBS ?= 3
TRAINER_RTL = build/trainer-rtl
TRAINER_SV = cosim/startup_integrated.sv cosim/boot_devices.sv $(wildcard rtl/*.sv)
$(TRAINER_RTL)/obj/Vstartup_integrated: $(TRAINER_SV)
	mkdir -p $(TRAINER_RTL)
	verilator --binary --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 --Mdir $(TRAINER_RTL)/obj -Wno-fatal $(filter %.sv,$^)

$(TRAINER_RTL)/vectors: cosim/console_vectors.c $(CORE)/keyboard.c $(CORE)/screen.c
	mkdir -p $(TRAINER_RTL)
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $^ -o $@

$(TRAINER_RTL)/console.vvp: cosim/console_check.sv cosim/boot_devices.sv rtl/console.sv rtl/peripherals.sv rtl/bosgi.sv | build/bosgi/masks.hex
	mkdir -p $(TRAINER_RTL)
	iverilog -g2012 -Wall -s console_check -o $@ $^

.PHONY: keyboard-rtl crt-rtl trainer-peripherals-diff trainer-boot-integrated-diff trainer-keyboard-integrated-diff trainer-rtl-matrix
keyboard-rtl crt-rtl: $(TRAINER_RTL)/vectors $(TRAINER_RTL)/console.vvp
	$< $(@:%-rtl=%) >$(TRAINER_RTL)/$(@:%-rtl=%).vec
	vvp $(TRAINER_RTL)/console.vvp +$(@:%-rtl=%)
trainer-peripherals-diff: keyboard-rtl crt-rtl trainer-keyboard-integrated-diff
trainer-boot-integrated-diff trainer-keyboard-integrated-diff trainer-rtl-matrix: trainer build/keyboard-edges build/keyboard.vvp
	$(PYTHON) -m tools.trainer_rtl $(if $(findstring matrix,$@),matrix,$(if $(findstring keyboard,$@),key,boot))

.PHONY: trainer-rtl-smoke trainer-rtl-arithmetic trainer-rtl-programs trainer-rtl-verify
trainer-rtl-verify: keyboard-rtl crt-rtl
trainer-rtl-smoke trainer-rtl-arithmetic trainer-rtl-programs trainer-rtl-verify: trainer build/keyboard-edges build/keyboard.vvp $(if $(filter verilator,$(TRAINER_SIM)),$(TRAINER_RTL)/obj/Vstartup_integrated)
	$(PYTHON) -m tools.trainer_rtl $(@:trainer-rtl-%=%) --jobs $(TRAINER_JOBS) $(if $(filter verilator,$(TRAINER_SIM)),--verilator)

test: keyboard-rtl crt-rtl trainer-rtl-smoke

.PHONY: decimal-rtl
decimal-rtl:
	mkdir -p $(TRAINER_RTL)
	iverilog -g2012 -Wall -s decimal_check -o $(TRAINER_RTL)/decimal.vvp rtl/*.sv cosim/decimal_check.sv
	vvp $(TRAINER_RTL)/decimal.vvp
test trainer-rtl-verify: decimal-rtl

build/keyboard.vvp build/startup-integrated.vvp $(TRAINER_RTL)/obj/Vstartup_integrated: cosim/rtl_coverage.svh

RTL_TOOLS = trainer build/keyboard-edges build/keyboard.vvp $(if $(filter verilator,$(TRAINER_SIM)),$(TRAINER_RTL)/obj/Vstartup_integrated)
RTL_ARGS = --jobs $(TRAINER_JOBS) $(if $(filter verilator,$(TRAINER_SIM)),--verilator)
.PHONY: rtl-coverage rtl-coverage-report rtl-coverage-verify
rtl-coverage rtl-coverage-verify: functional workload-catalog $(RTL_TOOLS)
	$(PYTHON) -m tools.rtl_coverage $(RTL_ARGS) $(if $(findstring verify,$@),--verify)
rtl-coverage-report: rtl-coverage
	cat build/rtl-coverage/report.md

.PHONY: decimal-gates decimal-exhaustive decimal-integrated-diff decimal-firmware-replay decimal-verify
decimal-gates:
	mkdir -p $(TRAINER_RTL)
	iverilog -g2012 -Wall -s correction_check -o $(TRAINER_RTL)/correction.vvp rtl/*.sv cosim/correction_check.sv
	vvp $(TRAINER_RTL)/correction.vvp
decimal-exhaustive: decimal-gates decimal-rtl
decimal-integrated-diff: trainer-rtl-arithmetic
.PHONY: decimal-corpus
decimal-corpus: functional workload-catalog circuit-library-tools
	$(PYTHON) -m tools.p7_corpus
decimal-firmware-replay: decimal-corpus $(RTL_TOOLS)
	$(PYTHON) -m tools.decimal_rtl $(RTL_ARGS)
decimal-verify: decimal-exhaustive decimal-integrated-diff decimal-firmware-replay
test: decimal-gates

$(TRAINER_RTL)/media.vvp: cosim/media_check.sv rtl/crb.sv
	mkdir -p $(TRAINER_RTL)
	iverilog -g2012 -Wall -s media_check -o $@ $^

.PHONY: printer-rtl cassette-rtl printer-integrated-diff cassette-integrated-diff peripherals-rtl-verify
printer-integrated-diff cassette-integrated-diff peripherals-rtl-verify: $(RTL_TOOLS) $(TRAINER_RTL)/media.vvp
	$(PYTHON) -m tools.peripheral_rtl $(firstword $(subst -, ,$(subst peripherals-rtl-verify,verify,$@))) $(RTL_ARGS)

$(TRAINER_RTL)/peripherals.vvp: cosim/peripheral_check.sv cosim/boot_devices.sv rtl/console.sv rtl/peripherals.sv rtl/bosgi.sv | build/bosgi/masks.hex
	mkdir -p $(TRAINER_RTL)
	iverilog -g2012 -Wall -s peripheral_check -o $@ $^
printer-rtl: $(TRAINER_RTL)/peripherals.vvp
	vvp $< +daro +reset_polls=1 +print_delay=1
cassette-rtl: $(TRAINER_RTL)/peripherals.vvp
	vvp $< +p12 +byte_polls=1 +rewind_polls=1
test peripherals-rtl-verify: printer-rtl cassette-rtl

# Use the just-verified cases as one corpus. Never run two writers for
# the same transcript concurrently.
.PHONY: rtl-verify
rtl-verify: trainer-rtl-verify decimal-exhaustive decimal-firmware-replay peripherals-rtl-verify cassette-hdl keyboard-integrated-diff raw-boot-diff
	$(PYTHON) -m tools.rtl_coverage $(RTL_ARGS) --verify --integrated

.PHONY: rtl-four-state
rtl-four-state: trainer build/keyboard-edges build/keyboard.vvp
	$(PYTHON) -m tools.trainer_rtl four-state
rtl-verify: $(if $(filter verilator,$(TRAINER_SIM)),rtl-four-state)

$(TRAINER_RTL)/obj8/Vstartup_integrated: $(TRAINER_SV) cosim/rtl_coverage.svh
	mkdir -p $(TRAINER_RTL)
	verilator --binary --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 -GEXPANSION=1 --Mdir $(TRAINER_RTL)/obj8 -Wno-fatal $(filter %.sv,$^)
build/keyboard8.vvp: $(TRAINER_SV) cosim/rtl_coverage.svh | build/bosgi/masks.hex
	iverilog -g2012 -Wall -s startup_integrated -Pstartup_integrated.GUARDED=1 -Pstartup_integrated.EXPANSION=1 -o $@ $(filter %.sv,$^)
$(TRAINER_RTL)/obj-timed/Vstartup_integrated: $(TRAINER_SV) cosim/rtl_coverage.svh
	mkdir -p $(TRAINER_RTL)
	verilator --binary --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 -GDECIMAL_TIMING=1 --Mdir $(TRAINER_RTL)/obj-timed -Wno-fatal $(filter %.sv,$^)
build/keyboard-timed.vvp: $(TRAINER_SV) cosim/rtl_coverage.svh | build/bosgi/masks.hex
	iverilog -g2012 -Wall -s startup_integrated -Pstartup_integrated.GUARDED=1 -Pstartup_integrated.DECIMAL_TIMING=1 -o $@ $(filter %.sv,$^)

.PHONY: decimal-timing
decimal-timing:
	mkdir -p $(TRAINER_RTL)
	iverilog -g2012 -Wall -s decimal_timing_check -o $(TRAINER_RTL)/timing.vvp rtl/*.sv cosim/decimal_projection.sv cosim/decimal_timing_check.sv
	vvp $(TRAINER_RTL)/timing.vvp

.PHONY: expansion-boundaries
expansion-boundaries:
	mkdir -p $(TRAINER_RTL)
	iverilog -g2012 -Wall -s expansion_check -o $(TRAINER_RTL)/expansion.vvp rtl/*.sv cosim/expansion_check.sv
	vvp $(TRAINER_RTL)/expansion.vvp

.PHONY: decimal-timing-formal
# The second SAT invocation must find a counterexample to "second is
# always zero". This guards against a vacuous safety proof.
decimal-timing-formal: undocumented-formal
	mkdir -p $(TRAINER_RTL)
	yosys -ql $(TRAINER_RTL)/decimal-sat.log -p 'read_verilog -sv rtl/decimal.sv rtl/flags.sv rtl/datapath.sv rtl/alu.sv cosim/decimal_timing_sat.sv; prep -top decimal_timing_sat -flatten; async2sync; opt; sat -seq 32 -set-at 1 clear 1 -prove bad 0 -verify -show-inputs; sat -seq 32 -set-at 1 clear 1 -prove second 0 -falsify -show-inputs'

TIMED_TOOLS = trainer build/keyboard-edges build/keyboard-timed.vvp $(if $(filter verilator,$(TRAINER_SIM)),$(TRAINER_RTL)/obj-timed/Vstartup_integrated)
EXPANSION_TOOLS = $(RTL_TOOLS) build/keyboard8.vvp $(if $(filter verilator,$(TRAINER_SIM)),$(TRAINER_RTL)/obj8/Vstartup_integrated)
.PHONY: decimal-timing-diff decimal-timing-firmware decimal-timing-verify
decimal-timing-diff: $(TIMED_TOOLS)
	$(PYTHON) -m tools.trainer_rtl timing $(RTL_ARGS)
decimal-timing-firmware: $(TIMED_TOOLS) decimal-corpus
	$(PYTHON) -m tools.decimal_rtl --timed $(RTL_ARGS)
decimal-timing-verify: decimal-timing decimal-timing-formal decimal-timing-diff decimal-timing-firmware

.PHONY: ram64-investigate
ram64-investigate: functional circuit-library-tools
	$(PYTHON) -m tools.ram64

.PHONY: expansion-rtl expansion-integrated-diff expansion-programs expansion-verify
expansion-rtl: expansion-boundaries $(EXPANSION_TOOLS)
	$(PYTHON) -m tools.expansion_rtl --probe
	$(PYTHON) -m tools.trainer_rtl matrix --ram 8
expansion-integrated-diff: $(EXPANSION_TOOLS)
	$(PYTHON) -m tools.expansion_rtl --limits $(RTL_ARGS)
expansion-programs: functional workload-catalog $(EXPANSION_TOOLS)
	$(PYTHON) -m tools.expansion_rtl $(RTL_ARGS)
expansion-verify: expansion-rtl expansion-integrated-diff expansion-programs

test: decimal-timing expansion-boundaries

RTL_SEARCH_LIMIT ?= 2
RTL_SEARCH_ARGS = $(RTL_ARGS) --seed $(TRAINER_SEED) --count $(TRAINER_COUNT) --limit $(RTL_SEARCH_LIMIT)
.PHONY: rtl-gaps rtl-search rtl-minimize rtl-discoveries-verify rtl-replay rtl-extended-verify
# Preserve a full integrated report when present. A clean checkout first
# builds the program baseline. Run rtl-verify to refresh the larger corpus.
build/rtl-coverage/coverage.json:
	$(MAKE) rtl-coverage-verify
rtl-gaps rtl-search rtl-minimize rtl-discoveries-verify: build/rtl-coverage/coverage.json
rtl-search rtl-minimize rtl-discoveries-verify: trainer functional workload-catalog
rtl-discoveries-verify rtl-replay: $(RTL_TOOLS)
rtl-gaps rtl-search rtl-minimize rtl-discoveries-verify:
	$(PYTHON) -m tools.rtl_search $(if $(findstring discoveries,$@),verify,$(@:rtl-%=%)) $(RTL_SEARCH_ARGS)
rtl-replay: functional
	$(PYTHON) -m tools.rtl_search verify --replay "$(CASE)" $(RTL_ARGS)
rtl-extended-verify: rtl-verify decimal-timing-verify expansion-verify
	$(PYTHON) -m tools.rtl_search verify --extended $(RTL_SEARCH_ARGS)

RESEARCH = build/rtl-performance
$(RESEARCH)/edges: cosim/keyboard_edges.c cosim/branch.h cosim/contact_schedule.h cosim/daro.h cosim/p12_trial.h cosim/edge_trace.h cosim/power.h $(MACHINE) $(CORE)/screen.c
	mkdir -p $(RESEARCH)
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -DISKRA_FORK -I$(CORE) $< $(MACHINE) $(CORE)/screen.c -o $@
$(RESEARCH)/fork/Vstartup_integrated $(RESEARCH)/fork8/Vstartup_integrated: $(TRAINER_SV) cosim/rtl_coverage.svh cosim/checkpoint.cpp
	mkdir -p $(RESEARCH)
	verilator --cc --exe --build --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -DISKRA_FORK -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 $(if $(findstring fork8,$@),-GEXPANSION=1) --Mdir $(@D) -Wno-fatal $(filter %.sv,$^) $(abspath cosim/checkpoint.cpp)

.PHONY: decimal-invalid-exhaustive rtl-checkpoint-verify decimal-invalid-verify
decimal-invalid-exhaustive: decimal-gates decimal-rtl
	mkdir -p build/decimal-invalid
	verilator --binary --timing -j $(TRAINER_JOBS) -Wno-UNOPTFLAT --top-module invalid_check --Mdir build/decimal-invalid/obj rtl/decimal.sv rtl/flags.sv rtl/datapath.sv rtl/alu.sv cosim/invalid_check.sv
	build/decimal-invalid/obj/Vinvalid_check
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/invalid_reference.c $(CORE)/functional.c $(CORE)/keyboard.c -o build/decimal-invalid/reference
	build/decimal-invalid/reference <build/decimal-invalid/rails.tsv >build/decimal-invalid/bytes.tsv
rtl-checkpoint-verify decimal-invalid-verify: trainer build/bosgi/masks.hex $(RESEARCH)/edges $(RESEARCH)/fork/Vstartup_integrated
	$(PYTHON) -m tools.rtl_trials $(if $(findstring invalid,$@),invalid,checkpoint) --jobs $(TRAINER_JOBS)
decimal-invalid-verify: decimal-invalid-exhaustive

.PHONY: decimal-net-audit decimal-timing-proof decimal-timing-wave rtl-performance-verify rtl-benchmark rtl-research-verify
decimal-net-audit:
	$(PYTHON) -m tools.decimal_nets
decimal-timing-proof: decimal-net-audit decimal-timing-formal decimal-timing
decimal-timing-wave: decimal-timing
	vvp $(TRAINER_RTL)/timing.vvp +wave
# Reproduce the original compiler settings independently of the fast build.
$(TRAINER_RTL)/ref/Vstartup_integrated $(TRAINER_RTL)/ref8/Vstartup_integrated: $(TRAINER_SV) cosim/rtl_coverage.svh
	mkdir -p $(@D)
	verilator --binary --timing -DISKRA_RESOLVED -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 $(if $(findstring ref8,$@),-GEXPANSION=1) --Mdir $(@D) -Wno-fatal $(filter %.sv,$^)
rtl-performance-verify: $(TRAINER_RTL)/ref/Vstartup_integrated $(RTL_TOOLS) $(TRAINER_RTL)/obj/Vstartup_integrated rtl-checkpoint-verify
	ulimit -c 0; $(PYTHON) -m tools.rtl_performance --quick
rtl-benchmark: $(TRAINER_RTL)/ref/Vstartup_integrated $(TRAINER_RTL)/ref8/Vstartup_integrated $(EXPANSION_TOOLS) $(TRAINER_RTL)/obj/Vstartup_integrated $(TRAINER_RTL)/obj8/Vstartup_integrated functional workload-catalog
	ulimit -c 0; $(PYTHON) -m tools.rtl_performance
rtl-research-verify: rtl-extended-verify rtl-performance-verify decimal-timing-proof decimal-invalid-verify

# Research variants keep the original resolved and four-state builds available.
NEXT_RTL = $(TRAINER_RTL)/packed/Vstartup_integrated $(TRAINER_RTL)/packed8/Vstartup_integrated
$(NEXT_RTL): $(TRAINER_SV) cosim/rtl_coverage.svh
	mkdir -p $(@D)
	verilator --binary --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -DISKRA_PACKED -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 $(if $(findstring 8/,$@),-GEXPANSION=1) --Mdir $(@D) -Wno-fatal $(filter %.sv,$^)

PHYSICAL = rtl/control.sv rtl/alu.sv rtl/datapath.sv rtl/flags.sv cosim/decimal_physical.sv
.PHONY: decimal-physical-verify
decimal-physical-verify: decimal-net-audit decimal-invalid-exhaustive
	iverilog -g2012 -Wall -s physical_wave -o build/decimal-invalid/correction.vvp $(PHYSICAL)
	vvp build/decimal-invalid/correction.vvp
	yosys -ql build/decimal-invalid/physical.log -p 'read_verilog -sv $(PHYSICAL); prep -top physical_sat -flatten; sat -verify -prove bad 0 -show-inputs; sat -set distinguish 1 -set sub 0 -show-inputs -show x -show y -dump_json build/decimal-invalid/add-witness.json; sat -set distinguish 1 -set sub 1 -show-inputs -show x -show y -dump_json build/decimal-invalid/sub-witness.json'
	test "$$(grep -c 'SAT solving finished - model found' build/decimal-invalid/physical.log)" = 2

PROFILE_RTL = $(TRAINER_RTL)/profile/Vstartup_integrated $(TRAINER_RTL)/profile8/Vstartup_integrated
$(PROFILE_RTL): $(TRAINER_SV) cosim/rtl_coverage.svh cosim/profile.cpp
	mkdir -p $(@D)
	verilator --binary --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -DISKRA_PROFILE -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 $(if $(findstring 8/,$@),-GEXPANSION=1) --Mdir $(@D) -Wno-fatal $(filter %.sv,$^) $(abspath cosim/profile.cpp)

.PHONY: rtl-checkpoint-extended decimal-entier-verify
rtl-checkpoint-extended: trainer functional workload-catalog build/bosgi/masks.hex $(RESEARCH)/edges $(RESEARCH)/fork/Vstartup_integrated $(RESEARCH)/fork8/Vstartup_integrated
	$(PYTHON) -m tools.rtl_trials extended
decimal-entier-verify: trainer build/bosgi/masks.hex $(RESEARCH)/edges $(RESEARCH)/fork/Vstartup_integrated
	$(PYTHON) -m tools.entier

.PHONY: rtl-profile rtl-performance-extended
rtl-profile: $(PROFILE_RTL) $(NEXT_RTL) $(EXPANSION_TOOLS) trainer functional workload-catalog
	$(PYTHON) -m tools.rtl_windows profile
rtl-performance-extended: rtl-profile rtl-checkpoint-extended
	$(PYTHON) -m tools.rtl_windows full

.PHONY: rtl-packed-verify
rtl-packed-verify: memory expansion-boundaries
	iverilog -g2012 -Wall -DISKRA_PACKED -s memory_check -o $(TRAINER_RTL)/packed-memory.vvp rtl/ram.sv rtl/memory.sv cosim/memory_check.sv
	vvp $(TRAINER_RTL)/packed-memory.vvp
	iverilog -g2012 -Wall -DISKRA_PACKED -s expansion_check -o $(TRAINER_RTL)/packed-expansion.vvp rtl/*.sv cosim/expansion_check.sv
	vvp $(TRAINER_RTL)/packed-expansion.vvp
rtl-profile: rtl-packed-verify
rtl-research-verify: decimal-physical-verify decimal-entier-verify rtl-checkpoint-extended rtl-packed-verify
.PHONY: rtl-fast
rtl-fast: $(NEXT_RTL) rtl-packed-verify build/keyboard-edges build/bosgi/masks.hex trainer functional workload-catalog
	$(PYTHON) -m tools.rtl_windows fast

BATCH_RTL = $(RESEARCH)/batch/Vstartup_integrated $(RESEARCH)/batch8/Vstartup_integrated
$(BATCH_RTL): $(TRAINER_SV) cosim/rtl_coverage.svh cosim/checkpoint.cpp
	mkdir -p $(RESEARCH)
	verilator --cc --exe --build --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -DISKRA_PACKED -DISKRA_FORK -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 $(if $(findstring batch8,$@),-GEXPANSION=1) --Mdir $(@D) -Wno-fatal $(filter %.sv,$^) $(abspath cosim/checkpoint.cpp)

.PHONY: rtl-ram-proof rtl-checkpoint-batch rtl-checkpoint-benchmark rtl-explore rtl-explore-extended rtl-explore-verify rtl-explore-report rtl-discovery-verify
rtl-ram-proof: rtl-packed-verify
	$(PYTHON) -m tools.ram_proof

BATCH_TOOLS = rtl-ram-proof $(RESEARCH)/edges $(BATCH_RTL) trainer functional workload-catalog build/bosgi/masks.hex
rtl-checkpoint-batch: $(BATCH_TOOLS)
	ulimit -c 0; $(PYTHON) -m tools.rtl_batch
rtl-checkpoint-benchmark: rtl-checkpoint-batch
	cat build/rtl-explore/benchmark.json

# A clean build needs the long expansion, timing and discovery baseline once.
build/rtl-search/combined/coverage.json:
	$(MAKE) rtl-extended-verify

EXPLORE_ARGS ?= --jobs $(TRAINER_JOBS)
rtl-explore rtl-explore-extended: build/rtl-search/combined/coverage.json $(BATCH_TOOLS) $(EXPANSION_TOOLS)
	ulimit -c 0; $(PYTHON) -m tools.rtl_explore run $(if $(findstring extended,$@),--extended --generations 10 --count 1024) $(EXPLORE_ARGS)
rtl-explore-verify: $(BATCH_TOOLS) $(EXPANSION_TOOLS)
	ulimit -c 0; $(PYTHON) -m tools.rtl_explore verify --jobs $(TRAINER_JOBS)
rtl-explore-report:
	$(PYTHON) -m tools.rtl_explore report
rtl-discovery-verify: rtl-checkpoint-batch rtl-explore-verify
	$(PYTHON) -m unittest discover -s tests -p test_rtl_explore.py

.PHONY: p12-check p12-cosim cassette-physical-test cassette-physical-replay cassette-physical-report
P12 = build/physical
$(P12)/check: cosim/p12_check.c cosim/physical.h $(CORE)/p12.h $(CORE)/drive005.h $(CORE)/cassette.h
	mkdir -p $(@D)
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< -o $@

$(P12)/check.vvp: rtl/p12.sv cosim/p12_check.sv
	mkdir -p $(@D)
	iverilog -g2012 -Wall -s p12_check -o $@ $^

p12-check: $(P12)/check $(P12)/check.vvp
	rm -f $(P12)/pins.vec
	ISKRA_P12_VECTORS=$(P12)/pins.vec $(P12)/check
	vvp $(P12)/check.vvp +file=$(P12)/pins.vec $(if $(VCD),+vcd=$(P12)/pins.vcd)

test: p12-check

p12-cosim: p12-check functional trainer circuit-library-tools
	$(PYTHON) -m tools.physical synthetic --jobs $(CIRCUIT_JOBS) --edge
	vvp $(P12)/check.vvp +file=$(P12)/save-p7-reference.vec

cassette-physical-test: p12-cosim

cassette-physical-replay: functional circuit-library-tools $(P12)/check.vvp
	$(CASSETTE_PYTHON) -m tools.physical replay --jobs $(CIRCUIT_JOBS)
	vvp $(P12)/check.vvp +file=$(P12)/stereo-080-reference.vec

cassette-physical-report: cassette-physical-test cassette-physical-replay
	$(PYTHON) -m tools.physical report

.PHONY: quorum quorum-logic quorum-memory quorum-stack quorum-lookup quorum-decimal quorum-negative quorum-ci quorum-restore quorum-firmware quorum-replay quorum-report
quorum quorum-firmware: cpu-decimal
quorum-ci: quorum-restore
quorum:
	$(PYTHON) -m tools.quorum all
quorum-logic quorum-memory quorum-stack quorum-lookup quorum-decimal quorum-negative quorum-ci quorum-restore quorum-firmware quorum-report:
	$(PYTHON) -m tools.quorum $(@:quorum-%=%)
quorum-replay:
	$(PYTHON) -m tools.quorum replay --case "$(CASE)"

.PHONY: rtl-formal rtl-sva rtl-sva-memory rtl-sva-decimal rtl-sva-timing rtl-lec rtl-lec-ram rtl-lec-alu
.PHONY: rtl-formal-negative rtl-formal-ci rtl-formal-report
rtl-formal:
	$(PYTHON) -m tools.rtl_formal all
rtl-sva rtl-sva-memory rtl-sva-decimal rtl-sva-timing rtl-lec rtl-lec-ram rtl-lec-alu:
	$(PYTHON) -m tools.rtl_formal $(@:rtl-%=%)
rtl-formal-negative rtl-formal-ci rtl-formal-report:
	$(PYTHON) -m tools.rtl_formal $(@:rtl-formal-%=%)

.PHONY: isa-check
isa-check: assembler
	$(PYTHON) -m tools.isa_manual

# Supply a prebuilt Lake in PATH or via LAKE. No compiler bootstrap.
LAKE ?= lake
.PHONY: isa-lean isa-proofs isa-diff isa-peers
isa-lean:
	cd isa/lean && $(LAKE) build isa-batch
isa-proofs: isa-lean
	! grep -En '\b(sorry|admit|axiom|native_decide)\b' isa/lean/*.lean isa/lean/Iskra/*.lean
	cd isa/lean && $(LAKE) build Iskra.Proofs
isa-diff: isa-check isa-proofs
	$(PYTHON) -m tools.isa_diff
isa-peers: isa-lean quorum-restore
	$(PYTHON) -m tools.isa_peers

.PHONY: isa isa-web isa-pdf isa-translation
isa: isa-diff isa-translation isa-pdf
isa-web isa-pdf: isa-check
	$(PYTHON) -m tools.isa_publish $(@:isa-%=%)
isa-translation:
	$(PYTHON) -m tools.isa_publish translation

.PHONY: isa-audit isa-audit-control isa-audit-flags isa-audit-decimal isa-audit-report isa-audit-all
isa-audit: isa-check
	$(PYTHON) -m tools.isa_audit check
isa-audit-control isa-audit-decimal isa-audit-flags: isa-audit
	$(PYTHON) -m tools.isa_probes $(@:isa-audit-%=%)
isa-audit-decimal: decimal-gates
isa-audit-flags: flag-timing
isa-audit-report: isa-audit-control isa-audit-decimal isa-audit-flags
	$(PYTHON) -m tools.isa_audit directed
isa-audit-all: isa-audit-report decimal-invalid-exhaustive isa-diff isa-peers quorum-ci
	$(PYTHON) -m tools.isa_probes sweep
	$(PYTHON) -m tools.isa_audit full

.PHONY: literature-fetch literature-verify
literature-fetch literature-verify:
	$(PYTHON) -m tools.archive $@

.PHONY: basic-identify
basic-identify:
	$(PYTHON) -m tools.basic_identify

.PHONY: nord4-test rostov-test literature-test literature-diff literature-report
nord4-test rostov-test literature-test literature-diff: functional circuit-library-tools
nord4-test:
	$(PYTHON) -c 'from tools.nord4 import verify; verify()'
rostov-test:
	$(PYTHON) -c 'from tools.rostov import verify; verify()'
test: literature-test
literature-test literature-diff:
	$(PYTHON) -m tools.literature $(if $(filter literature-diff,$@),--circuit)
literature-report: literature-verify basic-identify literature-diff
	$(PYTHON) -m tools.literature --report

.PHONY: literature-export
literature-export: literature-report
	$(PYTHON) -m tools.literature --publish

$(CIRCUIT)/output-search: cosim/output_search.c $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(CIRCUIT)
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

DEEP_CHECKS = cassette-grammar-test p7-output-diff nord4-operator-test nord4-analysis trainer-defect-search rostov-bus-test
.PHONY: $(DEEP_CHECKS) p7-output-probe p7-output-search literature-deep-report cassette-grammar-smoke
$(DEEP_CHECKS) p7-output-probe p7-output-search cassette-grammar-smoke: functional circuit-library-tools
test: cassette-grammar-smoke
cassette-grammar-smoke:
	$(PYTHON) -c 'from tools.cassette_grammar import verify; verify(False)'
cassette-grammar-test:
	$(PYTHON) -m tools.cassette_grammar
p7-output-search p7-output-diff: $(CIRCUIT)/output-search
p7-output-probe p7-output-search p7-output-diff:
	$(PYTHON) -m tools.p7_output $(patsubst p7-output-%,%,$@)
nord4-operator-test:
	$(PYTHON) -m tools.nord4_operator
nord4-analysis:
	$(PYTHON) -m tools.nord4_analysis
trainer-defect-search:
	$(PYTHON) -m tools.trainer_defects
rostov-bus-test:
	$(PYTHON) -m tools.rostov_bus
literature-deep-report: $(DEEP_CHECKS)
	$(PYTHON) -m tools.literature_deep

APPLIED_TESTS := metallurgy-test configurations-test tallinn-test industrial-test wood-test vnimi-test engineering-test
.PHONY: $(APPLIED_TESTS) literature-extra-test literature-extra-diff literature-extra-report literature-extra-verify
$(APPLIED_TESTS) literature-extra-test literature-extra-diff: functional circuit-library-tools
$(APPLIED_TESTS):
	$(PYTHON) -m tools.applied $(@:-test=)
literature-extra-test literature-extra-diff:
	$(PYTHON) -m unittest discover -s tests -p test_applied.py
	$(PYTHON) -m tools.applied all $(if $(filter literature-extra-diff,$@),--circuit)
literature-extra-report: literature-extra-diff
	$(PYTHON) -m tools.applied report
literature-extra-verify:
	$(PYTHON) -m tools.applied archive
test: literature-extra-test
literature-report: literature-extra-report

PERMUTE = build/trainer-permute
$(PERMUTE)/runner: cosim/trainer_permute.c cosim/trainer_arithmetic.h cosim/trainer.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(PERMUTE)
	$(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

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
$(TRAINER_ROM)/probe: cosim/trainer_rom.c cosim/trainer.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(TRAINER_ROM)
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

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
	$(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

$(TRAINER_ROM)/certificate: cosim/trainer_certificate.c cosim/trainer.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(TRAINER_ROM)
	$(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

TRAINER_ROM_COUNT ?= 4096
TRAINER_ROM_SEED ?= 1256
TRAINER_ROM_KIB ?= 4
.PHONY: trainer-rom-explore trainer-rom-targets trainer-rom-prove trainer-rom-closure trainer-rom-smoke trainer-rom-export
trainer-rom-smoke: $(TRAINER_ROM)/context-check $(TRAINER_ROM)/media-search $(TRAINER_ROM)/explorer $(TRAINER_ROM)/certificate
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
trainer-rom-export: terminal $(TRAINER_ROM)/certificate $(TRAINER_ROM)/context-check
	$(PYTHON) -m tools.trainer_closure export

$(TRAINER_ROM)/media-search: cosim/trainer_media.c cosim/trainer.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(TRAINER_ROM)
	$(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

$(TRAINER_ROM)/context-check: cosim/trainer_context.c cosim/trainer.h $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(TRAINER_ROM)
	$(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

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
	$(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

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
