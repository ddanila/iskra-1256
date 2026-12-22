cpu-accuracy-export: publication-check cpu-accuracy-report browser
	$(PYTHON) -m tools.export_audit accuracy

firmware-export: override RESTORED = 1
firmware-export: publication-check firmware-reader firmware-verify
	node tools/check-audit.mjs
	$(PYTHON) -m tools.export_audit firmware

p7-audit-export: publication-check p7-audit-report browser
	$(PYTHON) -m tools.export_audit p7

.PHONY: firmware-reader reader-test

.PHONY: research-export
research-export: override RESTORED = 1
research-export: publication-check research-status defects-report configuration-report p7-confidence-report browser
	$(PYTHON) -m tools.export_research
	node tools/check-research.mjs

# Separate from the audit module so its ABI and published digest stay fixed.
.PHONY: browser-trace
browser-trace: browser functional trainer
	$(WASI_CC) -std=c11 -O2 -Wall -Wextra -Werror -mexec-model=reactor -Wl,--strip-all -Ibuild/browser -I$(CORE) cosim/browser_trace.c $(CORE)/functional.c $(CORE)/keyboard.c -o build/browser/trace.wasm
	node tools/check-browser-trace.mjs
