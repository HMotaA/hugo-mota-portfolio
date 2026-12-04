# Brief B-012a1b: fix two names in `_annotate_unknown`

## Problem
In `spike/src/audit.py`, function `_annotate_unknown`, the loop variable over the row dicts is called
`level`. It is a row, not a category level, so the name misleads. Its `zip(...)` also lacks `strict=True`.

## Fix
- In `_annotate_unknown` only: rename the loop variable `level` to `row` (both loops), and use
  `zip(enough_rows, adj, strict=True)`.
- Leave `level` in `psi` as it is (there it really is a category level).

## How to work
- Small targeted edits with the edit tool; never rewrite the file. Don't `cd`.

## Rules
- Only edit `_annotate_unknown` in `spike/src/audit.py`. Run
  `.venv/bin/python -m pytest spike/tests -q --ignore=spike/tests/test_code_quality_a2.py` and
  `.venv/bin/ruff check spike`; both must pass.
