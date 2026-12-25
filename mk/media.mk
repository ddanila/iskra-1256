.PHONY: p12-check p12-cosim cassette-physical-test cassette-physical-replay cassette-physical-report
P12 = build/physical
$(P12)/check: cosim/p12_check.c cosim/physical.h $(CORE)/p12.h $(CORE)/drive005.h $(CORE)/cassette.h
	mkdir -p $(@D)
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $<

$(P12)/check.vvp: rtl/p12.sv cosim/p12_check.sv
	mkdir -p $(@D)
	iverilog -g2012 -Wall -s p12_check -o $@ $(filter %.sv,$^)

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

.PHONY: analog-test analog-guest analog-circuit
analog-test:
	mkdir -p build/adoption
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/analog_check.c -o build/adoption/analog
	build/adoption/analog
	iverilog -g2012 -Wall -s analog_check -o build/adoption/analog.vvp rtl/analog.sv cosim/analog_check.sv
	vvp build/adoption/analog.vvp
analog-guest: functional
	$(PYTHON) -c 'from tools.analog_run import guest; guest()'
analog-circuit: functional circuit-library-tools
	$(PYTHON) -m tools.analog_run
test: analog-test

build/adoption/soak: cosim/analog_soak.c cosim/analog_fixture.h $(CORE)/functional.c $(CORE)/functional.h $(CORE)/analog.h $(CORE)/keyboard.c
	mkdir -p $(@D)
	$(CC) -std=c11 -O3 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c -o $@

.PHONY: connector-test
connector-test:
	mkdir -p build/adoption
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/connector005_check.c -o build/adoption/connector
	build/adoption/connector
test: connector-test

SOAK_SECONDS ?= 36000
.PHONY: acceptance-smoke acceptance-full acceptance-soak
acceptance-smoke: functional
	$(PYTHON) -m tools.acceptance smoke
acceptance-full: functional circuit-library-tools analog-test connector-test
	$(PYTHON) -m tools.acceptance full
acceptance-soak: functional build/adoption/soak
	$(PYTHON) -m tools.acceptance soak --seconds $(SOAK_SECONDS) $(if $(filter 1,$(RESUME)),--resume)

build/adoption/lab.wasm: cosim/converter_lab.c cosim/analog_fixture.h $(addprefix $(CORE)/,analog.h connector005.h drive005.h p12.h keyboard.h)
	mkdir -p $(@D)
	$(VIDEO_WASI) -std=c11 -O2 -Wall -Wextra -Werror -mexec-model=reactor -Wl,--strip-all -I$(CORE) $< -o $@

.PHONY: adoption-export
adoption-export: acceptance-full build/adoption/lab.wasm
	node tools/supplement_lab.mjs
	$(PYTHON) -m tools.supplement_export

.PHONY: adoption-report
adoption-report:
	$(PYTHON) -m tools.adoption_report

.PHONY: knml-entry
knml-entry: functional circuit-library-tools
	$(PYTHON) -m tools.knml

.PHONY: analog-loader-probe analog-loader-test analog-loader-bench analog-loader-report
analog-loader-probe analog-loader-test analog-loader-bench analog-loader-report: functional circuit-library-tools
	$(PYTHON) -m tools.analog_loader $(@:analog-loader-%=%)

.PHONY: analog-loader-export
analog-loader-export: analog-loader-report
	$(PYTHON) -m tools.analog_loader export

.PHONY: analog-sar-test
analog-sar-test:
	mkdir -p build/fidelity
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) cosim/analog_sar_check.c -o build/fidelity/sar
	build/fidelity/sar
	iverilog -g2012 -Wall -s analog_sar_check -o build/fidelity/sar.vvp rtl/analog_sar.sv cosim/analog_sar_check.sv
	vvp build/fidelity/sar.vvp
	$(PYTHON) -m tools.sar

.PHONY: cpu-revision-audit cpu-revision-report analog-fidelity-report fidelity-export
cpu-revision-audit: research-proof
	$(PYTHON) -m tools.revision
cpu-revision-report: cpu-revision-audit cpu-flags p6-mux-diff isa-audit-report
	$(PYTHON) -m tools.revision --replay
analog-fidelity-report: analog-sar-test analog-loader-report
	$(PYTHON) -m tools.fidelity
	ISKRA_ANALOG_MODEL=sar $(PYTHON) -m tools.analog_run
	ISKRA_ANALOG_MODEL=sar-tolerance $(PYTHON) -m tools.analog_run
fidelity-export: analog-fidelity-report cpu-revision-report
	$(PYTHON) -m tools.fidelity export
test test-fast: analog-sar-test cpu-revision-audit

.PHONY: p12-fidelity-test bosgi-timing-test scanout-proof
scanout-proof:
	mkdir -p build/scanout
	yosys -ql build/scanout/raster.log -p 'read_verilog -sv -DSCAN_PROOF rtl/scanout.sv formal/rtl/peripheral.sv; prep -top scan_sat -flatten; sat -verify -prove bad 0 -show-inputs'
	yosys -ql build/scanout/tape.log -p 'read_verilog -sv rtl/p12.sv formal/rtl/peripheral.sv; prep -top tape_sat -flatten; sat -verify -set fault 0 -prove bad 0; $(foreach n,1 2 3,sat -falsify -set fault $(n) -prove bad 0 -show-inputs -dump_json build/scanout/fault-$(n).json;)'

p12-fidelity-test: p12-check scanout-proof
	@set -e; for fill in 0 1; do \
	  base=build/scanout/fill-$$fill; rm -f $$base.vec; \
	  ISKRA_P12_VECTORS=$$base.vec $(P12)/check $$fill >$$base.txt; \
	  iverilog -g2012 -Wall -s p12_check -Pp12_check.FILL=$$fill -o $$base.vvp rtl/p12.sv cosim/p12_check.sv; \
	  vvp $$base.vvp +file=$$base.vec; done

build/scanout/beam: cosim/scanout.c $(addprefix $(CORE)/,raster.h screen.c screen.h bosgi.h)
	mkdir -p build/scanout
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/screen.c

bosgi-timing-test: bosgi scanout-proof build/scanout/beam
	build/scanout/beam $(if $(SCAN_FULL),full) > build/scanout/dots.bin
	iverilog -g2012 -Wall -s scan_check -o build/scanout/check.vvp rtl/bosgi.sv rtl/scanout.sv cosim/scanout.sv
	vvp build/scanout/check.vvp $(if $(SCAN_FULL),+full)

test: p12-fidelity-test bosgi-timing-test
.PHONY: p12-fidelity-report bosgi-timing-report peripheral-fidelity-report peripheral-fidelity-export
p12-fidelity-report: p12-fidelity-test cassette-physical-report
	$(CASSETTE_PYTHON) -m tools.scanout tape
bosgi-timing-report: SCAN_FULL=1
bosgi-timing-report: bosgi-timing-test live-runner circuit-library-tools
	$(PYTHON) -m tools.night --verify --scanout
	$(PYTHON) -m tools.scanout display
peripheral-fidelity-report: p12-fidelity-report bosgi-timing-report
peripheral-fidelity-export: peripheral-fidelity-report
	$(PYTHON) -m tools.scanout export

.PHONY: bosgi-photo-check
bosgi-photo-check: bosgi
	OPENBLAS_NUM_THREADS=1 $(CASSETTE_PYTHON) -m tools.bosgi_pitch "$(NZEEMIN)"
	OPENBLAS_NUM_THREADS=1 $(CASSETTE_PYTHON) -m tools.bosgi_pitch "$(FROLOV)"

.PHONY: factory-scan-test
factory-scan-test: functional build/bosgi/reference build/scanout/beam
	$(PYTHON) -m tools.scanout factory
