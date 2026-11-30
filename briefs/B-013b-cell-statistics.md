# Brief B-013b: decision A cell statistics

## Goal
From the synthetic message history, compute per persona type the statistics the simulator's
decision A needs: open rate R, yes-rate when not opened B (call-back), and yes-rate when opened S
(shrunk toward a coarser cell). Every message counts for each type in proportion to the
customer's membership probability. Acceptance tests: `spike/tests/test_simulator_cells.py`.
**Do not edit any test.**

## Files to read
- `spike/tests/test_simulator_cells.py` only. **Do not open `docs/`, `sealed/`,
  `spike/src/generator/` or any other source file.** Everything you need is below.

## How to work
- Create the new file with the write tool. Don't `cd`. Run commands from the current directory.
- Use pandas `groupby` and numpy; no Python loops over messages (500,000 rows). A loop over types
  is fine.

## New file `spike/src/simulator/cells.py`
Module docstring: what R, B and S are; a message counts for a type in proportion to membership, so
a cell's evidence is its membership-weighted count `n_w`. **Don't use the words "generator" or
"sealed" anywhere in this file** (a test scans it). Imports: `numpy as np`, `pandas as pd` only.

Constants:
```python
OPEN_KEYS = ["channel", "timing"]
CALLBACK_KEYS = ["channel"]
ACCEPT_KEYS = ["channel", "timing", "clarity", "lock_in_months", "rate_pct"]
COARSE_KEYS = ["clarity", "lock_in_months", "rate_pct"]
SHRINK_M = 50.0
FLAT_PRIOR = 1.0
```

Inputs: `history` has columns `customer_id`, the five offer columns, `opened`, `accepted` (bool).
`memberships` has `customer_id`, then `type_00`, `type_01`, … (one column per type, in order).

### 1. `message_weights(history, memberships) -> np.ndarray`
Shape (messages × types): row i is the membership row of message i's customer (look it up by
`customer_id`; `memberships` may be in any order). If any message's customer has no membership row,
raise `ValueError`.

### 2. `weighted_cells(history, W, keys: list[str], outcome: str, mask: np.ndarray) -> pd.DataFrame`
Only rows where `mask` is true. For each type t (column t of W) and each combination of `keys`
present in those rows: `n_w` = sum of W[:, t]; `yes_w` = sum of W[:, t] where `outcome` is true.
Columns exactly `["type", *keys, "n_w", "yes_w"]`; `type` is the integer t. Sorted by type, then
keys (ascending); index 0..n−1. A cell whose weights are all 0 still appears (n_w = 0).

### 3. `beta_posterior(cells, prior_a: float | np.ndarray, prior_b: float | np.ndarray) -> pd.DataFrame`
Returns a copy with `alpha = prior_a + yes_w`, `beta = prior_b + (n_w − yes_w)`,
`mean = alpha / (alpha + beta)`. The input is not modified.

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
- Run `.venv/bin/python -m pytest spike/tests -q`, `.venv/bin/ruff check spike` and
  `.venv/bin/python -m mypy spike/src`; all must pass.
