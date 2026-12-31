# Once make sources has run, recipes and the tools they start use its Python and Z3.
VENV := $(if $(wildcard .venv/bin/python),$(CURDIR)/.venv/bin)
ifneq ($(VENV),)
export PATH := $(VENV):$(PATH)
endif
PYTHON ?= $(if $(VENV),$(VENV)/python,python3)
PY = .venv/bin/python
SCANS = third_party/schematics
.PHONY: all sources inventory schematic-index rom-analysis viewer test manual cosim
all: boot-progress inventory schematic-index probe keyprobe cosim fetch boot-diff cpu-coverage alu ram datapath memory

sources:
	git submodule update --init --depth 1
	$(MAKE) .venv/ready .venv/tools-ready

.venv/ready: $(SCANS)/serve.py
	$(PYTHON) -c 'import sys; assert sys.version_info >= (3,11), "set PYTHON to Python 3.11+"'
	$(PYTHON) -m venv .venv
	$(PY) -c 'import tomllib,pathlib,subprocess,sys; meta=pathlib.Path("$<").read_text().split("# /// script\n")[1].split("# ///")[0]; subprocess.check_call([sys.executable,"-m","pip","install",*tomllib.loads(meta.replace("# ",""))["dependencies"]])'
	touch $@

# The proofs need this exact solver. The wheel includes its command-line program.
.venv/tools-ready: Makefile .venv/ready
	$(PY) -m pip install z3-solver==4.13.3.0 ruff==0.17.7 chess==2.1.0
	touch $@

viewer: .venv/ready
	$(PY) $(SCANS)/serve.py

inventory schematic-index: .venv/ready
	$(PY) tools/archive.py $@

manual:
	$(PYTHON) tools/archive.py manual

rom-analysis:
	$(PYTHON) tools/rom.py

# Each file with unit tests is a target, such as unit-fast_self. What they need is built first.
UNITS := $(patsubst tests/test_%.py,unit-%,$(wildcard tests/test_*.py))
.PHONY: $(UNITS)
$(UNITS):
	$(PYTHON) -m unittest discover -s tests -p 'test_$(@:unit-%=%).py'

test: keyprobe boot-progress cosim fetch trace-nested boot-diff instruction-map branch-report alu ram datapath memory sweep
	+$(MAKE) $(UNITS)

.PHONY: sweep
sweep: trace-diff
	$(PYTHON) cosim/sweep.py

include mk/native.mk
include mk/machine.mk
include mk/assembly.mk
include mk/formal.mk
include mk/firmware.mk
include mk/export.mk
include mk/reader.mk
include mk/rtl.mk
include mk/media.mk
include mk/isa.mk
include mk/history.mk
include mk/trainer.mk
include mk/checks.mk

cached_native := build/k-trace \
    build/fast/runner \
    build/fast/changer \
    build/interactive/observe \
    build/startup-edges \
    build/bosgi/reference \
    build/asm/assembler \
    build/accuracy/boundary \
    build/accuracy/flags \
    $(UNDOC)/probe \
    $(UNDOC)/deep \
    $(AUDIT)/runner \
    build/cassette/crb \
    build/rattle/native \
    build/functional/dictionary \
    build/functional/firmware-digits \
    build/keyboard-edges \
    $(TRAINER_RTL)/vectors \
    $(RESEARCH)/edges \
    $(P12)/check \
    $(CIRCUIT)/output-search \
    $(PERMUTE)/runner \
    $(TRAINER_ROM)/probe \
    $(TRAINER_FUZZ)/probe \
    $(TRAINER_ROM)/explorer \
    $(TRAINER_ROM)/certificate \
    $(TRAINER_ROM)/media-search \
    $(TRAINER_ROM)/context-check \
    build/native-video/run \
    $(TRAINER_SYMBOLIC)/probe
native_key := $(shell printf '%s\n' "$(CC)" "$(CORE)" "$$(git rev-parse HEAD:third_party/dac-emulation 2>/dev/null)" "$$(git -C $(CORE) rev-parse HEAD 2>/dev/null)" | cksum | cut -d' ' -f1)
native_build = $(PYTHON) tools/native_build.py $@ $(native_key)
-include $(wildcard $(addsuffix .d,$(cached_native)))
.PHONY: missing-native-deps
$(filter-out $(ready_native),$(cached_native)): missing-native-deps
$(cached_native): tools/native_build.py Makefile $(wildcard mk/*.mk)

include mk/book.mk
