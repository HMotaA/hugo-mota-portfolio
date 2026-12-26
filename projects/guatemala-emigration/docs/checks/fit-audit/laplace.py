"""The audit's own mixed-model fitter: Laplace approximate restricted likelihood (REML), maximised over the log SDs.

The criterion of mgcv `gam(..., method = "REML")` up to a constant, written from the likelihood and not from mgcv. The
random effects enter only through the covariance V of the linear predictor, so an SD of exactly 0 is allowed.
Inner step: penalised Newton. Outer step: Nelder-Mead from the published SDs, from spread starts and from a grid.
"""
# ruff: noqa: E402, PLR2004

import itertools
import os

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

from dataclasses import dataclass, field

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize
from scipy.sparse.csgraph import connected_components
from scipy.special import gammaln

LOW, HIGH = -9.0, 3.0  # bounds of the log SDs
GRID = (-6.0, -3.0, -1.5, -0.5, 0.3)
NEWTON = 200


@dataclass
class Model:
    """One model: counts, fixed-effect design (intercept included) and one covariance matrix per variance component."""

    y: np.ndarray
    n: np.ndarray  # trials (binomial) or the base of the rate (Poisson, negative binomial)
    x: np.ndarray
    cov: list[np.ndarray]
    family: str = "binomial"
    eta: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        """Start the linear predictor at the smoothed observed rates."""
        p = self.y.sum() / self.n.sum()
        if self.family == "binomial":
            self.eta = np.log((self.y + 10 * p) / (self.n - self.y + 10 * (1 - p)))
        else:
            self.eta = np.log((self.y + 10 * p) / (self.n + 10))

    def parts(self, eta: np.ndarray, theta: float) -> tuple[np.ndarray, np.ndarray, float]:
        """Return the gradient and the negative second derivative by row, and the log-likelihood."""
        y, n = self.y, self.n
        if self.family == "binomial":
            mu = 1 / (1 + np.exp(-eta))
            return y - n * mu, n * mu * (1 - mu), float(y @ eta - n @ np.logaddexp(0, eta))
        mu = n * np.exp(eta)
        if self.family == "poisson":
            return y - mu, mu, float((y * np.log(mu) - mu).sum())
        ll = gammaln(y + theta) - gammaln(theta) + theta * np.log(theta / (theta + mu)) + y * np.log(mu / (theta + mu))
        return (y - mu) * theta / (theta + mu), mu * theta * (theta + y) / (theta + mu) ** 2, float(ll.sum())

    def at(self, log_sd: np.ndarray) -> dict:
        """Fit the coefficients at fixed log SDs (and log theta, last, for "nb"); return criterion and coefficients."""
        k, x = len(self.cov), self.x
        v = sum((np.exp(2 * s) * c for s, c in zip(log_sd[:k], self.cov, strict=True)), np.zeros((len(x), len(x))))
        theta = float(np.exp(log_sd[k])) if self.family == "nb" else 1.0

        def penalised(eta: np.ndarray, pen: float) -> float:
            return self.parts(eta, theta)[2] - pen / 2

        eta, ok, last = self.eta.copy(), False, -np.inf
        for _ in range(NEWTON):
            g, w, _ = self.parts(eta, theta)
            w = np.maximum(w, 1e-10)
            z = eta + g / w
            c = cho_factor(v + np.diag(1 / w), lower=True, check_finite=False)
            ax = cho_solve(c, x, check_finite=False)
            info = x.T @ ax
            beta = np.linalg.solve(info, ax.T @ z)
            a = cho_solve(c, z - x @ beta, check_finite=False)
            new, pen = x @ beta + v @ a, float(a @ v @ a)
            change = float(np.abs(new - eta).max())
            if change < 1e-9:
                eta, ok = new, True
                break
            value = penalised(new, pen)
            if value < last - 1e-3 and change > 1:  # an overshoot far from the answer: take half the step
                new = (new + eta) / 2
            last, eta = value, new
        if not ok:
            return {"crit": -1e300, "ok": False}
        self.eta = eta
        logdet = 2 * np.log(np.diag(c[0])).sum() + np.log(w).sum() + np.linalg.slogdet(info)[1]
        return {"crit": penalised(eta, pen) - logdet / 2, "ok": True, "beta": beta, "cov": np.linalg.inv(info)}

    def crit(self, log_sd: np.ndarray) -> float:
        """Return the criterion only, with the SDs held inside the bounds."""
        return float(self.at(np.clip(log_sd, LOW, HIGH))["crit"])

    def best(self, published: np.ndarray | None = None, thorough: bool = True) -> dict:
        """Maximise over the log SDs from many starts; return the best fit, its log SDs and each start's criterion."""
        k = len(self.cov) + (self.family == "nb")
        starts = [np.full(k, -0.5), np.array([(-0.2, -1.5, -3.0)[i % 3] for i in range(k)])]
        if published is not None:
            starts.insert(0, np.clip(published, LOW, HIGH))
        if thorough:
            values = GRID if k < 3 else GRID[1:]
            points = [np.array(p) for p in itertools.product(values, repeat=k)]
            starts += sorted(points, key=self.crit, reverse=True)[:2]
        found = []
        for s in starts:
            simplex = np.vstack([s, *(s + 0.4 * np.eye(k)[i] for i in range(k))])
            o = minimize(
                lambda t: -self.crit(t),
                s,
                method="Nelder-Mead",
                options={"xatol": 1e-4, "fatol": 1e-6, "maxiter": 2000, "initial_simplex": simplex},
            )
            found.append((-float(o.fun), np.clip(o.x, LOW, HIGH)))
        top = max(found, key=lambda f: f[0])
        return self.at(top[1]) | {"log_sd": top[1], "starts": [f[0] for f in found]}


def groups(key: np.ndarray, by: np.ndarray | None = None) -> np.ndarray:
    """Return the covariance of one effect per group: 1 inside a group, times the products of `by` for a slope."""
    same = (key[:, None] == key[None, :]).astype(float)
    return same if by is None else same * np.outer(by, by)


def map_term(ids: np.ndarray, a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the generalised inverse of the neighbour graph's Laplacian, and a column per extra connected piece."""
    pos = {m: i for i, m in enumerate(ids)}
    w = np.zeros((len(ids), len(ids)))
    for i, j in zip(a, b, strict=True):
        if i in pos and j in pos:
            w[pos[i], pos[j]] = w[pos[j], pos[i]] = 1
    pieces, label = connected_components(w)
    val, vec = np.linalg.eigh(np.diag(w.sum(axis=1)) - w)
    inv = np.where(np.arange(len(val)) < pieces, 0, 1 / np.maximum(val, 1e-12))
    return (vec * inv) @ vec.T, np.column_stack([label == c for c in range(1, pieces)] or [np.empty((len(ids), 0))])
