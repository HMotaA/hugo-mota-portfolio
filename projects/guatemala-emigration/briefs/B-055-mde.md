# Brief B-055: minimum detectable effect of the comparison rule (spec brief, algorithm given in full)

## Goal
Create `src/mde.py` with the constants, the 4 functions and `main` below. The tests in `tests/test_mde.py` must
pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_mde.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`** or any other file in `src/`.
- **Never run `main` or `python -m src.mde`** on real files; the judge runs it.

## Context
The prediction comparison says a model beats baseline (b) when its gain in mean absolute error is at least 0.5
points and the lower bound of a 95% bootstrap interval (2,000 resamples of whole departments) is above 0. This module
estimates, by simulation, the smallest true gain the rule detects with 80% probability.

## What you import (do not open these files)
- `from src.compare import N_BOOT, THRESHOLD` (2000 and 0.5).
- `from src.predict_base import SEED` (20261208).
- Also: `json`, `math`, `sys`, `pathlib.Path`, `numpy as np`, `pandas as pd`.

## Constants (copy exactly)
```python
N_SIM = 1000
POWER = 0.8
STREAM = 7
OTHERS = ["a", "c", "d", "e", "e_lineal"]
```

## Functions (exact signatures and docstrings)

```python
def dept_sums(pred: pd.DataFrame, model: str) -> tuple[np.ndarray, np.ndarray, float]:
    """Sum centred error differences (b minus model, points) by department in sorted order; counts; observed gain."""
```
`pred` has columns `pred, modelo, departamento, muni_2002, y, n` (one row per model and municipality). Algorithm:
```
err = pred.assign(e=(100 * (pred["pred"] - pred["y"] / pred["n"])).abs())
wide = err.pivot_table(index=["departamento", "muni_2002"], columns="modelo", values="e").reset_index()
diff = wide["b"] - wide[model]
gain = float(diff.mean())
g = (diff - gain).groupby(wide["departamento"]).agg(["sum", "count"]).sort_index()
return g["sum"].to_numpy(), g["count"].to_numpy(), gain
```

```python
def thresholds(groups: dict[str, tuple[np.ndarray, np.ndarray]], seed: int, n_sim: int) -> dict[str, np.ndarray]:
    """Return per model the smallest true gain at which the rule fires in each simulated sample, and its estimate."""
```
`groups` maps a model name to `(sums, counts)` from `dept_sums`. Algorithm (the draw order matters: per sample,
first `pick`, then `boot`, and the same draws serve every model):
```
rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(STREAM + 1)[STREAM])
k = number of departments (length of the first model's sums)
out, est = {m: zeros(n_sim)}, {m: zeros(n_sim)} for every model in groups
for s in range(n_sim):
    pick = rng.integers(0, k, k)
    boot = rng.integers(0, k, (N_BOOT, k))
    for m, (sums, counts) in groups.items():
        cs, cn = sums[pick], counts[pick]
        e0 = cs.sum() / cn.sum()
        lo = float(np.quantile(cs[boot].sum(axis=1) / cn[boot].sum(axis=1), 0.025))
        out[m][s] = max(THRESHOLD - e0, -lo)
        est[m][s] = e0
return {m: np.stack([out[m], est[m]]) for m in groups}      # shape (2, n_sim): thresholds, estimates
```

```python
def mde(t: np.ndarray) -> float:
    """Return the smallest gain at which power reaches POWER: the ceil(POWER * n)-th smallest threshold."""
```
`return float(np.sort(t)[math.ceil(POWER * len(t)) - 1])`

```python
def summary(pred: pd.DataFrame, seed: int, n_sim: int) -> dict:
    """Return the MDE, power at the observed gain and the SD of simulated estimates per model, with the settings."""
```
Algorithm (call `dept_sums`, `thresholds` and `mde` by those bare names; the tests replace `thresholds`):
```
parts = {m: dept_sums(pred, m) for m in OTHERS}
res = thresholds({m: p[:2] for m, p in parts.items()}, seed, n_sim)
models = {m: {"ganancia_observada": round(parts[m][2], 6),
              "mde": round(mde(res[m][0]), 6),
              "potencia_en_observada": round(float(np.mean(res[m][0] < parts[m][2])), 6),
              "de_estimacion": round(float(np.std(res[m][1], ddof=1)), 6)} for m in OTHERS}
return {"etiqueta": "computed after", "n_sim": n_sim, "n_boot": N_BOOT, "potencia": POWER, "umbral": THRESHOLD,
        "semilla": f"SeedSequence({seed}) stream {STREAM}", "modelos": models}
```

```python
def main(argv: list[str]) -> int:
    """CLI: predicciones.csv out_json; writes the MDE summary."""
```
`pred_csv, out_json = argv`; `res = summary(pd.read_csv(pred_csv), SEED, N_SIM)` (read `N_SIM` at call time);
write `json.dumps(res, indent=1, sort_keys=True) + "\n"` to `out_json` (UTF-8); print
`json.dumps({m: v["mde"] for m, v in res["modelos"].items()})`; return 0. End the file with
`if __name__ == "__main__": raise SystemExit(main(sys.argv[1:]))`.

## Known pitfalls
- Power uses a strict `<`: a threshold equal to the observed gain does not count.
- `math.ceil(POWER * len(t)) - 1`, not `int(POWER * len(t))`.
- The estimate is pooled (`cs.sum() / cn.sum()`), not a mean of department means.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/mde.py`. No other file. Type hints and a one-line docstring on every function (the docstrings
  above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff check src tests && .venv/bin/python -m pytest -q tests/test_mde.py tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`
