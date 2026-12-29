"""Build theme shares and PC1 indices from census counts with sign-anchored loadings."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def load_config(path: Path) -> dict[str, Any]:
    """Return the themes mapping from a JSON config file, keeping file order."""
    themes: dict[str, Any] = json.loads(Path(path).read_text(encoding="utf-8"))["themes"]
    return themes


def theme_shares(data: pd.DataFrame, spec: dict[str, Any]) -> pd.DataFrame:
    """Compute each share as the row sum of its numerators over its denominator, in spec order."""
    cols: dict[str, pd.Series] = {}
    for name, s in spec["shares"].items():
        num = data[s["num"]].sum(axis=1, min_count=len(s["num"])).astype("float64")
        cols[name] = num / data[s["den"]].astype("float64")
    out = pd.DataFrame(cols, index=data.index)
    if out.isna().any().any():
        raise ValueError("missing input produced a NaN share")
    return out


def fit_pc1(shares: pd.DataFrame, anchor: str) -> dict[str, Any]:
    """Fit the first principal component on the given rows and orient it so the anchor loads positive."""
    mean = shares.mean()
    sd = shares.std(ddof=0)
    z = (shares - mean) / sd
    _, s, vt = np.linalg.svd(z.to_numpy(), full_matrices=False)
    load = pd.Series(vt[0], index=shares.columns)
    if load[anchor] < 0:
        load = -load
    return {"mean": mean, "sd": sd, "loadings": load,
            "explained": float(s[0] ** 2 / (s ** 2).sum())}


def apply_pc1(shares: pd.DataFrame, fit: dict[str, Any]) -> np.ndarray:
    """Score each row with the stored mean, SD and loadings, never the new rows' own."""
    z = (shares - fit["mean"]) / fit["sd"]
    scores: np.ndarray = z[fit["loadings"].index].to_numpy() @ fit["loadings"].to_numpy()
    return scores


def build_indices(
    data: pd.DataFrame, config: dict[str, Any], fit_rows: pd.Series
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Build the index frame: PC1 themes as one anchored column, shares themes as one column per share."""
    out = pd.DataFrame({"muni_2002": data["muni_2002"].to_numpy()}, index=data.index)
    fits: dict[str, Any] = {}
    for theme, spec in config.items():
        sh = theme_shares(data, spec)
        if spec["method"] == "pc1":
            fit = fit_pc1(sh[fit_rows], spec["anchor"])
            out[theme] = apply_pc1(sh, fit)
            fits[theme] = fit
        else:
            for name in sh.columns:
                out[f"{theme}__{name}"] = sh[name]
    return out.reset_index(drop=True), fits
