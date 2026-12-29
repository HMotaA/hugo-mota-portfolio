"""The Gaussian process of src/predict_ml.py: its log marginal likelihood, gradient and predictions, written for speed.

Kernel: constant * RBF (one length scale per input) + white noise, plus the known binomial noise of each municipality.
It is the likelihood of docs/checks/fit-audit/gp.py on the lower triangle only; run.py compares it with scikit-learn's.
"""

import numpy as np
from scipy.linalg.lapack import dpotrf, dpotri, dpotrs
from scipy.optimize import minimize

LOW, HIGH = (1e-5, 0.01, 1e-6), (1e5, 1000.0, 10.0)  # the study's bounds: constant, length scales, white noise


class Likelihood:
    """Log marginal likelihood of standardised targets at log settings (constant, length scales, white noise)."""

    def __init__(self, x: np.ndarray, r: np.ndarray, alpha: np.ndarray) -> None:
        """Keep the squared distances of the pairs of rows and the target in standard deviations."""
        self.x, self.alpha, self.mean, self.sd = x, alpha, float(r.mean()), float(r.std())
        self.t = (r - self.mean) / self.sd
        self.i, self.j = np.tril_indices(len(r), -1)
        self.d2 = (x[self.i] - x[self.j]) ** 2
        p = x.shape[1]
        self.low, self.high = (np.log([b[0], *[b[1]] * p, b[2]]) for b in (LOW, HIGH))

    def value(self, theta: np.ndarray) -> tuple[float, np.ndarray]:
        """Return minus the log likelihood and its gradient."""
        n, inv, noise = len(self.t), np.exp(-2 * theta[1:-1]), np.exp(theta[-1])
        k = np.exp(theta[0] - 0.5 * (self.d2 @ inv))
        full = np.zeros((n, n), order="F")
        full[self.i, self.j] = k
        full[np.diag_indices(n)] = np.exp(theta[0]) + noise + self.alpha
        chol, bad = dpotrf(full, lower=1, overwrite_a=1)
        if bad:
            return 1e10, np.zeros(len(theta))
        a = dpotrs(chol, self.t, lower=1)[0]
        lml = -0.5 * self.t @ a - np.log(np.diag(chol)).sum() - 0.5 * n * np.log(2 * np.pi)
        inverse = dpotri(chol, lower=1)[0]
        m = (a[self.i] * a[self.j] - inverse[self.i, self.j]) * k  # each pair counts twice, which cancels the 1/2
        trace = float((a * a - np.diag(inverse)).sum())
        grad = np.r_[m.sum() + 0.5 * np.exp(theta[0]) * trace, (m @ self.d2) * inv, 0.5 * noise * trace]
        return -float(lml), -grad

    def climb(self, start: np.ndarray) -> tuple[float, np.ndarray]:
        """Maximise the log likelihood from one start, inside the study's bounds (L-BFGS-B)."""
        o = minimize(
            self.value,
            np.clip(start, self.low, self.high),
            jac=True,
            method="L-BFGS-B",
            bounds=list(zip(self.low, self.high, strict=True)),
            options={"maxiter": 2000, "maxfun": 20000, "ftol": 1e-12, "gtol": 1e-6},
        )
        return -float(o.fun), o.x
