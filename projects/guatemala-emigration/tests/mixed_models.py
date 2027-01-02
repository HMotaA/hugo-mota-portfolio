"""A second program for the R scripts' mixed models, used by tests/test_r_known_answers.py: dense, slow and plain.

Binomial, Poisson or negative binomial counts with normal random effects, one SD per block of columns. Two criteria:
the Laplace-approximate restricted likelihood (mgcv's gam, REML) and the restricted likelihood of the working linear
model (mgcv's bam, fREML). Nothing here is taken from mgcv's code.
"""

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, gammaln


@dataclass
class Data:
    """Counts y out of n (binomial) or with offset log(n) (the others), fixed columns x and the random blocks."""

    y: np.ndarray
    n: np.ndarray
    x: np.ndarray
    blocks: list[np.ndarray]
    family: str = "binomial"


@dataclass
class Fit:
    """One fit: coefficients (fixed first), their covariance, the SDs, the criterion and what follows from them."""

    beta: np.ndarray
    cov: np.ndarray
    sds: np.ndarray
    score: float
    eta: np.ndarray
    weight: np.ndarray
    edf: np.ndarray
    theta: float = np.nan
    log_sd_se: np.ndarray = field(default_factory=lambda: np.empty(0))


def one_hot(codes: np.ndarray) -> np.ndarray:
    """Return one column per level, in sorted order."""
    return (np.asarray(codes)[:, None] == np.unique(codes)[None, :]).astype(float)


def map_block(towns: list[int], edges: list[tuple[int, int]]) -> np.ndarray:
    """Return the columns of the intrinsic neighbour effect: a root of the graph Laplacian's pseudo-inverse."""
    at = {t: i for i, t in enumerate(towns)}
    w = np.zeros((len(towns), len(towns)))
    for a, b in edges:
        w[at[a], at[b]] = w[at[b], at[a]] = 1.0
    values, vectors = np.linalg.eigh(np.diag(w.sum(1)) - w)
    keep = values > 1e-9
    return vectors[:, keep] / np.sqrt(values[keep])


def _moments(d: Data, eta: np.ndarray, theta: float) -> tuple[float, np.ndarray, np.ndarray]:
    """Return the log-likelihood, its first derivative and minus its second, in the linear predictor."""
    if d.family == "binomial":
        p = expit(eta)
        const = gammaln(d.n + 1) - gammaln(d.y + 1) - gammaln(d.n - d.y + 1)
        return float((const + d.y * eta - d.n * np.logaddexp(0, eta)).sum()), d.y - d.n * p, d.n * p * (1 - p)
    mu = d.n * np.exp(eta)
    if d.family == "poisson":
        return float((d.y * np.log(mu) - mu - gammaln(d.y + 1)).sum()), d.y - mu, mu
    t = theta
    ll = gammaln(d.y + t) - gammaln(t) - gammaln(d.y + 1) + t * np.log(t / (t + mu)) + d.y * np.log(mu / (t + mu))
    return float(ll.sum()), t * (d.y - mu) / (t + mu), t * mu * (t + d.y) / (t + mu) ** 2


def at_sds(
    d: Data, sds: np.ndarray, rule: str = "laplace", theta: float = np.nan, begin: np.ndarray | None = None
) -> Fit:
    """Return the fit with the SDs held: penalised likelihood by Newton steps, then the criterion asked for."""
    c = np.column_stack([d.x, *d.blocks])
    p = d.x.shape[1]
    penalty = np.r_[np.zeros(p), *(np.full(b.shape[1], 1 / s**2) for b, s in zip(d.blocks, sds, strict=True))]
    beta = np.zeros(c.shape[1])
    rate = d.y.sum() / d.n.sum()
    beta[0] = np.log(rate / (1 - rate)) if d.family == "binomial" else np.log(rate)
    if begin is not None:
        beta = begin.copy()

    def value(b: np.ndarray) -> float:
        return _moments(d, c @ b, theta)[0] - 0.5 * float(penalty @ b**2)

    now = value(beta)
    for _ in range(200):
        _, slope, w = _moments(d, c @ beta, theta)
        h = c.T @ (c * w[:, None]) + np.diag(penalty)
        step = np.linalg.solve(h, c.T @ slope - penalty * beta)
        size = 1.0
        while value(beta + size * step) < now - 1e-9 and size > 1e-6:
            size /= 2
        beta = beta + size * step
        now = value(beta)
        if np.abs(size * step).max() < 1e-9:
            break
    eta = c @ beta
    ll, slope, w = _moments(d, eta, theta)
    info = c.T @ (c * w[:, None])
    h = info + np.diag(penalty)
    half = 0.5 * np.linalg.slogdet(h)[1] - 0.5 * np.log(penalty[p:]).sum() - 0.5 * p * np.log(2 * np.pi)
    if rule == "laplace":
        score = -ll + 0.5 * float(penalty @ beta**2) + half
    else:  # the working linear model: response eta + slope / w, weights w, scale 1
        score = 0.5 * float((slope**2 / w).sum()) + 0.5 * float(penalty @ beta**2) + half
    cov = np.linalg.inv(h)
    return Fit(beta, cov, np.asarray(sds), score, eta, w, np.einsum("ij,ji->i", cov, info), theta)


def best(d: Data, start: list[float]) -> Fit:
    """Return the Laplace REML fit: every SD (and the negative binomial's theta) at the criterion's lowest point."""
    k = len(d.blocks)
    last: list[np.ndarray | None] = [None]

    def score(v: np.ndarray) -> float:
        v = np.clip(v, -9, 4)
        f = at_sds(d, np.exp(v[:k]), theta=float(np.exp(v[k])) if len(v) > k else np.nan, begin=last[0])
        last[0] = f.beta
        return f.score

    first = np.log(np.r_[start, [2.0] if d.family == "nb" else []])
    o = minimize(score, first, method="Nelder-Mead", options={"xatol": 1e-5, "fatol": 1e-8, "maxiter": 4000})
    fit = at_sds(d, np.exp(o.x[:k]), theta=float(np.exp(o.x[k])) if len(o.x) > k else np.nan)
    h, step = np.zeros((len(o.x), len(o.x))), 1e-2
    unit = step * np.eye(len(o.x))
    for i in range(len(o.x)):
        for j in range(len(o.x)):
            a, b = unit[i], unit[j]
            h[i, j] = (score(o.x + a + b) - score(o.x + a - b) - score(o.x - a + b) + score(o.x - a - b)) / 4 / step**2
    fit.log_sd_se = np.sqrt(np.diag(np.linalg.pinv(h))[:k])
    return fit


def working(d: Data, start: list[float]) -> Fit:
    """Return bam's fit: the working linear model is made at the current fit, its SDs are found by REML, and so on."""
    c = np.column_stack([d.x, *d.blocks])
    p, sds = d.x.shape[1], np.asarray(start, float)
    fit = at_sds(d, sds, "working")
    for _ in range(100):
        _, slope, w = _moments(d, fit.eta, np.nan)
        z = fit.eta + slope / w
        info, right, total = c.T @ (c * w[:, None]), c.T @ (w * z), float(w @ z**2)

        def score(v: np.ndarray, info: np.ndarray = info, right: np.ndarray = right, total: float = total) -> float:
            s = np.exp(np.clip(v, -9, 4))
            pen = np.r_[np.zeros(p), *(np.full(b.shape[1], 1 / t**2) for b, t in zip(d.blocks, s, strict=True))]
            h = info + np.diag(pen)
            quad = total - float(right @ np.linalg.solve(h, right))
            return 0.5 * (quad + np.linalg.slogdet(h)[1] - np.log(pen[p:]).sum())

        o = minimize(score, np.log(sds), method="Nelder-Mead", options={"xatol": 1e-7, "fatol": 1e-10, "maxiter": 4000})
        new = np.exp(o.x)
        fit = at_sds(d, new, "working", begin=fit.beta)
        if np.abs(np.log(new / sds)).max() < 1e-6:
            break
        sds = new
    return fit
