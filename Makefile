PYTHON ?= python3
PY = .venv/bin/python
SCANS = third_party/schematics
.PHONY: all sources inventory schematic-index rom-analysis viewer test manual cosim
all: inventory schematic-index probe keyprobe cosim fetch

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

test: cosim fetch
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
	$(PYTHON) tools/wiring.py build/p7.xml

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
