"""Challenger H: a hierarchical linear model on the empirical logit, by restricted maximum likelihood (RULE.md, test 5).

logit = a + b * earlier + sum(c_j * x_j) + department + municipality + noise of known variance, with the 11 slopes c_j
drawn from one normal distribution. Three SDs: slopes, department, municipality. H0 has no slopes c_j. Two programs
that share no formula: `search` (marginal covariance, Cholesky, Nelder-Mead from five starts) and `check` (Henderson's
mixed-model equations, L-BFGS-B from four other starts). Run from the project root:
  .venv/bin/python docs/checks/finding3/hier.py    (18 folds, 153 pairs, the two new targets; rows for the fit gate)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

from itertools import combinations

sys.path.insert(0, "docs/checks/finding3")
import common as c
import numpy as np
import pandas as pd
from scipy.linalg import cho_solve, cholesky
from scipy.optimize import minimize
from scipy.special import expit

import fits
from src.predict_base import EARLIER, INPUTS

SHARED = [x for x in INPUTS if x != EARLIER]
PARTS = ["slopes", "department", "municipality"]
LOW, HIGH = -7.0, 2.0  # log SD
STEP = 0.2  # the SDs are printed to the nearest 0.2, by the suppression rule (docs/data-card.md)
SAME, SAME_SD = 0.001, 0.003  # the two programs' criteria, and the logs of their SDs, agree within these
AGREE = "SDs to the nearest 0.2; the two programs agree within 0.3%; criterion left out"


def design(tr: pd.DataFrame, te: pd.DataFrame, slopes: bool) -> dict[str, np.ndarray]:
    """Return the outcome, its known variance and the design matrices, inputs in training SDs."""
    mean, sd = tr[INPUTS].mean(), tr[INPUTS].std(ddof=0)
    a, b = (tr[INPUTS] - mean) / sd, (te[INPUTS] - mean) / sd
    k, n = tr["y"].to_numpy(float), tr["n"].to_numpy(float)
    return {
        "y": np.log((k + 0.5) / (n - k + 0.5)),
        "v": 1 / (k + 0.5) + 1 / (n - k + 0.5),
        "f": np.column_stack([np.ones(len(a)), a[EARLIER]]),
        "ft": np.column_stack([np.ones(len(b)), b[EARLIER]]),
        "x": a[SHARED].to_numpy() if slopes else np.zeros((len(a), 0)),
        "xt": b[SHARED].to_numpy() if slopes else np.zeros((len(b), 0)),
        "z": pd.get_dummies(tr["departamento"]).to_numpy(float),
    }


def marginal(log_sd: np.ndarray, d: dict[str, np.ndarray]) -> tuple[float, np.ndarray, np.ndarray]:
    """Return -2 REML log-likelihood, the fixed coefficients and the weighted residual, from the marginal covariance."""
    s2 = np.exp(2 * np.clip(log_sd, LOW, HIGH))
    cov = s2[0] * d["x"] @ d["x"].T + s2[1] * d["z"] @ d["z"].T + np.diag(s2[2] + d["v"])
    low = cholesky(cov, lower=True)
    vf = cho_solve((low, True), d["f"])
    info = d["f"].T @ vf
    beta = np.linalg.solve(info, vf.T @ d["y"])
    r = d["y"] - d["f"] @ beta
    vr = cho_solve((low, True), r)
    return float(2 * np.log(np.diag(low)).sum() + np.linalg.slogdet(info)[1] + r @ vr), beta, vr


def henderson(log_sd: np.ndarray, d: dict[str, np.ndarray]) -> float:
    """Return the same criterion from the mixed-model equations, municipality effects kept as unknowns."""
    m = len(d["y"])
    s = np.exp(np.clip(log_sd, LOW, HIGH))
    w = np.column_stack([d["f"], d["x"] * s[0], d["z"] * s[1], np.eye(m) * s[2]])
    lhs = (w.T / d["v"]) @ w
    lhs[np.arange(2, len(lhs)), np.arange(2, len(lhs))] += 1.0
    rhs = (w.T / d["v"]) @ d["y"]
    return float(
        np.log(d["v"]).sum() + np.linalg.slogdet(lhs)[1] + d["y"] @ (d["y"] / d["v"]) - rhs @ np.linalg.solve(lhs, rhs)
    )


def reml_search(d: dict[str, np.ndarray]) -> tuple[np.ndarray, float]:
    """Return the log SDs at the best restricted likelihood of five Nelder-Mead starts."""
    slopes = d["x"].shape[1] > 0
    starts = [(-1.5, -1, -1), (-3, -0.5, -0.5), (-0.5, -3, -0.5), (-1.5, -0.5, -3), (-5, -5, -0.3)]

    def full(p: np.ndarray) -> np.ndarray:
        return p if slopes else np.r_[LOW, p]

    runs = [
        minimize(
            lambda p: marginal(full(p), d)[0],
            np.array(x if slopes else x[1:], float),
            method="Nelder-Mead",
            options={"xatol": 1e-4, "fatol": 1e-6, "maxiter": 1000},
        )
        for x in starts
    ]
    best = min(runs, key=lambda r: r.fun)
    return np.clip(full(best.x), LOW, HIGH), float(best.fun)


def polish(log_sd: np.ndarray, d: dict[str, np.ndarray]) -> np.ndarray:
    """Return the optimum near a given answer (one L-BFGS-B run on the second program's criterion)."""
    first = (LOW, HIGH) if d["x"].shape[1] else (LOW, LOW)
    bounds = [first, (LOW, HIGH), (LOW, HIGH)]
    return minimize(henderson, log_sd, args=(d,), method="L-BFGS-B", bounds=bounds).x


def check(d: dict[str, np.ndarray]) -> tuple[np.ndarray, float]:
    """Return the same optimum from the second program: Henderson's equations and L-BFGS-B from other starts."""
    slopes = d["x"].shape[1] > 0
    first = (LOW, HIGH) if slopes else (LOW, LOW)
    starts = [(-2, -1.5, -0.8), (-4, -2, -0.2), (-1, -0.2, -2), (-2.5, -6, -1)]
    runs = [
        minimize(
            henderson,
            np.array(x if slopes else (LOW, *x[1:]), float),
            args=(d,),
            method="L-BFGS-B",
            bounds=[first, (LOW, HIGH), (LOW, HIGH)],
        )
        for x in starts
    ]
    best = min(runs, key=lambda r: r.fun)
    return best.x, float(best.fun)


def predict(d: dict[str, np.ndarray], log_sd: np.ndarray) -> np.ndarray:
    """Return the held-out shares from the fixed part and the shrunken slopes; random effects at 0."""
    _, beta, vr = marginal(log_sd, d)
    slopes = np.exp(2 * log_sd[0]) * d["x"].T @ vr if d["x"].shape[1] else np.zeros(0)
    return expit(d["ft"] @ beta + d["xt"] @ slopes)


def one(
    target: str, held: tuple[int, ...], slopes: bool
) -> tuple[pd.DataFrame, dict[str, np.ndarray], np.ndarray, float]:
    """Fit H (or H0) without the departments of `held` and predict them."""
    tr, te = fits.frames(target, held)
    d = design(tr, te, slopes)
    log_sd, crit = reml_search(d)
    return pd.DataFrame({"muni_2002": te["muni_2002"], "pred": predict(d, log_sd)}), d, log_sd, crit


def gate_rows(name: str, dept: int, log_sd: np.ndarray, crit: float, d: dict[str, np.ndarray]) -> list[dict]:
    """Return the rows of docs/checks/fit-audit/fits.csv for one fold, each SD beside the second program's."""
    other, best = check(d)
    used = slice(0 if name == "H" else 1, None)
    same = abs(crit - best) <= SAME and np.abs(other - log_sd)[used].max() <= SAME_SD
    return [
        {
            "fit_id": f"F3-{name}-fold-{dept:02d}",
            "doc": "docs/checks/finding3/README.md",
            "script": "docs/checks/finding3/hier.py",
            "tool": "own REML, marginal covariance, Nelder-Mead",
            "criterion_published": "",
            "criterion_best": "",
            "variances": 3 if name == "H" else 2,
            "component": part,
            "sd_published": round(round(float(np.exp(log_sd[i])) / STEP) * STEP, 1),
            "sd_checked": round(round(float(np.exp(other[i])) / STEP) * STEP, 1),
            "second_method": "Henderson's mixed-model equations, L-BFGS-B from four other starts",
            "verdict": "ok" if same else "wrong",
            "note": AGREE if same else "the two programs differ",
        }
        for i, part in enumerate(PARTS)
        if name == "H" or i > 0
    ]


def main() -> None:
    """Fit H and H0 on the 18 folds, H on the pairs and the new targets; save predictions and the gate's rows."""
    folder = c.WORK / "folds"
    folder.mkdir(parents=True, exist_ok=True)
    depts = sorted(int(x) for x in fits.tables()[0]["departamento"].unique())
    rows, sds = [], []
    for name, slopes in (("H", True), ("H0", False)):
        for g in depts:
            out, d, log_sd, crit = one("main", (g,), slopes)
            out.to_csv(folder / f"main_{name}_{g:02d}.csv", index=False)
            rows += gate_rows(name, g, log_sd, crit, d)
            sds.append({"model": name, "dept": g, **dict(zip(PARTS, log_sd, strict=True))})
    pd.DataFrame(rows).to_csv(c.WORK / "gate_rows.csv", index=False)
    pd.DataFrame(sds).to_csv(c.WORK / "h_sds.csv", index=False)
    r = pd.DataFrame(rows)
    print("fits where the two programs differ:", (r["note"] != AGREE).sum())
    print(r.groupby(["component"])["sd_published"].describe()[["min", "50%", "max"]])
    for target in ("any_date", "people"):
        for g in depts:
            one(target, (g,), True)[0].to_csv(folder / f"{target}_H_{g:02d}.csv", index=False)
    for p in combinations(depts, 2):
        one("main", p, True)[0].to_csv(folder / f"main_H_{p[0]:02d}_{p[1]:02d}.csv", index=False)


if __name__ == "__main__":
    main()
