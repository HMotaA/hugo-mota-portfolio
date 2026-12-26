"""Prediction comparison, shared parts and baselines (a), (b) (plan §5 steps 5-6, prereg amendments 2-3)."""

from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.special import expit, logit

from src.fits import binomial_glm
from src.themes import build_indices

SEED = 20261208
Z90 = 1.6448536269514722
EARLIER = "emig_previa_1992_2002_pct"
INPUTS = ["Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
          "Identity__idioma_maya", EARLIER, "dist_capital_km", "dist_frontera_mx_km"]


def emp_logit(k: np.ndarray, n: np.ndarray) -> np.ndarray:
    """Empirical logit log((k + 0.5) / (n - k + 0.5))."""
    logits: np.ndarray = np.log((k + 0.5) / (n - k + 0.5))
    return logits


def complete(frame: pd.DataFrame) -> None:
    """Raise if a model frame has a missing or infinite value: R drops such rows from a fit without a word."""
    bad = [c for c in frame.columns if not np.isfinite(frame[c].to_numpy(float)).all()]
    if bad:
        raise ValueError(f"missing or infinite values in the model frame: {', '.join(bad)}")


def fold_frames(
    data: pd.DataFrame, geo: pd.DataFrame, config: dict[str, Any], dept: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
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
    complete(x[cols])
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
    params = binomial_glm(tr["y"].to_numpy(), tr["n"].to_numpy(), xtr)
    sd = float(np.std(emp_logit(tr["y"], tr["n"]) - xtr @ params, ddof=1))
    return interval(xte @ params, sd)
