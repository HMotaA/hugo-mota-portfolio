# Brief B-012a: code-audit fixes in `audit.py` and `forest.py` (no behavior change)

## Goal
Clean up two files to the portfolio code standard. **Outputs must not change.** All tests in
`spike/tests/` must pass (new: `spike/tests/test_code_quality_a.py`). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_code_quality_a.py`, `spike/src/audit.py`, `spike/src/forest.py`.
- **Do not open other files.**

## Changes in `spike/src/audit.py`
1. Add named thresholds next to the other constants:
   `HOLM_ALPHA = 0.05`, `PSI_MAX = 0.1`, `ADVERSARIAL_AUC_MAX = 0.6`, `LOCKED_YEAR = 2010`.
   Use them instead of the literal numbers: the `< 0.05` informative test, the drift `passed` rule
   (`max PSI < PSI_MAX and adversarial AUC < ADVERSARIAL_AUC_MAX`), and `df["year"] == LOCKED_YEAR`.
   Leave the `999` literals for now (a later brief handles them).
2. Add `def _holm(p_values: list[float]) -> list[float]`: Holm **step-down** adjusted p-values, returned
   **in the input order**. Sort indices by p; for rank r (0-based) the value is `min(1, (m - r) * p)`;
   take the running maximum in sorted order; put each value back at its original index. `[] -> []`.
3. Add `def _unknown_row(dev: pd.DataFrame, col: str) -> dict[str, Any]` holding the per-column
   statistics now inside `unknown_tests` (the same keys and values: column, n_unknown,
   yes_rate_unknown, ci_unknown, yes_rate_known, ci_known, enough_positives, p).
4. Rewrite `unknown_tests` to: build rows with `_unknown_row` for columns that contain "unknown";
   set `p_holm` with `_holm` over the rows with enough positives (others NaN); set `informative` with
   `HOLM_ALPHA`. Its comment must say **step-down** (the current comment wrongly says "step-up").
   Annotate `rows: list[dict[str, Any]]`.
5. Rename the one-letter loop variable `l` to `level`.
6. Wrap every line longer than 110 characters (project setting in `pyproject.toml`).

## Changes in `spike/src/forest.py`
1. Add `STABILITY_MAX_DIFF = 0.01` and use it in `seed_stability` instead of `0.01`.
2. In `select`, annotate `result: dict[str, Any] = {}` (fixes the two mypy errors).
3. Wrap every line longer than 110 characters.

## Rules
- Only edit these two files. Behavior and outputs must stay exactly the same.
- Run `.venv/bin/python -m mypy spike/src`, `.venv/bin/python -m pytest spike/tests -q` and
  `.venv/bin/ruff check spike`, and fix until all three pass.
