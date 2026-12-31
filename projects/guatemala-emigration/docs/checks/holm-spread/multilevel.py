"""Binomial multilevel models by Laplace approximation, with REML or ML for the variances. Written for this check.

One observation per municipality, so its own effect is eliminated by hand and only the fixed effects and the department
effects need a dense matrix. The gradient of the criterion is exact; BFGS moves the log precisions.
"""

from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from numpy.typing import NDArray
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize
from scipy.special import expit

Vector = NDArray[np.float64]
START_SD = (0.55, 0.2, 0.8)  # department, slope, municipality
SD_RANGE = (1e-4, 20.0)
NEWTON_STEPS = 60
SMALL = 1e-9
GRADIENT = 1e-4


@dataclass
class Fit:
    """Fixed effects, their standard errors, the SDs (department blocks, then municipality) and the criterion."""

    beta: Vector
    se: Vector
    sd: Vector
    criterion: float
    ok: bool


class Model:
    """Fixed columns x and blocks of random columns, each block with one variance, plus one effect per row."""

    def __init__(self, x: Vector, blocks: list[Vector], *, reml: bool = True) -> None:
        """Join the columns and remember which belong to which block."""
        self.a = np.hstack([x, *blocks])
        self.p = x.shape[1]
        self.reml = reml
        ends = np.cumsum([self.p] + [b.shape[1] for b in blocks])
        self.parts = [slice(int(s), int(e)) for s, e in pairwise(ends)]

    def mode(self, y: Vector, n: Vector, lam: Vector, start: tuple[Vector, Vector]) -> tuple:
        """Newton steps to the joint mode at the given precisions; every step must not lower the penalised fit."""
        a = self.a
        pen = np.zeros(a.shape[1])
        for part, value in zip(self.parts, lam[:-1], strict=True):
            pen[part] = value
        own = lam[-1]
        g, u = start

        def height(g: Vector, u: Vector) -> tuple[float, Vector]:
            eta = a @ g + u
            fit = float(y @ eta - n @ np.logaddexp(0, eta))
            return fit - 0.5 * float(pen @ (g * g)) - 0.5 * own * float(u @ u), eta

        now, eta = height(g, u)
        done = False
        for _ in range(NEWTON_STEPS):
            mu = expit(eta)
            w = n * mu * (1 - mu)
            keep = own / (w + own)
            k = a.T @ (a * (w * keep)[:, None])
            k[np.diag_indices_from(k)] += pen
            factor = cho_factor(k, lower=True, check_finite=False)
            left = y - mu * n
            gu = left - own * u
            gg = a.T @ left - pen * g
            dg = cho_solve(factor, gg - a.T @ (gu * (1 - keep)), check_finite=False)
            du = (gu - w * (a @ dg)) / (w + own)
            gain = float(gg @ dg + gu @ du)
            if gain < SMALL:
                done = True
                break
            step = 1.0
            while step > SMALL:
                new, eta_new = height(g + step * dg, u + step * du)
                if new >= now - SMALL:
                    break
                step /= 2
            g, u, now, eta = g + step * dg, u + step * du, new, eta_new
        return g, u, now, w, mu, factor, done

    def criterion(self, y: Vector, n: Vector, theta: Vector, start: tuple[Vector, Vector]) -> tuple:
        """Return minus the Laplace log restricted likelihood, its gradient in the log precisions, and the mode."""
        lam = np.exp(theta)
        own = lam[-1]
        g, u, top, w, mu, factor, done = self.mode(y, n, lam, start)
        a, p = self.a, self.p
        inv = cho_solve(factor, np.eye(a.shape[1]), check_finite=False)
        logdet = 2 * float(np.log(np.diag(factor[0])).sum()) + float(np.log(w + own).sum())
        sizes = [s.stop - s.start for s in self.parts] + [len(y)]
        value = -top + 0.5 * logdet - 0.5 * float(np.dot(sizes, theta))
        keep = own / (w + own)
        ai = a @ inv
        h = np.einsum("ij,ij->i", ai, a)
        var = h * keep**2 + 1 / (w + own)
        trace = [float(np.trace(inv[s, s])) for s in self.parts]
        trace.append(float((1 / (w + own) + (1 - keep) ** 2 * h).sum()))
        if not self.reml:  # maximum likelihood: the determinant without the fixed effects
            q = inv[p:, p:] - inv[p:, :p] @ np.linalg.solve(inv[:p, :p], inv[:p, p:])
            value -= 0.5 * float(np.linalg.slogdet(np.linalg.inv(inv[:p, :p]))[1])
            z = a[:, p:]
            h = np.einsum("ij,ij->i", z @ q, z)
            var = h * keep**2 + 1 / (w + own)
            trace = [float(np.trace(q[s.start - p : s.stop - p, s.start - p : s.stop - p])) for s in self.parts]
            trace.append(float((1 / (w + own) + (1 - keep) ** 2 * h).sum()))
        bend = w * (1 - 2 * mu) * var  # how the determinant moves with each linear predictor
        slope = np.empty(len(theta))
        for j, s in enumerate(self.parts):
            move = -lam[j] * keep * (ai[:, s] @ g[s])
            slope[j] = 0.5 * lam[j] * (float(g[s] @ g[s]) + trace[j]) - 0.5 * sizes[j] + 0.5 * float(bend @ move)
        vg = -inv @ (a.T @ ((1 - keep) * u))
        move = -own * (keep * (a @ vg) + u / (w + own))
        slope[-1] = 0.5 * own * (float(u @ u) + trace[-1]) - 0.5 * sizes[-1] + 0.5 * float(bend @ move)
        return value, slope, (g, u), inv, done

    def fit(self, y: Vector, n: Vector, sd: tuple[float, ...], held: tuple[int, ...] = ()) -> Fit:
        """Move the SDs that are not held from their start to the best criterion."""
        full = -2 * np.log(np.array(sd, dtype=float))
        free = [j for j in range(len(full)) if j not in held]
        share = (y.sum() + 0.5) / (n.sum() + 1)
        first = np.zeros(self.a.shape[1])
        first[0] = np.log(share / (1 - share))
        state = [(first, np.zeros(len(y)))]
        modes = [True]

        def target(t: Vector) -> tuple[float, Vector]:
            full[free] = t
            value, slope, state[0], _, modes[0] = self.criterion(y, n, full, state[0])
            return value, slope[free]

        low, high = -2 * np.log(SD_RANGE[1]), -2 * np.log(SD_RANGE[0])
        got = minimize(target, full[free], jac=True, method="L-BFGS-B", bounds=[(low, high)] * len(free),
                       options={"gtol": GRADIENT, "ftol": 1e-13, "maxiter": 200})
        full[free] = got.x
        value, slope, state[0], inv, inner = self.criterion(y, n, full, state[0])
        flat = np.abs(slope[free]) < 0.01  # noqa: PLR2004 - a log precision whose slope is under 0.01 is at its best
        edge = np.isclose(got.x, high) | np.isclose(got.x, low)
        p = self.p
        return Fit(state[0][0][:p], np.sqrt(np.diag(inv)[:p]), np.exp(-full / 2), value,
                   bool(inner and np.all(flat | edge)))
