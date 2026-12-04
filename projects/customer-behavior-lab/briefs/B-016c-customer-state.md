# Brief B-016c: the customer state carries the financial background (sampling.py)

## Goal
`make_state` passes four new fields to the answer-key functions (amendment v0.7). One file,
`spike/src/generator/sampling.py`, one targeted edit. Test: `spike/tests/test_generator_sampling.py`.
**Do not edit any test.**

## Files to read
- `spike/src/generator/sampling.py`: only `make_state`.
- `spike/tests/test_generator_sampling.py`. **Do not open any other file.** Don't `cd`.

## Edit
In the dict returned by `make_state`, after the line `"income_eur": float(traits_row["income_eur"]),` add:
```python
        "late_payments_12m": int(traits_row["late_payments_12m"]),
        "revolving": bool(traits_row["revolving"]),
        "debt_to_income": float(traits_row["debt_to_income"]),
        "n_debts": int(traits_row["n_debts"]),
```

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_sampling.py spike/tests/test_generator_response.py -q`
  and `.venv/bin/ruff check spike`; both must pass.
