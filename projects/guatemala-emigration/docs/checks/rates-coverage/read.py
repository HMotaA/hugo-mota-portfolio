"""Intervals of a rate, what they cover, and by how much they are too narrow. Needs only numpy, pandas and scipy."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import numpy as np
import pandas as pd
from scipy import stats

Array = np.ndarray
STANDS = 93.0  # percent of datasets, RULE.md
PUBLISHED = "refits, percentile (published procedure)"
LOST = "same, department spread lost in every refit"
PLANT = "planted: published procedure, half as wide"
WILSON = "observed rate, binomial error only"


def around(point: Array, error: Array, times: float) -> tuple[Array, Array]:
    """Return the ends of point x exp(-/+ times x error); no interval where the point is 0."""
    with np.errstate(divide="ignore", invalid="ignore"):
        middle = np.where(point > 0, np.log(point), np.nan)
    return np.exp(middle - times * error), np.exp(middle + times * error)


def jackknife(point: Array, without: Array) -> Array:
    """Return the delete-one-department error of a log rate; departments on the last axis."""
    n = without.shape[-1]
    with np.errstate(divide="ignore", invalid="ignore"):
        gap = np.log(without) - np.log(point)[..., None]
    out: Array = np.sqrt((n - 1) / n * (gap**2).sum(axis=-1))
    return np.where(np.isfinite(out), out, np.nan)


def spread(refits: Array) -> Array:
    """Return the SD of the log rate over the refits."""
    out: Array = np.log(refits).std(axis=-1, ddof=1)
    return out


def wilson(events: Array, years: Array) -> tuple[Array, Array]:
    """Return the 95% Wilson interval of an observed rate."""
    z2 = stats.norm.ppf(0.975) ** 2
    p, d = events / years, 1 + z2 / years
    half = np.sqrt(z2 * (p * (1 - p) / years + z2 / (4 * years**2))) / d
    return (p + z2 / (2 * years)) / d - half, (p + z2 / (2 * years)) / d + half


def intervals(got: dict[str, Array], years: Array, n_dep: int, effective: float) -> dict[str, tuple[Array, Array]]:
    """Return the ends of every interval of RULE.md from the saved numbers (datasets x groups)."""
    t, few = stats.t.ppf(0.975, n_dep - 1), stats.t.ppf(0.975, effective - 1)
    lo, hi = got["new_lo"], got["new_hi"]
    middle, half = np.sqrt(lo * hi), np.sqrt(hi / lo)
    return {
        PUBLISHED: (lo, hi),
        LOST: (got["old_lo"], got["old_hi"]),
        "refits' spread, t": around(got["new"], got["new_sd"] * np.sqrt(n_dep / (n_dep - 1)), t),
        "model, departments left out, t": around(got["new"], got["new_jack"], t),
        "model, departments left out, few t": around(got["new"], got["new_jack"], few),
        "observed rate, departments left out, t": around(got["seen"] / years, got["seen_jack"], t),
        "observed rate, departments left out, few t": around(got["seen"] / years, got["seen_jack"], few),
        WILSON: wilson(got["seen"], years),
        PLANT: (middle / np.sqrt(half), middle * np.sqrt(half)),
    }


def covers(ends: tuple[Array, Array], truth: Array) -> Array:
    """Return whether each interval holds the truth; a missing interval does not."""
    return (ends[0] <= truth) & (truth <= ends[1])


def stretch(ends: tuple[Array, Array], truth: Array) -> Array:
    """Return, by group, how many times wider (on the log scale, same middle) the interval must be to hold 95%."""
    lo, hi = np.log(ends[0]), np.log(ends[1])
    need = np.abs(np.log(truth) - (lo + hi) / 2) / ((hi - lo) / 2)
    out: Array = np.quantile(np.where(np.isfinite(need), need, np.inf), 0.95, axis=0, method="higher")
    return out


def share(hit: Array) -> tuple[float, float, float]:
    """Return the mean coverage over groups in percent, with a 95% Monte Carlo interval; a dataset is one draw."""
    by = 100 * hit.mean(axis=1)
    error = stats.norm.ppf(0.975) * by.std(ddof=1) / np.sqrt(len(by))
    return float(by.mean()), float(by.mean() - error), float(by.mean() + error)


def verdict(low: float, high: float, mean: float) -> str:
    """Return the word of RULE.md for a mean coverage and its Monte Carlo interval."""
    if high < STANDS:
        return "too narrow"
    if low < STANDS:
        return "near" if mean >= STANDS else "near, below"
    return "stands"


def table(
    got: dict[str, Array], truths: dict[str, Array], years: Array, group: Array, sizes: tuple[int, float]
) -> pd.DataFrame:
    """Return coverage by interval, truth and block of groups. `group`: the crossing of each group."""
    ends = intervals(got, years, *sizes)
    centre = {PUBLISHED: got["new"], LOST: got["old"], PLANT: got["new"]}
    blocks = {"1 to 7": group != 8} | {str(n): group == n for n in range(1, 9)}  # noqa: PLR2004 - 8 is by department
    rows = []
    for name, (lo, hi) in ends.items():
        point = centre.get(name, got["new"] if name.startswith(("refits", "model")) else got["seen"] / years)
        with np.errstate(divide="ignore"):
            logs = np.where(point > 0, np.log(point), np.nan)
        own = {"centre of its own estimates": np.exp(np.nanmean(logs, axis=0))}
        for what, truth in (truths | own).items():
            true = np.broadcast_to(truth, lo.shape)
            hit, wide = covers((lo, hi), true), stretch((lo, hi), true)
            low_miss, high_miss = true < lo, true > hi
            for block, at in blocks.items():
                if np.isnan(lo[:, at]).all():
                    continue
                mean, low, high = share(hit[:, at])
                rows.append(
                    {
                        "interval": name,
                        "truth": what,
                        "crossing": block,
                        "groups": int(at.sum()),
                        "datasets": len(lo),
                        "coverage": round(mean, 1),
                        "mc_low": round(low, 1),
                        "mc_high": round(high, 1),
                        "lowest_group": round(100 * hit[:, at].mean(axis=0).min(), 1),
                        "highest_group": round(100 * hit[:, at].mean(axis=0).max(), 1),
                        "truth_below": round(100 * low_miss[:, at].mean(), 1),
                        "truth_above": round(100 * high_miss[:, at].mean(), 1),
                        "times_wider_median": round(float(np.median(wide[at])), 2),
                        "times_wider_most": round(float(wide[at].max()), 2),
                        "median_upper_over_lower": round(float(np.nanmedian(hi[:, at] / lo[:, at])), 3),
                        "verdict": verdict(low, high, mean),
                    }
                )
    return pd.DataFrame(rows)
