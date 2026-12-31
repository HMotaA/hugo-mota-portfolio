"""Average chances over place effects of any shape, by numerical integration, and what a heavy tail adds to a rate.

The effects of a place add up to one number; `Shape` holds its distribution on a fine grid. The average chance at each
linear predictor is then one sum, read off a table for every cell. Needs only numpy and scipy.
"""

import numpy as np
from scipy import signal, stats

Array = np.ndarray
STEP = 0.02
X = np.arange(-3000, 3001) * STEP  # place effects from -60 to 60 on the log-odds scale
ETA = np.arange(-1250, 751) * STEP  # linear predictors from -25 to 15
LEAVE = 1 / (1 + np.exp(-(np.arange(-4250, 3751) * STEP)))  # the chance at every sum of the two
TAILS = (3.0, 4.0, 5.0, 7.0, 10.0, 15.0, 30.0, np.inf)  # RULE.md, heaviest first
WITHIN = 1.92  # log-likelihood units, RULE.md
RARE, JUMP = 0.02, 2.5  # the seventh setting: chance and size of an extreme place


def unit(nu: float) -> tuple[object, float]:
    """Return scipy's t with nu degrees of freedom and the scale that gives it SD 1."""
    return (stats.norm, 1.0) if np.isinf(nu) else (stats.t(nu), float(np.sqrt((nu - 2) / nu)))


def shape(sd: float, nu: float = np.inf) -> Array:
    """Return the chance of each grid step for one effect with this SD: t with nu degrees of freedom, or normal."""
    law, scale = unit(nu)
    edges = np.append(X, X[-1] + STEP) - STEP / 2
    out: Array = np.diff(law.cdf(edges / (sd * scale)))  # type: ignore[attr-defined]
    out[[0, -1]] += (1 - out.sum()) / 2  # what lies beyond the grid
    return out


def together(one: Array, two: Array) -> Array:
    """Return the distribution of the sum of two effects; what passes the grid stays at its ends."""
    full = np.maximum(signal.fftconvolve(one, two), 0)
    half = len(X) // 2
    out = full[half:-half].copy()
    out[0] += full[:half].sum()
    out[-1] += full[-half:].sum()
    return out / out.sum()


def rare(law: Array) -> Array:
    """Return an effect that is raised by JUMP with chance RARE."""
    k = round(JUMP / STEP)
    moved = np.concatenate([np.zeros(k), law[:-k]])
    moved[-1] += law[-k:].sum()
    return (1 - RARE) * law + RARE * moved


def cut(law: Array, c: float) -> tuple[Array, float]:
    """Return the effect kept within -c to c, and the chance of that."""
    inside = np.where(np.abs(X) <= c, law, 0)
    return inside / inside.sum(), float(inside.sum())


def average(law: Array) -> Array:
    """Return the average chance at each linear predictor of ETA over the effect."""
    out: Array = signal.fftconvolve(LEAVE, law[::-1], mode="valid")
    return np.maximum(out, 1e-300)


def look_up(table: Array, eta: Array) -> Array:
    """Read the average chance of any linear predictor, linear on the log scale."""
    return np.exp(np.interp(eta, ETA, np.log(table)))


def learned(effects: Array) -> float:
    """Return the heaviest tail whose log-likelihood is within WITHIN of the best, for effects scaled to SD 1."""
    z = effects / np.sqrt(np.mean(effects**2))
    fits = []
    for nu in TAILS:
        law, scale = unit(nu)
        fits.append(float(np.sum(law.logpdf(z / scale) - np.log(scale))))  # type: ignore[attr-defined]
    return TAILS[int(np.flatnonzero(np.array(fits) >= max(fits) - WITHIN)[0])]


def shortest(gap: Array, held: float = 0.95) -> tuple[float, float]:
    """Return the margins below and above with the least sum that hold every row of `gap` in that share of its columns.

    gap: log truth minus log point, settings x datasets.
    """
    n = gap.shape[1]
    need = int(np.ceil(held * n - 1e-9))
    rows = np.sort(gap, axis=1)
    lows = np.unique(np.minimum(rows[:, : n - need + 1], 0))
    ups = np.zeros(len(lows))
    for r in rows:
        first = np.searchsorted(r, lows)  # the first dataset held on the low side
        last = first + need - 1
        ups = np.maximum(ups, np.where(last < n, r[np.minimum(last, n - 1)], np.inf))
    best = int(np.argmin(ups - lows))
    return float(-lows[best]), float(ups[best])
