"""Shared parts of the part3-lean check: jackknife over departments, matching of types, verdicts (RULE.md)."""

from dataclasses import dataclass

import numpy as np
from scipy import stats
from scipy.optimize import linear_sum_assignment

HALF = 0.5  # share of the jackknife variance from which a sentence "leans on one department"


@dataclass(frozen=True)
class Jack:
    """Full estimate, 95% interval with departments as the unit, and the largest department's share of the variance."""

    full: float
    low: float
    high: float
    top_share: float

    def excludes(self, value: float) -> bool:
        """Tell whether the interval leaves the value out."""
        return not self.low <= value <= self.high


def jackknife(full: float, left_out: np.ndarray) -> Jack:
    """Delete-one-department jackknife around the full estimate, Student's t with departments - 1 degrees of freedom."""
    d2 = (np.asarray(left_out, float) - full) ** 2
    n = len(d2)
    half = float(stats.t.ppf(0.975, n - 1) * np.sqrt((n - 1) / n * d2.sum()))
    return Jack(float(full), full - half, full + half, float(d2.max() / d2.sum()) if d2.sum() > 0 else 0.0)


def matched(new: np.ndarray, reference: np.ndarray, weights: np.ndarray, k: int) -> np.ndarray:
    """Renumber the labels of a refit (0..k-1) by the reference labels they share most weight with (Hungarian)."""
    agree = np.zeros((k, k))
    np.add.at(agree, (new, reference), weights)
    rows, cols = linear_sum_assignment(-agree)
    to = np.empty(k, dtype=int)
    to[rows] = cols
    return to[new]


def leans(a: list[bool], top_share: float) -> bool:
    """Tell whether one department carries the sentence: one failed deletion, or half of the variance."""
    return a.count(False) == 1 or top_share >= HALF


def verdict(shown: bool, a: bool | None, b: bool | None, c: bool | None) -> str:
    """Return the word of RULE.md section 3; None is "does not apply"."""
    if not shown or (a is False and b is False):
        return "does not hold"
    return "fragile" if False in (a, b, c) else "holds"
