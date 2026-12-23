"""Part 4 scores, calibration and the winner rule (prereg-part4 §3-§4)."""

from typing import Any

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
    terms: np.ndarray = -(ev * np.log(q) + (py - ev) * np.log1p(-q))
    return terms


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


def winner(
    dept: dict[str, pd.DataFrame], qualified: dict[str, bool], idx: np.ndarray
) -> tuple[str, list[dict[str, Any]]]:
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
