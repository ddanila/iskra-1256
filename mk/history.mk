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
literature-export: publication-check literature-report
	$(PYTHON) -m tools.literature --publish

$(CIRCUIT)/output-search: cosim/output_search.c $(CORE)/functional.c $(CORE)/keyboard.c $(wildcard $(CORE)/*.h)
	mkdir -p $(CIRCUIT)
	$(native_build) $(CC) -std=c11 -O2 -Wall -Wextra -Werror -I$(CORE) $< $(CORE)/functional.c $(CORE)/keyboard.c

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

APPLIED_TESTS := metallurgy-test configurations-test tallinn-test industrial-test wood-test vnimi-test engineering-test international-test
.PHONY: $(APPLIED_TESTS) literature-extra-programs literature-extra-test literature-extra-diff literature-extra-report literature-extra-verify
$(APPLIED_TESTS) literature-extra-programs literature-extra-test literature-extra-diff: functional circuit-library-tools
$(APPLIED_TESTS):
	$(PYTHON) -m tools.applied $(@:-test=)
literature-extra-programs literature-extra-diff:
	$(PYTHON) -m tools.applied all $(if $(filter literature-extra-diff,$@),--circuit)
literature-extra-test: literature-extra-programs
literature-extra-test literature-extra-diff: unit-applied
literature-extra-report: literature-extra-diff
	$(PYTHON) -m tools.applied report
literature-extra-verify:
	$(PYTHON) -m tools.applied archive
test: literature-extra-programs
literature-report: literature-extra-report

.PHONY: international-fetch international-verify
international-fetch international-verify:
	$(PYTHON) -m tools.international $(if $(filter international-fetch,$@),--fetch)
