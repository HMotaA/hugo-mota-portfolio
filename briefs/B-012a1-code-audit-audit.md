# Brief B-012a1: code-audit fixes in `audit.py` (no behavior change)

## Goal
Clean up `spike/src/audit.py` to the portfolio code standard. **Outputs must not change.** All tests in
`spike/tests/` must pass (new: `spike/tests/test_code_quality_a1.py`; `test_code_quality_a2.py` is for a
later brief). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_code_quality_a1.py` and `spike/src/audit.py`. **Do not open other files.**

## How to work (important)
- Make **small, targeted edits with the edit tool**. **Never rewrite the whole file**: a full rewrite
  is too long to finish in time.
- Run commands from the current folder. **Do not `cd`**: the path contains a space.

## Changes in `spike/src/audit.py`
1. Add named thresholds next to the other constants:
   `HOLM_ALPHA = 0.05`, `PSI_MAX = 0.1`, `ADVERSARIAL_AUC_MAX = 0.6`, `LOCKED_YEAR = 2010`.
   Use them instead of the literal numbers: the `< 0.05` informative test, the drift `passed` rule,
   and `df["year"] == LOCKED_YEAR`. Leave the `999` literals for now (a later brief handles them).
2. Add `def _holm(p_values: list[float]) -> list[float]`: Holm **step-down** adjusted p-values, returned
   **in the input order**. Sort indices by p; for rank r (0-based) the value is `min(1, (m - r) * p)`;
   take the running maximum in sorted order; put each back at its original index. `[] -> []`.
3. Add `def _unknown_row(dev: pd.DataFrame, col: str) -> dict[str, Any]`: move the per-column
   statistics out of `unknown_tests` into it (same keys and values: column, n_unknown,
   yes_rate_unknown, ci_unknown, yes_rate_known, ci_known, enough_positives, p).
4. Make `unknown_tests` short: build rows with `_unknown_row` for the columns that contain "unknown";
   set `p_holm` with `_holm` over the rows with enough positives (others NaN); set `informative`
   with `HOLM_ALPHA`. Its comment must say **step-down**: the current comment wrongly says "step-up".
5. Rename the one-letter loop variable `l` to `level`.
6. Wrap every line longer than 110 characters.

## Rules
- Only edit `spike/src/audit.py`. Behavior and outputs must stay exactly the same.
- Run `.venv/bin/python -m pytest spike/tests -q --ignore=spike/tests/test_code_quality_a2.py` and
  `.venv/bin/ruff check spike`, and fix until both pass.
