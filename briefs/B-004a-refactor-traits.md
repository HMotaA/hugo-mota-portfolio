# Brief B-004a: refactor the trait generator into small helpers (no behavior change)

## Problem
`spike/src/generator/traits.py` works, but `generate_traits` is one 150-line function, which the
B-004 brief ruled out ("small, clearly named helpers"). Also, `customer_rng` in
`spike/src/generator/inputs.py` imports numpy inside the function and silences lint with `# noqa`.

## Change
1. In `inputs.py`: `import numpy as np` at the top of the file; annotate the return type as
   `np.random.Generator`; remove the `# noqa` comment and the inner import.
2. In `traits.py`, split the per-customer work into private helpers, each with type hints and a
   one-line docstring, for example:
   - `_draws(customer_id, seed, t) -> dict` — all random numbers in the **same order as now**
     (the traits stream first, then the calendar stream). The 9 Poisson login draws must stay **last**
     on the traits stream, drawn after `digital` is known, so keep that draw where the login count is
     computed (pass the traits generator along, or return it from `_draws`).
   - `_pay_calendar(job, u_irregular, t) -> str`
   - `_payday(pay_calendar, d_salary, d_transfer, t) -> int | None`
   - `_income(job, z_income, u_student, t) -> float`
   - `_buffer(...)`, `_literacy(...)`, `_liquidity(...)`, `_trust(...)` -> float
   - `_one_customer(row, t, seed, noise_scale) -> dict`
   `generate_traits` then loops over the rows and calls `_one_customer`.
3. **Output must stay exactly identical** to the current version for every customer: same values,
   same column order, same dtypes. The order of random draws must not change.

## Rules
- Only edit `spike/src/generator/inputs.py` and `spike/src/generator/traits.py`. Do not edit tests,
  `sealed/` or anything else. No new public names; keep all existing public names and signatures.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike`; both must pass.
