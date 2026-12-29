# Targets of CLAUDE.md "Commands" (M0 T-010). A target not built yet prints "not built yet (<milestone>)" and
# exits 2, so nothing mistakes a stub for a run. `make help` lists every target.
PY := .venv/bin/python

.PHONY: help paths test test-quick lint check-prereg audit2018 rebuild cells eval-extraction train-reader desk budget \
	agent-dev open-agent-sealed part4-cells open-part4-test site-data live

help:  ## list the targets
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/' | awk -F'\t' '{printf "  %-18s %s\n", $$1, $$2}'

paths:  ## find and verify the raw files; write config/paths.yaml (git-ignored)
	$(PY) scripts/find_paths.py config/paths.example.yaml config/paths.yaml

test:  ## pytest with the gates' Python
	$(PY) -m pytest -q

test-quick:  ## the same without the two tests that take over 30 seconds
	$(PY) -m pytest -q -m "not slow"

lint:  ## ruff (the gate's rules) and the code-audit ratchet, with the gates' Python
	$(PY) -m ruff check src tests scripts --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104
	$(PY) scripts/quality_ratchet.py

check-prereg:  ## bars copied into docs/prereg-*.md must equal config/*.yaml
	$(PY) scripts/check_prereg.py .

audit2018:  ## 2018 data contract on the microdata, counts and aggregates only (skips without the files)
	$(PY) -m pytest -q tests/test_data_contract_2018.py

rebuild:  ## household rebuild, aggregates only (done in P3)
	@echo "done in P3: src/rebuild.py (B-021); outputs and run notes in docs/plans/BUILD-LOG.md (T-P302)"; exit 2

cells:  ## cell index and crops (OCR waits for 10 GB free and takes run/heavy.lock)
	bash scripts/m1_ocr_pages.sh
	$(PY) scripts/m1_boxes.py
	$(PY) scripts/m1_box_test.py
	$(PY) -m src.cells
	$(PY) -m src.crops

eval-extraction:  ## score readers on the M1 sets
	@echo "not built yet (M1); the readers were scored by scripts/m1_score.py, see docs/results-extraction.md"; exit 2

train-reader:  ## the five pre-registered runs, readings and score (night window; refuses until the prereg is pushed)
	bash scripts/m2_train_all.sh

desk:  ## router, explanations, speed-accuracy curve
	@echo "not built yet (M3); the desk was scored by scripts/m3_score.py, see docs/results-desk.md"; exit 2

budget:  ## error budget draws
	@echo "not built yet (M4); the draws were scored by scripts/m4_score.py, see docs/results-error-budget.md"; exit 2

agent-dev:  ## agent dev eval: make agent-dev N=0 (at most 5 iterations, 0 to 4)
	bash scripts/m6_agent.sh dev $(N)

open-agent-sealed:  ## agent sealed half, once
	bash scripts/m6_agent.sh sealed

part4-cells:  ## Part 4 aggregates
	@echo "not built yet (M7); Part 4 itself ran through src/person_years.py and src/part4_*.py (B-028 to B-047)"; exit 2

open-part4-test:  ## the 4 test departments, once
	@echo "refused: the 4 test departments were opened once for Part 4 on 2026-12-14 (docs/results-part4.md section 6)"; exit 2

site-data:  ## site JSON through suppression and schemas
	$(PY) -m src.suppress config/suppression_families.json . reports/suppression_audit.json
	$(PY) -m src.site_export . site/public/data
	$(PY) -m src.site_findings . site/public/data
	$(PY) scripts/check_site_data.py . site/public/data

live:  ## local "Ask the study" against LM Studio, Mac only
	@echo "not built yet (M6)"; exit 2
