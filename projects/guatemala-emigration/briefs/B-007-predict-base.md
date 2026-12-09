# Brief B-007: shared parts and baselines (a), (b) of the prediction comparison (exact-code brief: every modelling choice is a pre-registered decision)

## Goal
Create `src/predict_base.py` exactly as written below. The tests in `tests/test_predict_base.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_predict_base.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/` or any file in `src/`.** `src.themes` already exists: `build_indices(data, config, fit_rows) -> tuple[pd.DataFrame, dict]`.

## Context
Five models predict each development department's 2008–2018 emigration share from 2002 inputs, holding out one department at a time. This file builds each fold's frames (indices fitted on training rows only), scales inputs, turns a logit and SD into a 90% interval, and gives the two baselines.

## File: `src/predict_base.py` (copy exactly)
```python
"""Prediction comparison, shared parts and baselines (a), (b) (plan §5 steps 5-6, prereg amendments 2-3)."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.special import expit, logit

from src.themes import build_indices

SEED = 20261208
Z90 = 1.6448536269514722
EARLIER = "emig_previa_1992_2002_pct"
INPUTS = ["Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
          "Identity__idioma_maya", EARLIER, "dist_capital_km", "dist_frontera_mx_km"]


def emp_logit(k: np.ndarray, n: np.ndarray) -> np.ndarray:
    """Empirical logit log((k + 0.5) / (n - k + 0.5))."""
    return np.log((k + 0.5) / (n - k + 0.5))


def fold_frames(data: pd.DataFrame, geo: pd.DataFrame, config: dict, dept: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Training and held-out frames for one department: indices fitted on training rows, raw inputs, counts."""
    train = data["departamento"] != dept
    idx, _ = build_indices(data, config, train)
    x = idx.merge(geo[["muni_2002", "dist_capital_km", "dist_frontera_mx_km"]], on="muni_2002", how="left",
                  validate="one_to_one")
    x[EARLIER] = data[EARLIER].to_numpy()
    x["departamento"] = data["departamento"].to_numpy()
    x["y"] = data["hogares_emig_2008_2018"].to_numpy()
    x["n"] = data["hogares"].to_numpy()
    cols = ["muni_2002", "departamento", *INPUTS, "y", "n"]
    return x.loc[train.to_numpy(), cols].reset_index(drop=True), x.loc[~train.to_numpy(), cols].reset_index(drop=True)


def standardise(tr: pd.DataFrame, te: pd.DataFrame, cols: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Z-score columns with the training mean and SD (ddof 0)."""
    mu, sd = tr[cols].mean(), tr[cols].std(ddof=0)
    return ((tr[cols] - mu) / sd).to_numpy(), ((te[cols] - mu) / sd).to_numpy()


def interval(eta: np.ndarray, sd: np.ndarray | float) -> pd.DataFrame:
    """Share and 90% interval from a logit mean and SD."""
    return pd.DataFrame({"pred": expit(eta), "lo": expit(eta - Z90 * sd), "hi": expit(eta + Z90 * sd)})


def model_a(tr: pd.DataFrame, te: pd.DataFrame) -> pd.DataFrame:
    """Predict (a): household-weighted training share; interval from the training logit residual SD."""
    p = tr["y"].sum() / tr["n"].sum()
    sd = float(np.std(emp_logit(tr["y"], tr["n"]) - logit(p), ddof=1))
    return interval(np.full(len(te), logit(p)), sd)


def model_b(tr: pd.DataFrame, te: pd.DataFrame) -> pd.DataFrame:
    """Predict (b): binomial GLM on the department's earlier rate; interval from the training residual SD."""
    xtr = sm.add_constant(tr[[EARLIER]].to_numpy(), has_constant="add")
    xte = sm.add_constant(te[[EARLIER]].to_numpy(), has_constant="add")
    fit = sm.GLM(np.column_stack([tr["y"], tr["n"] - tr["y"]]), xtr, family=sm.families.Binomial()).fit()
    sd = float(np.std(emp_logit(tr["y"], tr["n"]) - xtr @ fit.params, ddof=1))
    return interval(xte @ fit.params, sd)
```

## How to work
- Write each file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.
- **Do not run `python -m src.compare` or any `main`**: the full run takes many minutes; the judge runs it.

## Rules
- Only create `src/predict_base.py`. No other file.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_predict_base.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
