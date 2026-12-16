# Stubs from M0 (CLAUDE.md "Commands"); each milestone fills its own targets.
PY := /opt/anaconda3/bin/python3

.PHONY: paths test lint

paths:  ## find and verify the raw files; writes config/paths.yaml (git-ignored)
	$(PY) scripts/find_paths.py config/paths.example.yaml config/paths.yaml

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check src tests scripts
