# Brief B-012b: one named constant for the "never contacted" sentinel (no behavior change)

## Goal
The dataset marks "never contacted before" as `pdays == 999`. That literal is repeated in 7 files.
Replace it with one constant. **Outputs must not change.** All tests in `spike/tests/` must pass (new:
`spike/tests/test_code_quality_b.py`). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_code_quality_b.py`. Then open each file below **only to edit the listed lines**.

## How to work (important)
- Make **small, targeted edits with the edit tool**. **Never rewrite a whole file.**
- Run commands from the current folder. **Do not `cd`**: the path contains a space.

## Edits
1. `spike/src/profile.py`: add `NEVER_CONTACTED_PDAYS = 999` above `_MONTH_ORDER`; use it in
   `profile_report` (`df["pdays"] == NEVER_CONTACTED_PDAYS`).
2. `spike/src/clean.py`: import it (`from spike.src.profile import NEVER_CONTACTED_PDAYS, add_period,
   load_raw`). Use it in `INTEGER_RANGES["pdays"] = (0, NEVER_CONTACTED_PDAYS)`, in both
   `raw["pdays"] != 999` checks, and in the message `f"pdays != {NEVER_CONTACTED_PDAYS} with previous == 0 ..."`.
3. In each of `spike/src/clustering.py`, `spike/src/persona_types.py`, `spike/src/forest.py`,
   `spike/src/generator/inputs.py` and `spike/src/audit.py`: add
   `from spike.src.profile import NEVER_CONTACTED_PDAYS` with the other imports, and replace
   `["pdays"] == 999` with `["pdays"] == NEVER_CONTACTED_PDAYS`. In `audit.py`, also
   `"value": 999` becomes `"value": NEVER_CONTACTED_PDAYS`.
4. Don't touch `lo_999` / `hi_999` in `generator/effects.py` (those are 99.9% interval names).

## Rules
- Only these edits. Run `.venv/bin/python -m pytest spike/tests -q`, `.venv/bin/ruff check spike` and
  `.venv/bin/python -m mypy spike/src`, and fix until all three pass.
