.PHONY: isa-check
isa-check: assembler
	$(PYTHON) -m tools.isa_manual

# Supply a prebuilt Lake in PATH or via LAKE. No compiler bootstrap.
LAKE ?= lake
.PHONY: isa-lean isa-proofs isa-diff isa-peers
isa-lean:
	cd isa/lean && $(LAKE) build isa-batch
isa-proofs: isa-lean
	! grep -En '\b(sorry|admit|axiom|native_decide)\b' isa/lean/*.lean isa/lean/Iskra/*.lean
	cd isa/lean && $(LAKE) build Iskra.Proofs
isa-diff: isa-check isa-proofs
	$(PYTHON) -m tools.isa_diff
isa-peers: isa-lean quorum-restore
	$(PYTHON) -m tools.isa_peers

.PHONY: isa isa-web isa-pdf isa-translation
isa: isa-diff isa-translation isa-pdf
isa-web isa-pdf: isa-check
	$(PYTHON) -m tools.isa_publish $(@:isa-%=%)
isa-translation:
	$(PYTHON) -m tools.isa_publish translation

.PHONY: isa-audit isa-audit-control isa-audit-flags isa-audit-decimal isa-audit-report isa-audit-all
isa-audit: isa-check
	$(PYTHON) -m tools.isa_audit check
isa-audit-control isa-audit-decimal isa-audit-flags: isa-audit
	$(PYTHON) -m tools.isa_probes $(@:isa-audit-%=%)
isa-audit-decimal: decimal-gates
isa-audit-flags: flag-timing
isa-audit-report: isa-audit-control isa-audit-decimal isa-audit-flags
	$(PYTHON) -m tools.isa_audit directed
isa-audit-all: isa-audit-report decimal-invalid-exhaustive isa-diff isa-peers quorum-ci
	$(PYTHON) -m tools.isa_probes sweep
	$(PYTHON) -m tools.isa_audit full
