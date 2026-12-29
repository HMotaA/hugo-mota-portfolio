"""The study's multilevel models, fitted by Laplace REML with every random term as a covariance over municipalities.

Model: y ~ Binomial(n, p), logit p = X b + f, f ~ N(0, K), K = sum of SD_k^2 C_k. The C_k: same department, one per
municipality, a department's own slope, and the neighbour-smoothed term of mgcv's `bs = "mrf"` (pseudo-inverse of the
graph Laplacian). At fixed SDs the mode comes from damped Newton steps (penalised iteratively reweighted least
squares); the log SDs maximise the Laplace approximation of the restricted likelihood (L-BFGS-B, then Newton steps).
The criterion is that of mgcv `gam(method = "REML")`, and the covariance of b is mgcv's Vp. `run.py check`
compares both.
"""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize

LOW, HIGH = -7.0, 2.5  # bounds of the log SDs


@dataclass
class Fit:
    """Coefficients, their standard errors, the SD of each random term, the criterion and the fitted log-odds."""

    b: np.ndarray
    se: np.ndarray
    sd: np.ndarray
    crit: float
    eta: np.ndarray
    ok: bool


def same(groups: np.ndarray) -> np.ndarray:
    """Return the covariance of one effect per group."""
    return (groups[:, None] == groups[None, :]).astype(float)


def neighbour(adjacency: np.ndarray) -> np.ndarray:
    """Return the covariance of the neighbour-smoothed term; the graph must be in one piece."""
    lap = np.diag(adjacency.sum(axis=1)) - adjacency
    val, vec = np.linalg.eigh(lap)
    if val[1] < 1e-8:
        raise ValueError("the graph is not in one piece")
    return (vec[:, 1:] / val[1:]) @ vec[:, 1:].T


def height(y: np.ndarray, n: np.ndarray, eta: np.ndarray, a: np.ndarray, f: np.ndarray) -> float:
    """Return the penalised log-likelihood; f = K a, so f' K^-1 f = a' f."""
    return float(np.sum(y * eta - n * np.logaddexp(0, eta)) - a @ f / 2)


def mode(x: np.ndarray, y: np.ndarray, n: np.ndarray, k: np.ndarray, eta: np.ndarray) -> tuple:
    """Return the criterion, b, its covariance, eta and whether the iteration settled, at a fixed covariance k.

    Newton steps on a concave function, halved until the penalised log-likelihood does not fall, so they cannot diverge.
    """
    old: tuple | None = None
    for _ in range(100):
        mu = 1 / (1 + np.exp(-eta))
        w = np.maximum(n * mu * (1 - mu), 1e-10)
        work = eta + (y - n * mu) / w
        chol = cho_factor(k + np.diag(1 / w), lower=True, check_finite=False)
        vx = cho_solve(chol, x, check_finite=False)
        xvx = x.T @ vx
        b = np.linalg.solve(xvx, vx.T @ work)
        a = cho_solve(chol, work - x @ b, check_finite=False)
        f = k @ a
        new = x @ b + f
        change = float(np.max(np.abs(new - eta)))
        if change < 1e-8:
            logdet = 2 * np.sum(np.log(np.diag(chol[0]))) + np.sum(np.log(w))
            crit = height(y, n, new, a, f) - logdet / 2 - np.linalg.slogdet(xvx)[1] / 2
            return float(crit), b, np.linalg.inv(xvx), new, True
        if old is not None:
            top = height(y, n, eta, old[0], old[1])
            for _ in range(40):
                if height(y, n, new, a, f) >= top - 1e-7:
                    break
                a, f, new = (a + old[0]) / 2, (f + old[1]) / 2, (new + eta) / 2
        old, eta = (a, f), new
    return -1e300, b, np.linalg.inv(xvx), eta, False


def slopes(loss: Callable[[np.ndarray], float], t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the gradient and the second derivatives of loss at t by central differences."""
    e = 1e-3 * np.eye(len(t))
    grad = np.array([(loss(t + d) - loss(t - d)) / 2e-3 for d in e])
    hess = np.array(
        [[(loss(t + a + b) - loss(t + a - b) - loss(t - a + b) + loss(t - a - b)) / 4e-6 for b in e] for a in e]
    )
    return grad, (hess + hess.T) / 2


def fit(x: np.ndarray, y: np.ndarray, n: np.ndarray, parts: list[np.ndarray], start: list[float]) -> Fit:
    """Maximise the criterion over the log SDs of the random terms, from the SDs in start."""
    rate = y.sum() / n.sum()
    state = {"eta": np.log((y + 10 * rate) / (n - y + 10 * (1 - rate))), "zero": 0.0}

    def loss(t: np.ndarray) -> float:
        k = sum(np.exp(2 * a) * c for a, c in zip(t, parts, strict=True))
        crit, _, _, eta, ok = mode(x, y, n, k, state["eta"])
        if ok:
            state["eta"] = eta
        return state["zero"] - crit

    state["zero"] = -loss(np.log(start))  # near 0, so that the stopping rule works on differences
    out = minimize(
        loss,
        np.log(start),
        method="L-BFGS-B",
        bounds=[(LOW, HIGH)] * len(parts),
        options={"eps": 1e-4, "ftol": 1e-10, "gtol": 1e-4, "maxiter": 200},
    )
    t = out.x
    for _ in range(8):  # Newton steps to the top: L-BFGS-B stops a little early on numerical slopes
        free = (t > LOW + 0.01) & (t < HIGH - 0.01)
        grad, hess = slopes(loss, t)
        grad = grad * free
        if np.max(np.abs(grad)) < 1e-4:
            break
        val, vec = np.linalg.eigh(np.where(np.outer(free, free), hess, np.eye(len(t))))
        move = -vec @ (vec.T @ grad / np.maximum(np.abs(val), 1e-3))
        move *= min(1.0, 0.5 / np.max(np.abs(move)))
        while loss(np.clip(t + move, LOW, HIGH)) > loss(t) and np.max(np.abs(move)) > 1e-7:
            move = move / 2
        t = np.clip(t + move, LOW, HIGH)
    k = sum(np.exp(2 * a) * c for a, c in zip(t, parts, strict=True))
    crit, b, cov, eta, ok = mode(x, y, n, k, state["eta"])
    free = (t > LOW + 0.01) & (t < HIGH - 0.01)
    flat = float(np.max(np.abs(slopes(loss, t)[0] * free))) < 0.01
    return Fit(b, np.sqrt(np.diag(cov)), np.exp(t), crit, eta, bool(ok and flat))
