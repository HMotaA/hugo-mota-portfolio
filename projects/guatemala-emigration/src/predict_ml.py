"""Prediction models (d) boosting and (e) Gaussian process (plan §5 step 5, amendments 2-3)."""

from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.special import logit
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel

from src.predict_base import EARLIER, INPUTS, emp_logit, interval, standardise

DEPTHS = (2, 3)
MAX_TREES = 2000
STEP = 50


def _two_rows(x: np.ndarray, k: np.ndarray, n: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Each municipality as two weighted rows: emigrant households (1) and others (0)."""
    return np.vstack([x, x]), np.r_[np.ones(len(x)), np.zeros(len(x))], np.r_[k, n - k]


def _gbm(depth: int, trees: int) -> GradientBoostingClassifier:
    """Return a classifier with the pre-registered boosting settings."""
    return GradientBoostingClassifier(learning_rate=0.05, max_depth=depth, n_estimators=trees, min_samples_leaf=40,
                                      random_state=0)


def model_d(tr: pd.DataFrame, te: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Predict (d): boosting tuned by inner leave-one-department-out (amendment 3 item 7)."""
    x, xt = tr[INPUTS].to_numpy(), te[INPUTS].to_numpy()
    k, n, dep = tr["y"].to_numpy(), tr["n"].to_numpy(), tr["departamento"].to_numpy()
    counts = np.arange(STEP, MAX_TREES + 1, STEP)
    dev = {d: np.zeros(len(counts)) for d in DEPTHS}
    eta_in = {d: np.zeros((len(counts), len(tr))) for d in DEPTHS}
    for g in sorted(set(dep.tolist())):
        inn, out = dep != g, dep == g
        for d in DEPTHS:
            xs, ys, ws = _two_rows(x[inn], k[inn], n[inn])
            m = _gbm(d, MAX_TREES).fit(xs, ys, sample_weight=ws)
            for j, p in enumerate(m.staged_predict_proba(x[out])):
                if (j + 1) % STEP == 0:
                    i = (j + 1) // STEP - 1
                    q = np.clip(p[:, 1], 1e-12, 1 - 1e-12)
                    dev[d][i] += -2 * float(np.sum(k[out] * np.log(q) + (n[out] - k[out]) * np.log(1 - q)))
                    eta_in[d][i, out] = logit(q)
    best = {}
    for d in DEPTHS:
        i = next((i for i in range(len(counts) - 1) if dev[d][i + 1] >= dev[d][i]), len(counts) - 1)
        best[d] = (i, dev[d][i])
    depth = min(DEPTHS, key=lambda d: (best[d][1], d))
    i = best[depth][0]
    trees = int(counts[i])
    sd = float(np.std(emp_logit(k, n) - eta_in[depth][i], ddof=1))
    xs, ys, ws = _two_rows(x, k, n)
    m = _gbm(depth, trees).fit(xs, ys, sample_weight=ws)
    q = np.clip(m.predict_proba(xt)[:, 1], 1e-12, 1 - 1e-12)
    return interval(logit(q), sd), {"depth": depth, "trees": trees}


def model_e(tr: pd.DataFrame, te: pd.DataFrame, seed: int, linear_earlier: bool) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Predict (e): GP on the empirical logit with known binomial noise; optional linear mean on earlier rate."""
    cols = [c for c in INPUTS if not (linear_earlier and c == EARLIER)]
    xtr, xte = standardise(tr, te, cols)
    k, n = tr["y"].to_numpy(), tr["n"].to_numpy()
    y = emp_logit(k, n)
    alpha = 1 / (k + 0.5) + 1 / (n - k + 0.5)
    base_tr, base_te = np.zeros(len(tr)), np.zeros(len(te))
    if linear_earlier:
        a = sm.add_constant(tr[[EARLIER]].to_numpy(), has_constant="add")
        b = sm.add_constant(te[[EARLIER]].to_numpy(), has_constant="add")
        coef = np.linalg.lstsq(a, y, rcond=None)[0]
        base_tr, base_te = a @ coef, b @ coef
    r = y - base_tr
    kernel = ConstantKernel(1.0) * RBF(np.ones(len(cols)), (0.01, 1000.0)) + WhiteKernel(0.1, (1e-6, 10.0))
    gp = GaussianProcessRegressor(kernel, alpha=alpha / np.var(r), normalize_y=True, n_restarts_optimizer=10,
                                  random_state=seed).fit(xtr, r)
    mean, sd = gp.predict(xte, return_std=True)
    ls = np.atleast_1d(gp.kernel_.k1.k2.length_scale)
    return interval(base_te + mean, sd), {"length_scales": dict(zip(cols, ls.round(6).tolist(), strict=True))}
