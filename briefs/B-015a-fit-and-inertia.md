# Brief B-015a: fit penalties and the inertia gate (response.py)

## Goal
Spec amendment v0.6 (approved): fit is lower for customers with a personal loan or under one month of savings, and a
new **inertia** gate follows fit. The parameters are already in `sealed/params.json` (v0.6). Change one file,
`spike/src/generator/response.py`, with **small targeted edits**. Tests: `spike/tests/test_generator_response.py`.
**Do not edit any test.**

## Files to read
- `spike/src/generator/response.py`: only `_sigmoid`, `p_fit` and `p_accept`.
- `spike/tests/test_generator_response.py`. **Do not open any other file.** Don't `cd`.

## Edits
1. In `p_fit`, replace the final `return` with:
```python
    logit = (f["a_fit"]
             - (f["P3_lockin_dealbreaker"] if dealbreaker else 0.0)
             - (f["debt_penalty"] if state["loan"] == "yes" else 0.0)
             - (f["thin_buffer_penalty"] if state["buffer_months"] < f["thin_buffer_months"] else 0.0))
    return _sigmoid(logit)
```
2. New function, right after `p_fit`:
```python
def p_inertia(params: dict) -> float:
    """Return the probability of acting once the offer fits (spec amendment v0.6: the inertia gate)."""
    return _sigmoid(params["inertia"]["a_inertia"])
```
3. In `p_accept`, change the line `pf = p_fit(state, offer, ctx, params)` to
   `pf = p_fit(state, offer, ctx, params) * p_inertia(params)   # fit, then inertia`. Nothing else in `p_accept`.

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_response.py -q` and `.venv/bin/ruff check spike`;
  both must pass. Other test files will fail until the data is regenerated; that's expected, don't touch them.
