# Brief B-009d: fix empty deciles in `held_out_quality`

## Problem
`held_out_quality` in `spike/src/forest.py` loops `for d in range(10)`. Calibrated probabilities often
have many identical values, so `pd.qcut(..., duplicates="drop")` makes **fewer than 10** deciles. The
loop then emits empty deciles with `n = 0` and NaN values, and the JSON report becomes invalid. The new
test `test_held_out_quality_with_tied_probabilities` in `spike/tests/test_forest_c.py` fails because of
this.

## Fix
Build the table only from deciles that exist: group the rows by decile (e.g.
`DataFrame.groupby("decile").agg(predicted=("p", "mean"), observed=("y", "mean"), n=("y", "size"))`),
in decile order, with plain `int` / `float` values. Change nothing else.

## Files to read
- `spike/tests/test_forest_c.py`, and the `held_out_quality` function in `spike/src/forest.py`.

## Rules
- Only edit `held_out_quality` in `spike/src/forest.py`.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike`; both must pass.
