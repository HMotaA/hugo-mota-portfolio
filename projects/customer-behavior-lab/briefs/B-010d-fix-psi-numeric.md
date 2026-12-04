# Brief B-010d: `psi` must bin numeric pandas Series

## Problem
In `spike/src/audit.py`, `psi` chooses its method with `isinstance(dev_values, pd.Series)`. Real columns
always arrive as pandas Series, so numeric columns like `age` are treated as categories (one per
value) instead of being binned by quantiles. The new test
`test_psi_numeric_series_is_binned_not_treated_as_categories` fails because of this.

## Fix
Decide by the **data type**, not the container: wrap both inputs in `pd.Series(...)`, then use
`pd.api.types.is_numeric_dtype(dev_values)` to choose quantile bins (numeric) vs. per-level shares (text).
Keep the binning rule exactly as it is now for numeric data. Change nothing else.

## Files to read
- `spike/tests/test_audit_b.py`, and the `psi` function in `spike/src/audit.py`.

## Rules
- Only edit `psi` in `spike/src/audit.py`.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike`; both must pass.
