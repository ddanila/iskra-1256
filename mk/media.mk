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
