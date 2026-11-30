# Brief B-013b2: reuse the helpers in `accept_cells`

## Goal
`spike/src/simulator/cells.py` works and all tests pass. Two functions don't follow the design;
fix them with targeted edits. Behaviour must not change: all tests in
`spike/tests/test_simulator_cells.py` must still pass. **Do not edit any test.**

## Files to read
- `spike/src/simulator/cells.py` only. **Do not open any other file.**

## How to work
- Small targeted edits with the edit tool. **Never rewrite the whole file.** Don't `cd`.
- Don't use the words "generator" or "sealed" in the file.

## Edits
1. `accept_cells`: replace its body with exactly these steps (it must reuse the helpers):
```python
opened = history["opened"].to_numpy(dtype=bool)
fine = weighted_cells(history, W, ACCEPT_KEYS, "accepted", opened)
coarse = weighted_cells(history, W, COARSE_KEYS, "accepted", opened)
coarse["coarse_rate"] = coarse["yes_w"] / coarse["n_w"]
fine = fine.merge(coarse[["type", *COARSE_KEYS, "coarse_rate"]], on=["type", *COARSE_KEYS], how="left")
c = fine["coarse_rate"].to_numpy()
return beta_posterior(fine, m * c, m * (1 - c))
```
   Keep its signature and docstring.
2. `beta_posterior`: remove the two `isinstance` blocks; use `prior_a` and `prior_b` directly
   (`out["alpha"] = prior_a + out["yes_w"]`, `out["beta"] = prior_b + (out["n_w"] - out["yes_w"])`).
   Fix the docstring: the priors are a scalar or **one value per row** of `cells`, not per type.

## Rules
- Run `.venv/bin/python -m pytest spike/tests/test_simulator_cells.py -q`, `.venv/bin/ruff check spike`
  and `.venv/bin/python -m mypy spike/src`; all must pass.
