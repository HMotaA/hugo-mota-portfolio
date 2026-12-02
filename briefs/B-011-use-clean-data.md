# Brief B-011: every pipeline uses the cleaned data; the forest reports PR-AUC

## Goal
Four small edits. All tests in `spike/tests/` must pass (new: `spike/tests/test_wiring.py`; updated
expectations in `test_generator_cli.py` and `test_forest_c.py`). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_wiring.py`
- The four places named below. **Do not read other files.** `prepared_data(csv_path)` is in
  `spike/src/clean.py`: it validates the file, rebuilds the year, drops exact duplicates and adds
  `campaign_type`.

## Edits
1. `spike/src/generator/cli.py`, function `development_block`:
   `dev, _ = split_blocks(prepared_data(csv_path), seed=0)`, then return `dev.sort_index()`. Import
   `prepared_data` from `spike.src.clean` at the top. Remove imports that become unused.
2. `spike/src/clustering.py`, function `_main`: replace the `load_raw` + `add_period` lines with
   `report = run_pilot(prepared_data(csv_path))`. **Import `prepared_data` inside `_main`**, with the
   comment `# imported here: clean.py imports this module` (a top-level import would be a cycle).
3. `spike/src/persona_types.py`, function `_main`: `report = build_persona_types(prepared_data(csv_path))`.
   Import `prepared_data` from `spike.src.clean` at the top of the module. Remove unused imports.
4. `spike/src/forest.py`, function `held_out_quality`: add the key
   `"pr_auc": float(average_precision_score(y, probs))` right after `"auc"`. Import
   `average_precision_score` from `sklearn.metrics`.

## Rules
- Change only these four places. No other behavior changes.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike` and fix until both pass.
