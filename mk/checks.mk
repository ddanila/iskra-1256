.PHONY: doctor evidence-check publication-check test-fast test-incremental
doctor:
	$(PYTHON) -m tools.evidence doctor
evidence-check:
	$(PYTHON) -m tools.evidence check
publication-check:
	$(PYTHON) -m tools.evidence publish

test-incremental: build/k-trace build/startup-edges build/keyboard-edges $(TRAINER_RTL)/vectors
	$(PYTHON) -m tools.check_incremental

test-fast: cosim alu ram asm-test reader-test test-incremental
	$(PYTHON) -m unittest discover -s tests -p test_research_build.py
	$(PYTHON) -m unittest discover -s tests -p test_evidence.py

# Changes to simulator options also invalidate generated models.
build/keyboard.vvp build/keyboard8.vvp build/keyboard-timed.vvp build/startup-integrated.vvp \
build/startup-cases.vvp build/guarded-cases.vvp $(TRAINER_RTL)/console.vvp \
$(TRAINER_RTL)/media.vvp $(TRAINER_RTL)/peripherals.vvp $(P12)/check.vvp \
$(TRAINER_RTL)/obj/Vstartup_integrated $(TRAINER_RTL)/obj8/Vstartup_integrated \
$(TRAINER_RTL)/obj-timed/Vstartup_integrated $(BATCH_RTL) $(PROFILE_RTL) $(NEXT_RTL): mk/rtl.mk mk/reader.mk mk/native.mk mk/media.mk

.PHONY: research-status research-check
research-status research-check:
	$(PYTHON) -m tools.research_status $(if $(filter research-check,$@),--check)
test-fast: research-check
