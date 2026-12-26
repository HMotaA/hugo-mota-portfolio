"""Binomial logit with department and municipality normal intercepts: Newton steps and a Laplace REML criterion.

Written from scratch with numpy and scipy only. Each row's linear predictor is a sum of one effect per categorical key
and one per municipality, so every cross-product is a table of row weights by pairs of codes.
"""

from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray
from scipy import linalg, optimize, special

Array = NDArray[np.float64]
Codes = NDArray[np.int64]
SD_BOUNDS = (1e-3, 20.0)
SMALLEST_STEP = 1e-8
PQL_TOL = 1e-4


@dataclass
class Fit:
    """Penalised fit at fixed standard deviations."""

    sds: tuple[float, float]
    coef: Array
    hessian: Array
    loglik: float
    criterion: float
    steps: int


@dataclass
class Model:
    """Cells with category codes; `muni_inputs` and `dep_of_muni` have one entry per municipality code."""

    keys: list[Codes]
    muni: Codes
    dep_of_muni: Codes
    muni_inputs: Array
    events: Array
    trials: Array
    pairs: dict[tuple[int, int], Codes] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Set up block positions, the pair indexes and the map from coefficients to level effects."""
        self.codes = [*self.keys, self.muni]
        self.sizes = [int(c.max()) + 1 for c in self.codes]
        self.offsets = np.concatenate([[0], np.cumsum(self.sizes)])
        for i in range(len(self.codes)):
            for j in range(i + 1, len(self.codes)):
                self.pairs[i, j] = self.codes[i] * self.sizes[j] + self.codes[j]
        n_muni, n_dep = self.sizes[-1], int(self.dep_of_muni.max()) + 1
        base = self.offsets[-2]
        blocks = [np.zeros((self.offsets[-1], 1))]
        blocks[0][base:, 0] = 1.0
        for k, size in enumerate(self.sizes[:-1]):
            block = np.zeros((self.offsets[-1], size - 1))
            block[self.offsets[k] + 1 + np.arange(size - 1), np.arange(size - 1)] = 1.0
            blocks.append(block)
        muni_part = np.hstack([self.muni_inputs, np.eye(n_dep)[self.dep_of_muni], np.eye(n_muni)])
        blocks.append(np.vstack([np.zeros((base, muni_part.shape[1])), muni_part]))
        self.to_levels = np.hstack(blocks)
        self.n_dep, self.n_muni = n_dep, n_muni
        self.n_fixed = self.to_levels.shape[1] - n_dep - n_muni

    def eta(self, coef: Array) -> Array:
        """Linear predictor of each row."""
        effects = self.to_levels @ coef
        total = np.zeros(len(self.events))
        for k, code in enumerate(self.codes):
            total += effects[self.offsets[k] : self.offsets[k + 1]][code]
        return total

    def loglik(self, eta: Array) -> float:
        """Binomial log-likelihood without the constant."""
        return float(self.events @ eta - self.trials @ np.logaddexp(0.0, eta))

    def score(self, residual: Array) -> Array:
        """X' residual."""
        parts = [np.bincount(c, residual, s) for c, s in zip(self.codes, self.sizes, strict=True)]
        return self.to_levels.T @ np.concatenate(parts)

    def information(self, weight: Array) -> Array:
        """X' W X."""
        table = np.zeros((self.offsets[-1], self.offsets[-1]))
        for k, (code, size) in enumerate(zip(self.codes, self.sizes, strict=True)):
            place = np.arange(self.offsets[k], self.offsets[k + 1])
            table[place, place] = np.bincount(code, weight, size)
        for (i, j), index in self.pairs.items():
            block = np.bincount(index, weight, self.sizes[i] * self.sizes[j]).reshape(self.sizes[i], self.sizes[j])
            rows = slice(self.offsets[i], self.offsets[i + 1])
            cols = slice(self.offsets[j], self.offsets[j + 1])
            table[rows, cols], table[cols, rows] = block, block.T
        return self.to_levels.T @ table @ self.to_levels

    def penalty(self, sds: tuple[float, float]) -> Array:
        """Diagonal of the penalty: 0 for fixed effects, 1/SD^2 for random intercepts."""
        return np.concatenate(
            [np.zeros(self.n_fixed), np.full(self.n_dep, sds[0] ** -2.0), np.full(self.n_muni, sds[1] ** -2.0)]
        )

    def start(self) -> Array:
        """Zero coefficients with the intercept at the overall rate."""
        coef = np.zeros(self.to_levels.shape[1])
        coef[0] = special.logit(self.events.sum() / self.trials.sum())
        return coef

    def fit(self, sds: tuple[float, float], start: Array | None = None, tol: float = 1e-9) -> Fit:
        """Newton steps with halving until the Newton decrement is below `tol`; then the criterion."""
        coef = self.start() if start is None else start
        pen = self.penalty(sds)
        eta = self.eta(coef)
        value = self.loglik(eta) - 0.5 * float(pen @ coef**2)
        for step in range(1, 101):
            mu = special.expit(eta)
            hess = self.information(self.trials * mu * (1.0 - mu)) + np.diag(pen)
            grad = self.score(self.events - self.trials * mu) - pen * coef
            chol = linalg.cho_factor(hess, lower=True)
            move = linalg.cho_solve(chol, grad)
            if float(grad @ move) < tol:
                return Fit(sds, coef, hess, self.loglik(eta), self._laplace(value, pen, chol[0]), step)
            size = 1.0
            while True:
                new = coef + size * move
                new_eta = self.eta(new)
                new_value = self.loglik(new_eta) - 0.5 * float(pen @ new**2)
                if new_value >= value - 1e-7:
                    break
                size /= 2.0
                if size < SMALLEST_STEP:
                    raise RuntimeError("step halving failed")
            coef, eta, value = new, new_eta, new_value
        raise RuntimeError("Newton steps did not converge")

    def _laplace(self, penalised: float, pen: Array, chol: Array) -> float:
        half_logdet_h = float(np.log(np.diag(chol)).sum())
        half_logdet_s = 0.5 * float(np.log(pen[self.n_fixed :]).sum())
        return penalised + half_logdet_s - half_logdet_h + 0.5 * self.n_fixed * np.log(2.0 * np.pi)

    def optimise(self, start: tuple[float, float]) -> tuple[Fit, int]:
        """Nelder-Mead on the log SDs from one start; coefficients carry over between evaluations of this start."""
        last: list[Fit] = []

        def loss(log_sds: Array) -> float:
            sds = np.exp(np.clip(log_sds, *np.log(SD_BOUNDS)))
            last[:] = [self.fit((float(sds[0]), float(sds[1])), last[0].coef if last else None)]
            return -last[0].criterion

        first = np.log(np.array(start))
        simplex = np.array([first, first + np.array([0.5, 0.0]), first + np.array([0.0, 0.5])])
        options = {"initial_simplex": simplex, "xatol": 5e-4, "fatol": 1e-5, "maxfev": 300}
        found = optimize.minimize(loss, first, method="Nelder-Mead", options=options)
        if not found.success:
            raise RuntimeError(found.message)
        sds = np.exp(np.clip(found.x, *np.log(SD_BOUNDS)))
        return self.fit((float(sds[0]), float(sds[1])), last[0].coef), int(found.nfev)

    def profile(self, dep_sd: float, near: Fit) -> Fit:
        """Best municipality SD at a fixed department SD."""
        coef = [near.coef]

        def loss(log_sd: float) -> float:
            fit = self.fit((dep_sd, float(np.exp(log_sd))), coef[0])
            coef[0] = fit.coef
            return -fit.criterion

        middle = np.log(near.sds[1])
        best = optimize.minimize_scalar(loss, bounds=(middle - 1.0, middle + 1.0), method="bounded",
                                        options={"xatol": 1e-3})
        return self.fit((dep_sd, float(np.exp(best.x))), coef[0])

    def pql(self, near: Fit, rounds: int = 30) -> tuple[float, float]:
        """SDs by penalised quasi-likelihood: Gaussian REML (scale 1) on the working response, iterated."""
        sds, coef = near.sds, near.coef
        for _ in range(rounds):
            mu = special.expit(self.eta(coef))
            info = self.information(self.trials * mu * (1.0 - mu))
            rhs = info @ coef + self.score(self.events - self.trials * mu)

            def loss(log_sds: Array, info: Array = info, rhs: Array = rhs) -> float:
                pen = self.penalty((float(np.exp(log_sds[0])), float(np.exp(log_sds[1]))))
                low = linalg.cholesky(info + np.diag(pen), lower=True)
                half = linalg.solve_triangular(low, rhs, lower=True)
                logdets = float(np.log(np.diag(low)).sum()) - 0.5 * float(np.log(pen[self.n_fixed :]).sum())
                return logdets - 0.5 * float(half @ half)

            found = optimize.minimize(loss, np.log(sds), method="Nelder-Mead", options={"xatol": 1e-5, "fatol": 1e-7})
            new = (float(np.exp(found.x[0])), float(np.exp(found.x[1])))
            coef = np.linalg.solve(info + np.diag(self.penalty(new)), rhs)
            done = max(abs(np.log(new[0] / sds[0])), abs(np.log(new[1] / sds[1]))) < PQL_TOL
            sds = new
            if done:
                return sds
        raise RuntimeError("PQL did not converge")


def holm(p_values: Array) -> Array:
    """Holm-adjusted p-values."""
    order = np.argsort(p_values)
    scaled = p_values[order] * np.arange(len(p_values), 0, -1)
    adjusted = np.empty_like(p_values)
    adjusted[order] = np.minimum(np.maximum.accumulate(scaled), 1.0)
    return adjusted
