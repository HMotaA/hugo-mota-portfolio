# Brief B-013b2: cell statistics, part 2 (the three tables)

## Goal
Finish `spike/src/simulator/cells.py`: add four functions that build the decision A tables from
the part 1 helpers. Acceptance tests: `spike/tests/test_simulator_cells.py` (all of it now).
**Do not edit any test.**

## Files to read
- `spike/src/simulator/cells.py` (part 1, already written and tested).
- `spike/tests/test_simulator_cells.py`.
- **Do not open any other file.**

## How to work
- Add the four functions at the end of `cells.py` with the edit tool. **Don't change or rewrite the
  existing code.** Don't `cd`. Don't use the words "generator" or "sealed" in the file.

### 4. `open_cells(history, W)`
`weighted_cells(history, W, OPEN_KEYS, "opened", all rows)`, then `beta_posterior` with
`FLAT_PRIOR`, `FLAT_PRIOR`.

### 5. `callback_cells(history, W)`
`weighted_cells(history, W, CALLBACK_KEYS, "accepted", rows where opened is false)`, then
`beta_posterior` with `FLAT_PRIOR`, `FLAT_PRIOR`.

### 6. `accept_cells(history, W, m: float = SHRINK_M)`
Rows where opened is true:
- `fine = weighted_cells(..., ACCEPT_KEYS, "accepted", opened)`
- `coarse = weighted_cells(..., COARSE_KEYS, "accepted", opened)`;
  `coarse["coarse_rate"] = yes_w / n_w`
- Left-merge `coarse_rate` into `fine` on `["type", *COARSE_KEYS]` (keep fine's row order).
- `beta_posterior(fine, m * coarse_rate, m * (1 − coarse_rate))`.
Columns: `type`, the five keys, `n_w`, `yes_w`, `coarse_rate`, `alpha`, `beta`, `mean`.

### 7. `cell_tables(history, memberships, m: float = SHRINK_M) -> dict[str, pd.DataFrame]`
`W = message_weights(...)`; return `{"open": open_cells, "callback": callback_cells,
"accept": accept_cells(history, W, m)}`.

## Rules
- Type hints and a docstring on every function. Lines ≤ 110 characters.
- Run `.venv/bin/python -m pytest spike/tests/test_simulator_cells.py -q`,
  `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy spike/src`; all must pass.
- Fix a failing test with small targeted edits, never by rewriting the whole file.
