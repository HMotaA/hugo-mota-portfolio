"""Checks on what a fitter hands back: a reported success is not taken as proof of a usable answer."""

from typing import Any

import numpy as np
import statsmodels.api as sm


def binomial_glm(events: np.ndarray, trials: np.ndarray, x: np.ndarray, offset: np.ndarray | None = None) -> np.ndarray:
    """Return the coefficients of a binomial GLM (statsmodels, IRLS); raise if the search did not converge.

    statsmodels only sets a flag when IRLS stops at its iteration limit: it prints no warning.
    """
    fit: Any = sm.GLM(np.column_stack([events, trials - events]), x, family=sm.families.Binomial(), offset=offset).fit()
    if not fit.converged:
        raise RuntimeError("binomial GLM did not converge")
    return finite(fit.params, x.shape[1], "binomial GLM coefficients")


def finite(values: np.ndarray, count: int, what: str) -> np.ndarray:
    """Return values as given; raise if there are not `count` of them or any is missing or infinite."""
    if len(values) != count:
        raise RuntimeError(f"{what}: {len(values)} values for {count} rows")
    bad = int((~np.isfinite(values)).sum())
    if bad:
        raise RuntimeError(f"{what}: {bad} of {values.size} values are missing or infinite")
    return values
