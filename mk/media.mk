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
