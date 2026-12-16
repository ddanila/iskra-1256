PYTHON ?= python3
PY = .venv/bin/python
SCANS = third_party/schematics
.PHONY: all sources inventory schematic-index rom-analysis viewer test manual cosim
all: inventory schematic-index probe keyprobe cosim fetch trace-diff rom-map alu ram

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

test: cosim fetch trace-nested rom-map alu ram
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
MACHINE = $(SEQUENCER) $(CORE)/machine.c $(CORE)/keyboard.c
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
