# Brief B-013c: the decision A scenario engine

## Goal
New file `spike/src/simulator/engine.py`: draw 200 scenarios of every cell, compute acceptance for
all 64 offers, and summarise four decisions per persona type with regret and a label. Acceptance tests:
`spike/tests/test_simulator_engine.py`. **Do not edit any test.**

## Files to read
- `spike/tests/test_simulator_engine.py`.
- `spike/src/simulator/cells.py`: only the constants at the top. **Do not open any other file.**

## How to work
- Create the file with the write tool. If a test fails, fix it with **small targeted edits**, never by
  rewriting the file. Don't `cd`. Don't use the words "generator" or "sealed" in the file.
- Numpy only, no Python loops over scenarios or offers (a loop over types is fine in `regret_summary`).

## The file
Module docstring: the formula `A = R * S + (1 - R) * B`, cells drawn from Beta posteriors once per
scenario, R shared by all content options, logit-scale noise. Imports: `typing.Any`, `numpy as np`,
`pandas as pd`, `from spike.src.simulator.cells import ACCEPT_KEYS, CALLBACK_KEYS, OPEN_KEYS`.

Constants:
```python
N_SCENARIOS = 200
SEED = 20251130
DELTA = 0.01                    # minimum meaningful difference: 1 percentage point
THIN_N = 100                    # a cell with fewer weighted messages is "thin"
THIN_FLOOR_SD = 0.5 / 1.645     # +-0.5 on the logit scale as a 90% range
ROBUST = 0.8
LEANING = 0.5
DECISIONS = ["channel", "timing", "clarity", "lock_in_months"]
```

### 1. `posterior_arrays(tables: dict[str, pd.DataFrame]) -> dict[str, Any]`
```python
levels = {k: sorted(tables["accept"][k].unique().tolist()) for k in ACCEPT_KEYS}
n_types = int(tables["accept"]["type"].max()) + 1
out = {"levels": levels, "n_types": n_types}
for name, table, keys in [("R", tables["open"], OPEN_KEYS), ("B", tables["callback"], CALLBACK_KEYS),
                          ("S", tables["accept"], ACCEPT_KEYS)]:
    shape = (n_types, *[len(levels[k]) for k in keys])
    ordered = table.sort_values(["type", *keys])
    # if len(ordered) != product of shape: raise ValueError
    out[name] = {c: ordered[c].to_numpy(dtype=float).reshape(shape) for c in ["alpha", "beta", "n_w"]}
return out
```

### 2. `draw_cells(cell: dict[str, np.ndarray], rng: np.random.Generator, n: int, sigma_model: float) -> np.ndarray`
In exactly this order (the tests reproduce it):
```python
p = rng.beta(cell["alpha"], cell["beta"], size=(n, *cell["alpha"].shape))
z = rng.standard_normal(size=p.shape)
sd = np.where(cell["n_w"] < THIN_N, max(sigma_model, THIN_FLOOR_SD), sigma_model)
p = np.clip(p, 1e-9, 1 - 1e-9)
return 1 / (1 + np.exp(-(np.log(p / (1 - p)) + sd * z)))
```

### 3. `acceptance(R, S, B) -> np.ndarray`
Shapes: R (n, T, C, Tau), B (n, T, C), S (n, T, C, Tau, K, L, Rt).
`r = R[..., None, None, None]`; `b = B[:, :, :, None, None, None, None]`; return `r * S + (1 - r) * b`.

### 4. `decision_values(A: np.ndarray, decision: str) -> np.ndarray`
`axis = 2 + ACCEPT_KEYS.index(decision)`; take the max over every axis from 2 to `A.ndim - 1` except
`axis`; result shape (n, T, options).

### 5. `regret_summary(values: np.ndarray, delta: float = DELTA) -> list[dict[str, Any]]`
For each type t (`v = values[:, t, :]`, shape scenarios × options):
- `mean = v.mean(axis=0)`; `best = int(np.argmax(mean))`; `top = v.max(axis=1)`;
- `within = (top[:, None] - v) <= delta + 1e-12`; `p_within = float(within[:, best].mean())`;
- append `{"best": best, "mean": mean.tolist(), "expected_regret": float((top - v[:, best]).mean()),
  "p_within": p_within, "label": ..., "equivalent": [...]}` where label is `"Robust"` if
  `p_within >= ROBUST`, `"Leaning"` if `>= LEANING`, else `"Depends on assumptions"`, and
  `equivalent` lists every option `o != best` with `within[:, o].mean() >= ROBUST`.

### 6. `run(tables, n: int = N_SCENARIOS, seed: int = SEED, sigma_model: float = 0.0, delta: float = DELTA) -> dict[str, Any]`
```python
post = posterior_arrays(tables)
rng = np.random.default_rng(seed)
R = draw_cells(post["R"], rng, n, sigma_model)      # order matters: R, then B, then S
B = draw_cells(post["B"], rng, n, sigma_model)
S = draw_cells(post["S"], rng, n, sigma_model)
A = acceptance(R, S, B)
result = {"n_scenarios": n, "seed": seed, "sigma_model": sigma_model, "delta": delta,
          "levels": post["levels"], "decisions": {}}
for d in DECISIONS:
    summaries = regret_summary(decision_values(A, d), delta)
    # add to each summary: "best_option" = levels[d][best], "equivalent_options" = [levels[d][o] for o in equivalent]
    result["decisions"][d] = summaries
return result
```

## Rules
- Type hints and a docstring on every function. Lines ≤ 110 characters.
- Run `.venv/bin/python -m pytest spike/tests/test_simulator_engine.py -q`, `.venv/bin/ruff check spike` and
  `.venv/bin/python -m mypy spike/src`; all must pass.
