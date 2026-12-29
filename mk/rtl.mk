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
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $(filter %.c,$^)

$(TRAINER_RTL)/console.vvp: cosim/console_check.sv cosim/boot_devices.sv rtl/console.sv rtl/peripherals.sv rtl/bosgi.sv | build/bosgi/masks.hex
	mkdir -p $(TRAINER_RTL)
	iverilog -g2012 -Wall -s console_check -o $@ $(filter %.sv,$^)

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
	iverilog -g2012 -Wall -s media_check -o $@ $(filter %.sv,$^)

.PHONY: printer-rtl cassette-rtl printer-integrated-diff cassette-integrated-diff peripherals-rtl-verify
printer-integrated-diff cassette-integrated-diff peripherals-rtl-verify: $(RTL_TOOLS) $(TRAINER_RTL)/media.vvp
	$(PYTHON) -m tools.peripheral_rtl $(firstword $(subst -, ,$(subst peripherals-rtl-verify,verify,$@))) $(RTL_ARGS)

$(TRAINER_RTL)/peripherals.vvp: cosim/peripheral_check.sv cosim/boot_devices.sv rtl/console.sv rtl/peripherals.sv rtl/bosgi.sv | build/bosgi/masks.hex
	mkdir -p $(TRAINER_RTL)
	iverilog -g2012 -Wall -s peripheral_check -o $@ $(filter %.sv,$^)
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
	verilator --binary --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 -GBOARDS=2 --Mdir $(TRAINER_RTL)/obj8 -Wno-fatal $(filter %.sv,$^)
build/keyboard8.vvp: $(TRAINER_SV) cosim/rtl_coverage.svh | build/bosgi/masks.hex
	iverilog -g2012 -Wall -s startup_integrated -Pstartup_integrated.GUARDED=1 -Pstartup_integrated.BOARDS=2 -o $@ $(filter %.sv,$^)
$(TRAINER_RTL)/obj-timed/Vstartup_integrated: $(TRAINER_SV) cosim/rtl_coverage.svh
	mkdir -p $(TRAINER_RTL)
	verilator --binary --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 -GDECIMAL_TIMING=1 --Mdir $(TRAINER_RTL)/obj-timed -Wno-fatal $(filter %.sv,$^)
build/keyboard64.vvp: $(TRAINER_SV) cosim/rtl_coverage.svh | build/bosgi/masks.hex
	iverilog -g2012 -Wall -s startup_integrated -Pstartup_integrated.GUARDED=1 -Pstartup_integrated.BOARDS=16 -o $@ $(filter %.sv,$^)
build/keyboard-timed.vvp: $(TRAINER_SV) cosim/rtl_coverage.svh | build/bosgi/masks.hex
	iverilog -g2012 -Wall -s startup_integrated -Pstartup_integrated.GUARDED=1 -Pstartup_integrated.DECIMAL_TIMING=1 -o $@ $(filter %.sv,$^)

.PHONY: decimal-timing
decimal-timing:
	mkdir -p $(TRAINER_RTL)
	iverilog -g2012 -Wall -s decimal_timing_check -o $(TRAINER_RTL)/timing.vvp rtl/*.sv cosim/decimal_projection.sv cosim/decimal_timing_check.sv
	vvp $(TRAINER_RTL)/timing.vvp

# 4 KiB memory boards: every size that the address lines 12-15 can divide evenly.
BOARD_COUNTS = 1 2 4 8 16
.PHONY: expansion-boundaries
expansion-boundaries:
	mkdir -p $(TRAINER_RTL)
	set -e; for n in $(BOARD_COUNTS); do \
	  iverilog -g2012 -Wall -s expansion_check -Pexpansion_check.BOARDS=$$n -o $(TRAINER_RTL)/expansion-$$n.vvp rtl/*.sv cosim/expansion_check.sv; \
	  vvp $(TRAINER_RTL)/expansion-$$n.vvp; done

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
expansion-rtl: expansion-boundaries $(EXPANSION_TOOLS) build/keyboard64.vvp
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
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -DISKRA_FORK -I$(CORE) $< $(MACHINE) $(CORE)/screen.c
$(RESEARCH)/fork/Vstartup_integrated $(RESEARCH)/fork8/Vstartup_integrated: $(TRAINER_SV) cosim/rtl_coverage.svh cosim/checkpoint.cpp
	mkdir -p $(RESEARCH)
	verilator --cc --exe --build --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -DISKRA_FORK -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 $(if $(findstring fork8,$@),-GBOARDS=2) --Mdir $(@D) -Wno-fatal $(filter %.sv,$^) $(abspath cosim/checkpoint.cpp)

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
	verilator --binary --timing -DISKRA_RESOLVED -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 $(if $(findstring ref8,$@),-GBOARDS=2) --Mdir $(@D) -Wno-fatal $(filter %.sv,$^)
rtl-performance-verify: $(TRAINER_RTL)/ref/Vstartup_integrated $(RTL_TOOLS) $(TRAINER_RTL)/obj/Vstartup_integrated rtl-checkpoint-verify
	ulimit -c 0; $(PYTHON) -m tools.rtl_performance --quick
rtl-benchmark: $(TRAINER_RTL)/ref/Vstartup_integrated $(TRAINER_RTL)/ref8/Vstartup_integrated $(EXPANSION_TOOLS) $(TRAINER_RTL)/obj/Vstartup_integrated $(TRAINER_RTL)/obj8/Vstartup_integrated functional workload-catalog
	ulimit -c 0; $(PYTHON) -m tools.rtl_performance
rtl-research-verify: rtl-extended-verify rtl-performance-verify decimal-timing-proof decimal-invalid-verify

# Research variants keep the original resolved and four-state builds available.
NEXT_RTL = $(TRAINER_RTL)/packed/Vstartup_integrated $(TRAINER_RTL)/packed8/Vstartup_integrated
$(NEXT_RTL): $(TRAINER_SV) cosim/rtl_coverage.svh
	mkdir -p $(@D)
	verilator --binary --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -DISKRA_PACKED -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 $(if $(findstring 8/,$@),-GBOARDS=2) --Mdir $(@D) -Wno-fatal $(filter %.sv,$^)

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
	verilator --binary --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -DISKRA_PROFILE -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 $(if $(findstring 8/,$@),-GBOARDS=2) --Mdir $(@D) -Wno-fatal $(filter %.sv,$^) $(abspath cosim/profile.cpp)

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
	set -e; for n in $(BOARD_COUNTS); do \
	  iverilog -g2012 -Wall -DISKRA_PACKED -s expansion_check -Pexpansion_check.BOARDS=$$n -o $(TRAINER_RTL)/packed-expansion-$$n.vvp rtl/*.sv cosim/expansion_check.sv; \
	  vvp $(TRAINER_RTL)/packed-expansion-$$n.vvp; done
rtl-profile: rtl-packed-verify
rtl-research-verify: decimal-physical-verify decimal-entier-verify rtl-checkpoint-extended rtl-packed-verify
.PHONY: rtl-fast
rtl-fast: $(NEXT_RTL) rtl-packed-verify build/keyboard-edges build/bosgi/masks.hex trainer functional workload-catalog
	$(PYTHON) -m tools.rtl_windows fast

BATCH_RTL = $(RESEARCH)/batch/Vstartup_integrated $(RESEARCH)/batch8/Vstartup_integrated
$(BATCH_RTL): $(TRAINER_SV) cosim/rtl_coverage.svh cosim/checkpoint.cpp
	mkdir -p $(RESEARCH)
	verilator --cc --exe --build --timing -O3 -MAKEFLAGS OPT_FAST=-O3 -DISKRA_RESOLVED -DISKRA_PACKED -DISKRA_FORK -j $(TRAINER_JOBS) --top-module startup_integrated -GGUARDED=1 $(if $(findstring batch8,$@),-GBOARDS=2) --Mdir $(@D) -Wno-fatal $(filter %.sv,$^) $(abspath cosim/checkpoint.cpp)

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
