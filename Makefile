# BanglaCiv pipeline: raw downloads -> processed tables used by web/
# Usage: make all   (requires conda env `banglaciv`)
PY ?= mamba run -n banglaciv python

SCRIPTS := $(sort $(wildcard pipeline/[0-9][0-9]_*.py))

.PHONY: all test web clean-processed $(SCRIPTS)

all: $(SCRIPTS) web

$(SCRIPTS):
	$(PY) $@

# copy processed data into the static site
web:
	$(PY) pipeline/export_web.py

test:
	mamba run -n banglaciv pytest -q tests

PORT ?= 8000
serve:
	cd web && python3 -m http.server $(PORT)

clean-processed:
	rm -rf data/interim/* data/processed/*
