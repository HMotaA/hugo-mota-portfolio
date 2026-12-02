# Brief B-013b1: cell statistics, part 1 (weights, weighted cells, posterior)

## Goal
From the synthetic message history, compute per persona type the statistics the simulator's
decision A needs: open rate R, yes-rate when not opened B (call-back), and yes-rate when opened S
(shrunk toward a coarser cell). Every message counts for each type in proportion to the
customer's membership probability. Acceptance tests: `spike/tests/test_simulator_cells.py` (part 1 only: the tests selected below; the others are for part 2).
**Do not edit any test.**

## Files to read
- `spike/tests/test_simulator_cells.py` only. **Do not open `docs/`, `sealed/`,
  `spike/src/generator/` or any other source file.** Everything you need is below.

## How to work
- Create the new file with the write tool. Don't `cd`. Run commands from the current directory.
- Use pandas `groupby` and numpy; no Python loops over messages (500,000 rows). A loop over types
  is fine.

## New file `spike/src/simulator/cells.py` (part 1: constants and functions 1–3 only)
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


**How to compute `weighted_cells` (follow these steps; no loop over messages):**
```python
rows = history.loc[mask, keys].reset_index(drop=True)
w = W[mask]
y = history.loc[mask, outcome].to_numpy(dtype=bool)
parts = []
for t in range(W.shape[1]):                                  # loop over types only
    frame = rows.assign(n_w=w[:, t], yes_w=w[:, t] * y)
    g = frame.groupby(keys, sort=True)[["n_w", "yes_w"]].sum().reset_index()
    g.insert(0, "type", t)
    parts.append(g)
return pd.concat(parts, ignore_index=True)
```
**How to compute `message_weights`:** `table = memberships.set_index("customer_id")`; if any
`history["customer_id"]` is not in `table.index`, raise `ValueError`; otherwise return
`table.loc[history["customer_id"]].to_numpy(dtype=float)`.

## Rules
- Type hints and a docstring on every function. Lines ≤ 110 characters.
- Run `.venv/bin/python -m pytest spike/tests/test_simulator_cells.py -q -k "constants or message_weights or weighted_cells or beta_posterior"`,
  `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy spike/src`; all must pass.
- Fix a failing test with small targeted edits, never by rewriting the whole file.
