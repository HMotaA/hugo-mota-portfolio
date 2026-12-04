# Brief B-016b: the answer key learns the financial background (response.py)

## Goal
Spec amendment v0.7: deposit fit falls with recent late payments, and debt consolidation gets its own answer key.
One file, `spike/src/generator/response.py`, targeted edits. Tests: `spike/tests/test_generator_response.py`.
**Do not edit any test.**

## Files to read
- `spike/src/generator/response.py`: only `p_fit` and `p_inertia`.
- `spike/tests/test_generator_response.py`. **Do not open any other file.** Don't `cd`.

## Edits
1. In `p_fit`, the `logit = (...)` sum ends with the `thin_buffer_penalty` line. Add one more line to the sum, so the
   last two lines read:
```python
             - (f["thin_buffer_penalty"] if state["buffer_months"] < f["thin_buffer_months"] else 0.0)
             - f["late_penalty"] * min(state["late_payments_12m"], f["late_cap"]))
```
2. Insert these two functions right before `def p_inertia`:
```python
def p_consolidation_fit(state: dict, params: dict) -> float:
    """Debt consolidation (amendment v0.7): relevant only with two or more debts (housing loan, personal loan,
    revolving card); otherwise a near-certain deal-breaker."""
    c = params["consolidation"]
    if state["n_debts"] < c["min_debts"]:
        return c["not_relevant_fit"]
    return _sigmoid(c["a_fit"])


def p_consolidation_interest(state: dict, params: dict) -> float:
    """Wanting consolidation, once relevant: higher with debt-to-income (the lower payment), a revolving card and any
    late payment (amendment v0.7)."""
    c = params["consolidation"]
    return _sigmoid(c["a_interest"]
                    + c["b_squeeze"] * min(state["debt_to_income"], c["squeeze_cap"])
                    + c["b_revolving"] * (1.0 if state["revolving"] else 0.0)
                    + c["b_late"] * (1.0 if state["late_payments_12m"] > 0 else 0.0))
```

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_response.py -q` and `.venv/bin/ruff check spike`;
  both must pass.
