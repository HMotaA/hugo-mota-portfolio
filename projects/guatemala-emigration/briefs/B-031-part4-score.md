# Brief B-031: Part 4 scores, calibration and the winner rule (exact-code brief)

## Goal
Create `src/part4_score.py` exactly as written below. The tests in `tests/test_part4_score.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_score.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`.

## Context
Part 4 compares three models on held-out departments. This module computes each model's held-out log loss, Brier
score and calibration, and applies the pre-registered winner rule: a more complex model replaces a simpler one only
if it is clearly and meaningfully better, judged by resampling departments.

## File: `src/part4_score.py` (copy exactly; end the file with a newline)
```python
"""Part 4 scores, calibration and the winner rule (prereg-part4 §3-§4)."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.special import logit

CLIP = 1e-12
N_COMPARE = 2000
ORDER = ["logistica", "boosting", "mlp"]
SLOPE = (0.9, 1.1)
INTERCEPT = 0.1
MARGIN = 0.01


def loss_terms(p: np.ndarray, py: np.ndarray, ev: np.ndarray) -> np.ndarray:
    """Per-cell log-loss numerator -[ev log p + (py - ev) log(1 - p)], with p clipped to [CLIP, 1 - CLIP]."""
    q = np.clip(p, CLIP, 1 - CLIP)
    return -(ev * np.log(q) + (py - ev) * np.log1p(-q))


def scores(p: np.ndarray, py: np.ndarray, ev: np.ndarray) -> dict[str, float]:
    """Log loss and Brier per person-year, calibration slope b and intercept a' (binomial GLMs on cells)."""
    lp = logit(np.clip(p, CLIP, 1 - CLIP))
    endog = np.column_stack([ev, py - ev])
    slope = sm.GLM(endog, sm.add_constant(lp), family=sm.families.Binomial()).fit().params[1]
    inter = sm.GLM(endog, np.ones((len(p), 1)), family=sm.families.Binomial(), offset=lp).fit().params[0]
    return {"log_loss": float(loss_terms(p, py, ev).sum() / py.sum()),
            "brier": float(((ev * (1 - p) ** 2) + (py - ev) * p**2).sum() / py.sum()),
            "pendiente": float(slope), "intercepto": float(inter),
            "calibrado": bool(SLOPE[0] <= slope <= SLOPE[1] and abs(inter) <= INTERCEPT)}


def by_department(p: np.ndarray, py: np.ndarray, ev: np.ndarray, dep: np.ndarray) -> pd.DataFrame:
    """Per department (sorted by code): log-loss numerator and person-years."""
    df = pd.DataFrame({"dep": dep, "num": loss_terms(p, py, ev), "py": py})
    return df.groupby("dep", as_index=False)[["num", "py"]].sum().sort_values("dep", ignore_index=True)


def draws(rng: np.random.Generator, n_dep: int) -> np.ndarray:
    """N_COMPARE resamples of department positions: N_COMPARE successive rng.integers(0, n_dep, n_dep) calls."""
    return np.stack([rng.integers(0, n_dep, n_dep) for _ in range(N_COMPARE)])


def compare(inc: pd.DataFrame, ch: pd.DataFrame, idx: np.ndarray) -> dict[str, float | bool]:
    """D = L(incumbent) - L(challenger): point, 2.5/97.5 bootstrap percentiles, and whether the challenger wins.

    Within a resample, L = sum of num / sum of py over the drawn departments (repeats count again). The challenger
    wins if the lower bound is above 0 and D is at least MARGIN times the incumbent's L.
    """
    l_inc = inc["num"].sum() / inc["py"].sum()
    d = l_inc - ch["num"].sum() / ch["py"].sum()
    a, b, py = inc["num"].to_numpy(), ch["num"].to_numpy(), inc["py"].to_numpy()
    boot = a[idx].sum(axis=1) / py[idx].sum(axis=1) - b[idx].sum(axis=1) / py[idx].sum(axis=1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"d": float(d), "ic_inf": float(lo), "ic_sup": float(hi), "gana": bool(lo > 0 and d >= MARGIN * l_inc)}


def winner(dept: dict[str, pd.DataFrame], qualified: dict[str, bool], idx: np.ndarray) -> tuple[str, list[dict]]:
    """Apply the rule in ORDER among qualified models; return the winner and one row per comparison made."""
    models = [m for m in ORDER if qualified[m]]
    if not models:
        raise ValueError("no qualified model")
    inc, steps = models[0], []
    for ch in models[1:]:
        res = compare(dept[inc], dept[ch], idx)
        steps.append({"titular": inc, "retador": ch, **res})
        if res["gana"]:
            inc = ch
    return inc, steps
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/part4_score.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_score.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
