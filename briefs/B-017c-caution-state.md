# Brief B-017c: the customer state carries caution (sampling.py)

## Goal
Spec amendment v0.8: make_state passes the caution score to the answer-key functions.
Apply the change below **exactly**; it is the specification. **Do not edit any test.**

## Files to read
- `spike/src/generator/sampling.py`
- `spike/tests/test_generator_sampling.py`
- **Do not open any other file.** Don't `cd`.

## How to work
Apply each hunk of the diff with a small targeted edit (the edit tool), one at a time. Never rewrite a whole existing file. Lines starting with `-` are removed, `+` added, the rest are context.

## The change
### `spike/src/generator/sampling.py`
```diff
--- a/spike/src/generator/sampling.py
+++ b/spike/src/generator/sampling.py
@@ -52,4 +52,5 @@
         "debt_to_income": float(traits_row["debt_to_income"]),
         "n_debts": int(traits_row["n_debts"]),
+        "caution": float(traits_row["caution"]),
     }
```

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_sampling.py -q`, `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy spike/src`; all must pass. Other test files change in other briefs; ignore them.
