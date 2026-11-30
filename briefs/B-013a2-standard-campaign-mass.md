# Brief B-013a2: the standard campaign type is "mass"

## Goal
Design amendment S4: the forest is standardized to `campaign_type = "mass"`, not `"targeted"`.
Change one constant. All tests in `spike/tests/` must pass. Do not edit tests.

## Files to read
- Only `spike/src/forest.py`, line `STANDARD_CAMPAIGN = "targeted"`. **Do not open other files.**

## How to work
- One targeted edit with the edit tool. Don't rewrite the file. Don't `cd`.

## Edit
`STANDARD_CAMPAIGN = "targeted"` → `STANDARD_CAMPAIGN = "mass"` in `spike/src/forest.py`. Nothing else.

## Rules
- Run `.venv/bin/python -m pytest spike/tests/test_simulator_export.py -q` and
  `.venv/bin/ruff check spike`; both must pass.
