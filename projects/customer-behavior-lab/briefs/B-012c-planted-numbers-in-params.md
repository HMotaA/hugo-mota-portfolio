# Brief B-012c: planted-rule numbers come from `sealed/params.json` (no behavior change)

## Goal
Three numbers of the planted rules are hard-coded in the generator. They now live in
`sealed/params.json` (already added by the judge: `P1_payday_window.days_before_max = 5`,
`P1_payday_window.days_after_max = 3`, `fit.P3_lock_in_months = 12`). Read them from `params`.
**Outputs must not change.** All tests in `spike/tests/` must pass (new:
`spike/tests/test_code_quality_c.py`). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_code_quality_c.py`. Then open each file below **only to edit the listed lines**.
  **Do not read `sealed/`, `docs/` or `config/`.**

## How to work (important)
- Make **small, targeted edits with the edit tool**. **Never rewrite a whole file.**
- Run commands from the current folder. **Do not `cd`**: the path contains a space.

## Edits
1. `spike/src/generator/response.py`, `p1_phase` (where `q = params["P1_payday_window"]`):
   `1 <= ctx["days_to_payday"] <= 5` → `<= q["days_before_max"]`;
   `0 <= ctx["days_since_payday"] <= 3` → `<= q["days_after_max"]`.
2. `spike/src/generator/response.py`, `p_fit` (where `f = params["fit"]`):
   `offer["lock_in_months"] == 12` → `== f["P3_lock_in_months"]`.
3. `spike/src/generator/sampling.py`, `sample_offer`, the `dealbreaker_lockin` reason:
   `offer["lock_in_months"] == 12` → `== params["fit"]["P3_lock_in_months"]`.
4. `spike/src/generator/effects.py`: add two constants above `N_BOOT`:
   `LONG_LOCK_IN_MONTHS = 12  # the catalogue's long lock-in option (config/offers.json)` and
   `FEW_APP_LOGINS_PER_MONTH = 2`. Use them in `_offer_lock12` (`== LONG_LOCK_IN_MONTHS`), in
   `add_flags` (`h["lock_12"] = ... == LONG_LOCK_IN_MONTHS`) and in `add_flags`
   (`h["few_app_logins"] = h["app_logins_month"] < FEW_APP_LOGINS_PER_MONTH`).

## Rules
- Only these edits. Run `.venv/bin/python -m pytest spike/tests -q`, `.venv/bin/ruff check spike` and
  `.venv/bin/python -m mypy spike/src`, and fix until all three pass.
