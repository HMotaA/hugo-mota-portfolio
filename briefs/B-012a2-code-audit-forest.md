# Brief B-012a2: code-audit fixes in `forest.py` (no behavior change)

## Goal
Three small fixes in `spike/src/forest.py`. **Outputs must not change.** All tests in `spike/tests/`
must pass (new: `spike/tests/test_code_quality_a2.py`). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_code_quality_a2.py` and `spike/src/forest.py`. **Do not open other files.**

## How to work (important)
- Make **small, targeted edits with the edit tool**. **Never rewrite the whole file**: a full rewrite
  is too long to finish in time.
- Run commands from the current folder. **Do not `cd`**: the path contains a space.

## Changes in `spike/src/forest.py`
1. Add `STABILITY_MAX_DIFF = 0.01` next to the other constants, and use it in `seed_stability`
   instead of `0.01`.
2. In `select`, annotate the result dict: `result: dict[str, Any] = {}` (fixes the two mypy errors).
3. Wrap every line longer than 110 characters (the `CATEGORICAL` list).

## Rules
- Only edit `spike/src/forest.py`. Behavior and outputs must stay exactly the same.
- Run `.venv/bin/python -m mypy spike/src`, `.venv/bin/python -m pytest spike/tests -q` and
  `.venv/bin/ruff check spike`, and fix until all three pass.
