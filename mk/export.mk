cpu-accuracy-export: cpu-accuracy-report browser
	$(PYTHON) -m tools.export_audit accuracy

firmware-export: override RESTORED = 1
firmware-export: firmware-reader firmware-verify
	node tools/check-audit.mjs
	$(PYTHON) -m tools.export_audit firmware

p7-audit-export: p7-audit-report browser
	$(PYTHON) -m tools.export_audit p7

.PHONY: firmware-reader reader-test

.PHONY: research-export
research-export: override RESTORED = 1
research-export: publication-check research-status defects-report configuration-report p7-confidence-report browser
	$(PYTHON) -m tools.export_research
	node tools/check-research.mjs
