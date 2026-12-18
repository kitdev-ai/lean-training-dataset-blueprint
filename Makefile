# Lean training dataset — extraction lane (see AGENTS.md and docs/extraction.md)
#
# The extractor runs via `lean --run` (no custom binary needed):
#   cd <project> && lake env lean --run scripts/extract/extractor/Extract.lean --tactics <file.lean>
#
# Targets:
#   make lists        regenerate the per-project .lean file lists
#   make extract      run extraction for the two small internal projects
#   make extract-physlib   run extraction for Physlib + QuantumInfo (long)
#   make extract-all  extract + normalize + sample
#   make normalize    JSONL with provenance into data/raw/declarations/
#   make sample       200-record committed sample into data/samples/

SHELL := /bin/bash
ELAN_HOME ?= ../maxwell-lean/.elan
export PATH := $(ELAN_HOME)/bin:$(PATH)
export EXTRACTOR := $(CURDIR)/scripts/extract/extractor/Extract.lean
export EXTRACT_TIMEOUT ?= 900

PHYSLIB_DIR   ?= ../physlib
MAXWELL_DIR   ?= ../maxwell-lean
PHYSICSLIB_DIR ?= ../lean-physics-lib

.PHONY: lists extract extract-small extract-physlib extract-all normalize sample finalize qa

lists:
	cd $(MAXWELL_DIR) && { find MaxwellLean -name '*.lean'; find . -maxdepth 1 -name '*.lean'; } | sed 's|^\./||' | sort -u > $(CURDIR)/scripts/extract/lists/maxwell-lean.txt
	cd $(PHYSICSLIB_DIR) && find . -name '*.lean' -not -path './.lake/*' | sed 's|^\./||' | sort > $(CURDIR)/scripts/extract/lists/lean-physics-lib.txt
	cd $(PHYSLIB_DIR) && { find Physlib QuantumInfo -name '*.lean'; find . -maxdepth 1 -name '*.lean' ! -name 'PhyslibAlpha.lean'; } | sed 's|^\./||' | sort -u > $(CURDIR)/scripts/extract/lists/physlib.txt

extract-small: extract

extract:
	bash scripts/extract/run_project.sh maxwell-lean $(MAXWELL_DIR) scripts/extract/lists/maxwell-lean.txt --tactics
	bash scripts/extract/run_project.sh lean-physics-lib $(PHYSICSLIB_DIR) scripts/extract/lists/lean-physics-lib.txt --tactics

extract-physlib:
	bash scripts/extract/run_project.sh physlib $(PHYSLIB_DIR) scripts/extract/lists/physlib.txt --tactics

extract-all: extract extract-physlib normalize sample

normalize:
	python3 scripts/extract/normalize.py

sample:
	python3 scripts/extract/make_sample.py 200

qa:
	python3 scripts/extract/qa.py

# run after an extraction finishes (e.g. a long `extract-physlib` completing
# in the background): normalise, QA, refresh the committed sample
finalize: normalize qa sample