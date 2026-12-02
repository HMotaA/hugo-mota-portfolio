# Brief B-017b: caution in the answer key (response.py)

## Goal
Spec amendment v0.8: caution lowers deposit fit, the decision and consolidation interest.
Apply the change below **exactly**; it is the specification. **Do not edit any test.**

## Files to read
- `spike/src/generator/response.py`
- `spike/tests/test_generator_response.py`
- **Do not open any other file.** Don't `cd`.

## How to work
Apply each hunk of the diff with a small targeted edit (the edit tool), one at a time. Never rewrite a whole existing file. Lines starting with `-` are removed, `+` added, the rest are context.

## The change
### `spike/src/generator/response.py`
```diff
--- a/spike/src/generator/response.py
+++ b/spike/src/generator/response.py
@@ -93,5 +93,6 @@
              - (f["debt_penalty"] if state["loan"] == "yes" else 0.0)
              - (f["thin_buffer_penalty"] if state["buffer_months"] < f["thin_buffer_months"] else 0.0)
-             - f["late_penalty"] * min(state["late_payments_12m"], f["late_cap"]))
+             - f["late_penalty"] * min(state["late_payments_12m"], f["late_cap"])
+             - f["b_caution"] * state["caution"])
     return _sigmoid(logit)
 
@@ -113,5 +114,6 @@
                     + c["b_squeeze"] * min(state["debt_to_income"], c["squeeze_cap"])
                     + c["b_revolving"] * (1.0 if state["revolving"] else 0.0)
-                    + c["b_late"] * (1.0 if state["late_payments_12m"] > 0 else 0.0))
+                    + c["b_late"] * (1.0 if state["late_payments_12m"] > 0 else 0.0)
+                    - c["b_caution"] * state["caution"])
 
 
@@ -128,4 +130,5 @@
              + d["b_rate"] * (offer["rate_pct"] - d["reference_rate_pct"])
              + d["b_trust"] * (state["trust"] - 0.5)
+             - d["b_caution"] * state["caution"]
              + _p1_term(p1_phase(state, ctx, params), params, "decide"))
```

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_response.py -q`, `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy spike/src`; all must pass. Other test files change in other briefs; ignore them.
