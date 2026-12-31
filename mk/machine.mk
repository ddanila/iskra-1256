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
	PYTHONPATH=. $(PYTHON) tools/compatibility.py --index

compatibility compatibility-report: functional
	PYTHONPATH=. $(PYTHON) tools/compatibility.py $(if $(CASE),--case "$(CASE)") $(if $(filter 1,$(FETCH)),--fetch-bottles)

# These need the full catalog. It is built once per run, so naming one of them
# decides its contents for every goal, whichever goal reaches it first.
RESTORED_GOALS = firmware-audit firmware-search firmware-audit-verify firmware-reader firmware-export research-export
$(RESTORED_GOALS): override RESTORED = 1
ifneq ($(filter $(RESTORED_GOALS),$(MAKECMDGOALS)),)
override RESTORED = 1
endif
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
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/screen.c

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
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/assembly.c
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
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -Wno-unused-function -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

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
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(MACHINE) $(CORE)/functional.c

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
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(MACHINE)

.PHONY: decimal-address
$(UNDOC)/decimal-address: cosim/decimal_address.c $(CORE)/functional.c $(MACHINE) $(wildcard $(CORE)/*.h)
	mkdir -p $(UNDOC)
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(MACHINE)
decimal-address: $(UNDOC)/decimal-address
	$<
test: decimal-address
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

# Two boards keep the states small that it copies for each instruction.
$(UNDOC)/deep: cosim/deep.c cosim/power.h cosim/stop.h $(MACHINE) $(wildcard $(CORE)/*.h)
	mkdir -p $(UNDOC)
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -DISKRA_RAM_BOARDS=2 -I$(CORE) $< $(MACHINE)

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
	$(native_build) $(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c $(CORE)/screen.c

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
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $<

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

.PHONY: realtime-test
live-runner: functional workload-catalog
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/realtime.c $(CORE)/functional.c $(CORE)/keyboard.c $(CORE)/screen.c -o build/functional/realtime
realtime-test: live-runner circuit-library-tools
	$(PYTHON) tools/realtime.py

.PHONY: night night-verify
night: live-runner
	$(PYTHON) -m tools.night
night-verify: live-runner circuit-library-tools
	$(PYTHON) -m tools.night --verify

.PHONY: check-realtime-browser
check-realtime-browser: browser realtime-test
	node tools/check-realtime.mjs
check-browser: check-realtime-browser

.PHONY: live-runner cascade cascade-test cascade-bench cascade-verify check-cascade-browser
cascade cascade-test cascade-bench cascade-verify: live-runner
	$(PYTHON) -m tools.cascade $@
cascade-verify: circuit-library-tools
test: cascade-test
check-cascade-browser: browser cascade
	node tools/check-realtime.mjs cascade
check-browser: check-cascade-browser

.PHONY: sokoban sokoban-test sokoban-bench sokoban-verify check-sokoban-browser
sokoban sokoban-test sokoban-bench sokoban-verify: live-runner
	$(PYTHON) -m tools.sokoban $@
sokoban-verify: circuit-library-tools
test: sokoban-test
check-sokoban-browser: browser sokoban
	node tools/check-realtime.mjs sokoban
check-browser: check-sokoban-browser

.PHONY: maze maze-test maze-bench maze-verify check-maze-browser
maze maze-test maze-bench maze-verify: live-runner
	$(PYTHON) -m tools.maze $@
maze-verify: circuit-library-tools
test: maze-test
check-maze-browser: browser maze
	node tools/check-realtime.mjs maze
check-browser: check-maze-browser

.PHONY: game2048 game2048-test game2048-bench game2048-verify check-game2048-browser
game2048 game2048-test game2048-bench game2048-verify: live-runner
	$(PYTHON) -m tools.game2048 $@
game2048-verify: circuit-library-tools
test: game2048-test
check-game2048-browser: browser game2048
	node tools/check-realtime.mjs game2048
check-browser: check-game2048-browser

.PHONY: laser laser-test laser-bench laser-verify check-laser-browser
laser laser-test laser-bench laser-verify: live-runner
	$(PYTHON) -m tools.laser $@
laser-verify: circuit-library-tools
test: laser-test
check-laser-browser: browser laser
	node tools/check-realtime.mjs laser
check-browser: check-laser-browser

.PHONY: xonix xonix-test xonix-bench xonix-verify check-xonix-browser
xonix xonix-test xonix-bench xonix-verify: live-runner
	$(PYTHON) -m tools.xonix $@
xonix-verify: circuit-library-tools
test: xonix-test
check-xonix-browser: browser xonix
	node tools/check-realtime.mjs xonix
check-browser: check-xonix-browser

.PHONY: junkyard junkyard-test junkyard-bench junkyard-verify check-junkyard-browser
junkyard junkyard-test junkyard-bench junkyard-verify: live-runner
	$(PYTHON) -m tools.junkyard $@
junkyard-verify: circuit-library-tools
test: junkyard-test
check-junkyard-browser: browser junkyard
	node tools/check-realtime.mjs junkyard
check-browser: check-junkyard-browser

.PHONY: seabattle seabattle-test seabattle-bench seabattle-verify check-seabattle-browser
seabattle seabattle-test seabattle-bench seabattle-verify: live-runner
	$(PYTHON) -m tools.seabattle $@
seabattle-verify: circuit-library-tools
test: seabattle-test
check-seabattle-browser: browser seabattle
	node tools/check-realtime.mjs seabattle
check-browser: check-seabattle-browser

.PHONY: chess chess-test chess-bench chess-rate chess-verify chess-runner check-chess-browser
chess-runner: live-runner
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/session.c $(CORE)/functional.c $(CORE)/keyboard.c $(CORE)/screen.c -o build/functional/session
chess: chess-runner
	$(PYTHON) -m tools.chess_games demo
# RATE="strong sf1320 60" or RATE="quick small 30". Stockfish must be installed.
chess-test chess-bench chess-rate chess-verify: chess-runner
	$(PYTHON) -m tools.chess_games $(@:chess-%=%) $(if $(filter chess-rate,$@),$(or $(RATE),strong sf1320 60))
chess-verify: circuit-library-tools
test: chess-test
check-chess-browser: browser chess
	node tools/check-realtime.mjs chess
	node tools/check-realtime.mjs chess4
	node tools/check-realtime.mjs chessrom
check-browser: check-chess-browser

.PHONY: distribution distribution-test
distribution distribution-test: functional workload-catalog circuit-library-tools
	$(PYTHON) -m tools.distribution $(if $(filter distribution-test,$@),--test,$(or $(PROGRAM),cascade))

.PHONY: cascade-geometry cascade-compare cascade-geometry-verify check-cascade-geometry-browser
cascade-geometry cascade-compare cascade-geometry-verify: live-runner
	$(PYTHON) -m tools.cascade_geometry $@
cascade-compare cascade-geometry-verify: circuit-library-tools
check-cascade-geometry-browser: browser cascade-compare
	node tools/check-realtime.mjs geometry
test: cascade-geometry

.PHONY: cascade-optimize cascade-optimize-verify cascade-optimize-1.1
cascade-optimize cascade-optimize-1.1: live-runner circuit-library-tools
	$(PYTHON) -m tools.cascade_optimize $@
cascade-optimize-verify: cascade-optimize
	$(PYTHON) -m tools.cascade_optimize $@
.PHONY: cascade-optimize-test
cascade-optimize-test: live-runner
	$(PYTHON) -m tools.cascade_optimize $@
test: cascade-optimize-test

.PHONY: cascade-regression cascade-differential cascade-mutation cascade-stress cascade-verification cascade-circuit
cascade-regression cascade-differential cascade-mutation cascade-stress cascade-circuit: live-runner
	$(PYTHON) -m tools.cascade_differential $(patsubst cascade-%,%,$@)
cascade-circuit: circuit-library-tools
cascade-verification: cascade-regression cascade-differential cascade-mutation cascade-circuit
test: cascade-regression

# Multimedia packages belong to the optional converter, outside the test venv.
VIDEO_PYTHON ?= $(shell $(PYTHON) -c 'import sys;print(sys._base_executable)')
.PHONY: video-bench video-demo video-convert video-test video-verify video-rom video-tape-bench video-report check-video-browser
video-bench video-demo video-verify: live-runner
	$(PYTHON) -m tools.video $(patsubst video-%,%,$@)
video-verify: circuit-library-tools
video-test: live-runner
	$(PYTHON) -m tools.video test
	$(PYTHON) -m unittest discover -s tests -p test_video.py
video-convert: build/bosgi/reference live-runner assembler circuit-library-tools
	$(VIDEO_PYTHON) -m tools.video_convert $(if $(INPUT),--input "$(INPUT)") $(if $(FPS),--fps "$(FPS)") $(if $(MODE),--mode "$(MODE)") $(VIDEO_ARGS)
video-rom: live-runner assembler circuit-library-tools
	$(PYTHON) -m tools.video rom
video-tape-bench: functional assembler circuit-library-tools
	$(PYTHON) -m tools.video tape
video-report: video-bench video-verify video-rom video-tape-bench
	$(PYTHON) -m tools.video report
check-video-browser: browser video-test
	node tools/check-realtime.mjs video
test-fast: video-test

.PHONY: journey-test journey-demo journey-verify check-journey-browser
journey-test journey-demo journey-verify: live-runner
	$(PYTHON) -m tools.video_journey $(if $(filter journey-demo,$@),--demo) $(if $(filter journey-verify,$@),--verify)
journey-verify: circuit-library-tools
check-journey-browser: browser journey-test
	node tools/check-realtime.mjs journey
test test-fast: journey-test

# The default checks need neither a browser nor multimedia packages.
SCENE ?= eclipse
.PHONY: animation-bench animation-compile animation-demo animation-test animation-verify check-animation-browser
animation-bench: live-runner circuit-library-tools
	$(PYTHON) -m tools.animation_bench
animation-compile animation-demo animation-test animation-verify: live-runner
	$(PYTHON) -m tools.animation_check $(patsubst animation-%,%,$@) "$(SCENE)"
	$(if $(filter animation-compile,$@),$(VIDEO_PYTHON) -m tools.animation_preview "$(SCENE)")
animation-compile: build/bosgi/reference
animation-verify: circuit-library-tools
check-animation-browser: browser animation-test
	node tools/check-realtime.mjs eclipse
test test-fast: animation-test

VIDEO_SOURCES = cosim/native_video.c $(CORE)/functional.c $(CORE)/keyboard.c $(CORE)/screen.c
VIDEO_FLAGS = -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE)
build/native-video/run: $(VIDEO_SOURCES) $(wildcard $(CORE)/*.h)
	mkdir -p $(@D)
	$(native_build) $(CC) $(VIDEO_FLAGS) $(VIDEO_SOURCES)

VIDEO_WASI ?= build/wasi/bin/wasm32-wasip1-clang
build/native-video/player.wasm: $(VIDEO_SOURCES) $(wildcard $(CORE)/*.h)
	mkdir -p $(@D)
	$(VIDEO_WASI) $(VIDEO_FLAGS) -mexec-model=reactor -Wl,--strip-all $(VIDEO_SOURCES) -o $@

.PHONY: video-codec-test video-native-test video-native-demo video-native-bench video-native-verify video-native-tape video-native-report video-native-browser video-native-build video-fidelity
video-codec-test:
	$(PYTHON) -m unittest discover -s tests -p test_video_v2.py
video-native-test: build/native-video/run assembler
	$(PYTHON) -c 'from tools.native_checks import probe; probe(4)'
test-fast test: video-codec-test
test: video-native-test

video-native-demo: build/native-video/run assembler
	$(PYTHON) -c 'from tools.native_video import demo; print(demo())'
video-native-bench video-native-verify video-native-tape: build/native-video/run assembler
	$(PYTHON) -m tools.native_checks $(patsubst video-native-%,%,$@)
video-native-verify video-native-tape: circuit-library-tools
video-native-report: video-native-bench video-native-verify video-native-tape
	$(PYTHON) -c 'import json,pathlib; p=pathlib.Path("build/native-video"); (p/"report.json").write_text(json.dumps({k:json.loads((p/(k+".json")).read_text()) for k in ("bench","verify","tape")},indent=2)+"\n")'
video-native-browser: video-native-demo build/native-video/player.wasm
	node tools/native-browser.mjs
video-fidelity video-native-build: build/native-video/run assembler build/bosgi/reference
	$(VIDEO_PYTHON) -m tools.native_convert --input "$(INPUT)" $(if $(filter video-native-build,$@),--build) $(VIDEO_ARGS)

.PHONY: video-native-export
video-native-export: video-native-browser
	$(PYTHON) -m tools.native_export

.PHONY: video-compression-bench video-dictionary-bench video-orbit video-full-bench video-rom-hybrid video-stream-bench video-sound-probe video-cinema-report video-cinema-export video-cinema-test video-cinema-browser video-cinema-preview
video-cinema-test: build/native-video/run assembler
	$(PYTHON) -m unittest discover -s tests -p test_cinema.py
test: video-cinema-test
build/cinema/orbit.gray: tools/orbit.py
	$(VIDEO_PYTHON) -m tools.cinema_bench source
video-compression-bench video-dictionary-bench video-full-bench: build/cinema/orbit.gray build/native-video/run assembler
	$(VIDEO_PYTHON) -m tools.cinema_bench $(patsubst video-%-bench,%,$@)
video-orbit: video-full-bench
video-rom-hybrid video-stream-bench: build/cinema/orbit.gray
video-rom-hybrid video-stream-bench video-sound-probe: build/native-video/run assembler circuit-library-tools
	$(VIDEO_PYTHON) -m tools.cinema_probes $(if $(filter video-rom-hybrid,$@),hybrid,$(if $(filter video-sound-probe,$@),sound,stream))
video-cinema-preview: video-orbit build/bosgi/reference
	$(VIDEO_PYTHON) -c 'from tools.cinema_bench import preview; preview()'
video-cinema-report: video-compression-bench video-dictionary-bench video-cinema-preview video-rom-hybrid video-stream-bench video-sound-probe
	$(VIDEO_PYTHON) -c 'from tools.cinema_bench import report; report()'
video-cinema-browser: video-orbit build/native-video/player.wasm
	node tools/native-browser.mjs orbit
video-cinema-export: video-cinema-browser
	$(PYTHON) -c 'from tools.native_export import export; export("orbit")'

.PHONY: video-icv4-test video-capacity-bench video-icv4-browser video-bbc-analysis video-silhouette-bench video-prediction-bench video-compression-matrix video-feasibility-report
test: video-icv4-test
video-icv4-test: build/native-video/run assembler
	$(PYTHON) -m unittest discover -s tests -p test_icv4.py
video-capacity-bench: build/cinema/orbit.gray build/native-video/run assembler circuit-library-tools
	$(VIDEO_PYTHON) -m tools.icv4_bench
video-ram9: build/cinema/orbit.gray build/native-video/run assembler
	$(VIDEO_PYTHON) -c 'from tools.icv4_bench import ram9; ram9()'
.PHONY: video-ram9 video-ram9-browser
video-ram9-browser: video-ram9 build/native-video/player.wasm
	node tools/native-browser.mjs ram9
	node tools/native-browser.mjs full9
video-icv4-browser: video-capacity-bench build/native-video/player.wasm
	node tools/native-browser.mjs ram9
	node tools/native-browser.mjs full9
	node tools/native-browser.mjs icv4
	node tools/native-browser.mjs banked
video-bbc-analysis:
	$(VIDEO_PYTHON) -m tools.video_bbc
video-silhouette-bench video-prediction-bench video-compression-matrix: video-bbc-analysis
	$(VIDEO_PYTHON) -m tools.video_feasibility $@
video-feasibility-report: video-bbc-analysis video-capacity-bench video-icv4-test
	$(VIDEO_PYTHON) -m tools.video_feasibility report

.PHONY: video-local
video-local: build/native-video/run assembler build/bosgi/reference
	$(VIDEO_PYTHON) -m tools.native_convert --input "$(INPUT)" --local --fps $(or $(FPS),9)

# The released film. First run video-local with FPS=8 and the source in NOTICE.md.
.PHONY: video-bad-apple-export
video-bad-apple-export: build/native-video/player.wasm
	node tools/native-browser.mjs local
	$(PYTHON) -c 'from tools.native_export import export; export("bad-apple")'

.PHONY: museum-supplement
museum-supplement:
	OMP_THREAD_LIMIT=1 $(PYTHON) -m tools.supplement $(if $(OCR),--ocr) $(if $(TESSDATA),--tessdata "$(TESSDATA)")

.PHONY: fast-tools fast-test fast-bench
fast-tools: assembler build/fast/runner build/fast/changer
build/fast/runner: cosim/fast.c $(CORE)/functional.c $(CORE)/keyboard.c
	mkdir -p $(@D)
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c
build/fast/changer: cosim/changer.c $(CORE)/functional.c $(CORE)/keyboard.c
	mkdir -p $(@D)
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c
test: fast-test interpreter-tools
fast-test: interpreter-tools circuit-library-tools
	$(PYTHON) -m unittest discover -s tests -p 'test_fast*.py'
.PHONY: fast-self fast-self-rtl
fast-self: fast-tools circuit-library-tools
	$(PYTHON) -m tools.fast.selfhost
# The same on the Verilog model, where the compiler takes a quarter of an hour. PART=2/4
# takes the second of four parts, for machines that work side by side.
PART ?= 1/1
fast-self-rtl: fast-tools build/slot/card2/Vcard_live build/slot/card16/Vcard_live
	$(PYTHON) -m tools.fast.selfhost --rtl --part $(PART)
fast-bench: fast-tools functional
	$(PYTHON) -m tools.fast.bench $(CORE)

.PHONY: fast-export
fast-export: fast-tools
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/fast_timing.c -o build/fast/timing
	$(PYTHON) -m tools.fast.export

.PHONY: fast-mandelbrot
fast-mandelbrot: fast-tools functional
	$(PYTHON) -m tools.fast.mandelbrot

.PHONY: adapter-paths
test: adapter-paths
adapter-paths:
	mkdir -p build/fast
	iverilog -g2012 -Wall -s adapter_paths_check -o build/fast/paths.vvp rtl/control.sv rtl/timing.sv rtl/adapter_paths.sv cosim/adapter_paths_check.sv
	vvp build/fast/paths.vvp

.PHONY: adapter-shadow adapter-capture adapter-spice adapter-report
test: adapter-shadow adapter-capture
adapter-shadow: fast-tools circuit-library-tools
	mkdir -p build/adapter
	iverilog -g2012 -s adapter_live -o build/adapter/passive rtl/*.sv cosim/adapter_live.sv
	$(PYTHON) -m tools.adapter_live

adapter-capture:
	mkdir -p build/adapter
	iverilog -g2012 -s adapter_capture_check -o build/adapter/capture rtl/ram.sv rtl/memory.sv rtl/adapter_paths.sv rtl/adapter_capture.sv cosim/adapter_capture_check.sv
	vvp build/adapter/capture > build/adapter/capture.log || { cat build/adapter/capture.log && exit 1; }
	cat build/adapter/capture.log

adapter-spice: board-check
	$(PYTHON) -m tools.adapter_spice

# Standalone X1 adapter. The ordinary suite needs only the four-state test.
SLOT := build/slot
SLOT_RTL := rtl/p7_slot.sv rtl/p7_card.sv
SLOT_CPU := $(wildcard rtl/*.sv) cosim/boot_devices.sv cosim/slot_live.sv
SLOT_FLAGS := --binary --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -DISKRA_PACKED -j 4 --top-module slot_live -Wno-fatal
.PHONY: slot-images slot-check adapter-channel adapter-8k adapter-mandelbrot adapter-return adapter-electrical adapter-synthesis adapter-carrier adapter-report

slot-images: functional fast-tools
	$(PYTHON) -m tools.slot generate

test: slot-check
slot-check: slot-images
	iverilog -g2012 -Wall -s slot_check -o $(SLOT)/check $(SLOT_RTL) cosim/slot_check.sv
	vvp $(SLOT)/check

$(SLOT)/cpu/Vslot_live: $(SLOT_CPU)
	mkdir -p $(SLOT)
	verilator $(SLOT_FLAGS) --Mdir $(SLOT)/cpu $^ >$(SLOT)/cpu-build.log 2>&1 || { tail -40 $(SLOT)/cpu-build.log; exit 1; }

$(SLOT)/board/Vslot_live: $(SLOT_CPU)
	mkdir -p $(SLOT)
	verilator $(SLOT_FLAGS) -GCHECK_CARD=1 --Mdir $(SLOT)/board $^ >$(SLOT)/board-build.log 2>&1 || { tail -40 $(SLOT)/board-build.log; exit 1; }

# The same board with FAST Interactive in place of its copy of П7
$(SLOT)/interactive/Vslot_live: $(SLOT_CPU)
	mkdir -p $(SLOT)
	verilator $(SLOT_FLAGS) -GCHECK_CARD=1 '-GFIRMWARE="interactive"' --Mdir $(SLOT)/interactive $^ >$(SLOT)/interactive-build.log 2>&1 || { tail -40 $(SLOT)/interactive-build.log; exit 1; }

# The whole way of a program through the compiler on the Iskra, with 2 or 16 boards of RAM.
$(SLOT)/card2/Vcard_live $(SLOT)/card16/Vcard_live: $(wildcard rtl/*.sv) cosim/boot_devices.sv cosim/card_live.sv
	mkdir -p $(SLOT)
	verilator $(subst slot_live,card_live,$(SLOT_FLAGS)) -GBOARDS=$(subst $(SLOT)/card,,$(@D)) --Mdir $(@D) $^ >$(@D)-build.log 2>&1 || { tail -40 $(@D)-build.log; exit 1; }

adapter-channel: slot-check build/bosgi/masks.hex $(SLOT)/cpu/Vslot_live
	$(PYTHON) -m tools.slot calls

adapter-8k: slot-check build/bosgi/masks.hex $(SLOT)/board/Vslot_live $(SLOT)/interactive/Vslot_live
	$(PYTHON) -m tools.slot bulk patch self bad empty

adapter-mandelbrot: slot-images build/bosgi/masks.hex $(SLOT)/cpu/Vslot_live
	$(PYTHON) -m tools.slot grid

adapter-return: slot-images build/bosgi/masks.hex $(SLOT)/board/Vslot_live
	$(PYTHON) -m tools.slot return

adapter-electrical:
	$(PYTHON) -m tools.slot_electrical

adapter-synthesis: slot-images
	yosys -ql $(SLOT)/synthesis.log -p 'read_verilog -sv $(SLOT_RTL); synth_ecp5 -top p7_card -json $(SLOT)/card.json; stat'
	tail -12 $(SLOT)/synthesis.log

adapter-carrier: board-check
	/usr/bin/python3 tools/slot_kicad.py

adapter-report: adapter-channel adapter-8k adapter-mandelbrot adapter-return adapter-synthesis adapter-electrical adapter-carrier
	$(PYTHON) -m tools.slot report

# FAST Interactive runs programs from RAM on the stock machine.
.PHONY: interpreter-tools interactive-test interactive-release interactive-p7 interactive-p7-check interactive-features interactive-ports interactive-fractions
build/interactive/observe: cosim/interactive.c cosim/physical.h $(CORE)/functional.c $(CORE)/keyboard.c
	mkdir -p $(@D)
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c
interpreter-tools: fast-tools build/interactive/observe
interactive-test: interpreter-tools circuit-library-tools functional
	$(PYTHON) -m unittest discover -s tests -p 'test_interactive*.py'
interactive-release: interactive-test interactive-p7-check
	$(PYTHON) -m tools.interactive.release
interactive-p7 interactive-p7-check: interpreter-tools functional
	$(PYTHON) -m tools.interactive.corpus --core $(CORE) $(if $(filter interactive-p7-check,$@),--check)
interactive-features: interpreter-tools functional
	$(PYTHON) -m tools.interactive.features
interactive-ports: interpreter-tools functional
	$(PYTHON) -m tools.interactive.ports
interactive-fractions: interpreter-tools functional
	$(PYTHON) -m tools.interactive.fractions
