"""The Part 4 mixed model, fitted fast enough to repeat a thousand times.

The cells enter one pass over all rows (`totals`), which gives the weighted cross-products by municipality and
department. After that, every fit works on those products alone: the municipality effects are integrated out one by one,
then the department's intercept and, when asked, its slope. The variances maximise the restricted likelihood (REML) of
the linearised model, repeated until it stops moving: penalised quasi-likelihood (PQL), the method of mgcv's bam.
Leaving out a department only leaves its products out of the sums.
"""

# ruff: noqa: E402 - the thread limits must come before numpy

import os
from dataclasses import dataclass
from pathlib import Path

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
from numba import njit
from scipy.optimize import minimize

Array = np.ndarray
LOW, HIGH = np.log(1e-3), 2.0  # bounds of a log SD


@njit(cache=True)
def totals(codes, muni, dep, py, ev, trait, place, by_sex):  # type: ignore[no-untyped-def]  # noqa: ANN001, ANN201, C901, PLR0913
    """Return weight totals and residual totals by municipality and department at one linear predictor."""
    nt, nm, nd = len(trait), len(place), len(by_sex)
    w_m, r_m, b_m = np.zeros(nm), np.zeros(nm), np.zeros((nm, nt))
    a_d, r_d = np.zeros((nd, nt, nt)), np.zeros((nd, nt))
    k = codes.shape[1]
    for i in range(len(muni)):
        if py[i] <= 0:
            continue
        m = muni[i]
        d = dep[m]
        eta = place[m]
        for j in range(k):
            if codes[i, j] >= 0:
                eta += trait[codes[i, j]]
        if codes[i, 0] >= 0:
            eta += by_sex[d]
        p = 1 / (1 + np.exp(-eta))
        r, w = ev[i] - py[i] * p, py[i] * p * (1 - p)
        w_m[m] += w
        r_m[m] += r
        for j in range(k):
            a = codes[i, j]
            if a >= 0:
                r_d[d, a] += r
                b_m[m, a] += w
                for q in range(j + 1):
                    if codes[i, q] >= 0:
                        a_d[d, a, codes[i, q]] += w
    for d in range(nd):
        for a in range(nt):
            for b in range(a):
                v = a_d[d, a, b] + a_d[d, b, a]
                a_d[d, a, b] = v
                a_d[d, b, a] = v
    return w_m, r_m, b_m, a_d, r_d


@njit(cache=True)
def reduced(sds, slope, keep, dep, w, c, q, p_d, h_d):  # type: ignore[no-untyped-def]  # noqa: ANN001, ANN201, C901, PLR0912, PLR0913
    """Integrate every random effect out: return the fixed-effect matrix, its right side and the rest of the criterion.

    sds: department, municipality, slope. slope: the column whose slope differs by department, or -1. `q` holds, for
    each municipality, the products of the columns with its indicator; the intercept is column 0.
    """
    n, nd = q.shape[1], len(p_d)
    m_all, h_all, rest = np.zeros((n, n)), np.zeros(n), 0.0
    m_one, h_one = np.zeros((nd, n, n)), np.zeros((nd, n))
    for d in range(nd):
        if keep[d]:
            m_one[d] = p_d[d]
            h_one[d] = h_d[d]
    s2 = sds[1] ** 2
    for m in range(len(w)):
        d = dep[m]
        if not keep[d]:
            continue
        t = s2 / (1 + w[m] * s2)
        rest += np.log(1 + w[m] * s2) - t * c[m] ** 2
        for a in range(n):
            f = t * q[m, a]
            h_one[d, a] -= f * c[m]
            row = m_one[d, a]
            for b in range(a + 1):
                row[b] -= f * q[m, b]
    size = 1 if slope < 0 else 2
    cols = np.array([0, max(slope, 0)])[:size]
    lam = np.array([sds[0], sds[2]])[:size]
    for d in range(nd):
        if not keep[d]:
            continue
        one = m_one[d]
        u = np.zeros((size, n))
        for i in range(size):
            for b in range(n):
                u[i, b] = lam[i] * (one[cols[i], b] if b <= cols[i] else one[b, cols[i]])
        g = np.array([lam[i] * h_one[d, cols[i]] for i in range(size)])
        if size == 1:
            det = 1 + lam[0] * u[0, 0]
            inv = np.array([[1 / det]])
        else:
            k00, k01, k11 = 1 + lam[0] * u[0, cols[0]], lam[1] * u[0, cols[1]], 1 + lam[1] * u[1, cols[1]]
            det = k00 * k11 - k01 * k01
            inv = np.array([[k11, -k01], [-k01, k00]]) / det
        rest += np.log(det)
        for i in range(size):
            for j in range(size):
                rest -= g[i] * inv[i, j] * g[j]
                for a in range(n):
                    f = u[i, a] * inv[i, j]
                    h_one[d, a] -= f * g[j]
                    for b in range(a + 1):
                        one[a, b] -= f * u[j, b]
        m_all += one
        h_all += h_one[d]
    for a in range(n):
        for b in range(a):
            m_all[b, a] = m_all[a, b]
    low = np.linalg.cholesky(m_all)
    beta = np.linalg.solve(m_all, h_all)
    rest += 2 * np.log(np.diag(low)).sum() - (h_all * beta).sum()
    return rest, beta, m_all


@dataclass
class Fit:
    """One answer: SDs (department, municipality, slope), 42 fixed effects (intercept first) and their errors."""

    sds: Array
    beta: Array
    se: Array
    value: float


@dataclass
class Work:
    """The linearised model at one linear predictor."""

    dep: Array
    w: Array
    c: Array
    q: Array
    p_d: Array
    h_d: Array

    def value(self, sds: Array, slope: int, keep: Array) -> float:
        """Return minus twice the restricted log-likelihood, up to a constant."""
        return reduced(sds, slope, keep, self.dep, self.w, self.c, self.q, self.p_d, self.h_d)[0]

    def search(self, start: Array, slope: int = -1, keep: Array | None = None, fixed_dep: float = 0.0) -> Fit:
        """Find the SDs by Nelder-Mead on their logs; `fixed_dep` holds the department SD of the faulty fit."""
        keep = np.ones(len(self.p_d), dtype=np.bool_) if keep is None else keep
        size = 2 if slope < 0 else 3

        def sds(x: Array) -> Array:
            v = np.exp(np.clip(x, LOW, HIGH))
            return np.r_[fixed_dep, v, 0.0][:3] if fixed_dep else np.r_[v, 0.0][:3]

        first = np.log(np.maximum(start[:size], 0.05))
        first = first[1:] if fixed_dep else first
        o = minimize(
            lambda x: self.value(sds(x), slope, keep),
            first,
            method="Nelder-Mead",
            options={
                "xatol": 3e-3,
                "fatol": 2e-4,
                "maxfev": 600,
                "initial_simplex": np.vstack([first, first + 0.3 * np.eye(len(first))]),
            },
        )
        if not o.success:
            raise RuntimeError(o.message)
        best = sds(o.x)
        value, beta, m = reduced(best, slope, keep, self.dep, self.w, self.c, self.q, self.p_d, self.h_d)
        return Fit(best, beta, np.sqrt(np.diag(np.linalg.inv(m))), value)

    def effects(self, fit: Fit, slope: int = -1) -> tuple[Array, Array]:
        """Return each municipality's place effect (without traits or slopes on sex) and each department's slope."""
        nd, s2 = len(self.p_d), fit.sds[1] ** 2
        cols = [0] if slope < 0 else [0, slope]
        lam = np.array([fit.sds[0], fit.sds[2]])[: len(cols)]
        t = s2 / (1 + self.w * s2)
        left = self.c - self.q @ fit.beta
        dev = np.zeros((nd, 2))
        for d in range(nd):
            at = self.dep == d
            qs = self.q[at][:, cols]
            m = self.p_d[d][np.ix_(cols, cols)] - (qs * t[at, None]).T @ qs
            g = (self.h_d[d] - self.p_d[d] @ fit.beta)[cols] - qs.T @ (t[at] * left[at])
            dev[d, : len(cols)] = lam * np.linalg.solve(np.eye(len(cols)) + lam[:, None] * m * lam, lam * g)
        u = t * (left - self.q[:, 0] * dev[self.dep, 0] - (self.q[:, slope] * dev[self.dep, 1] if slope > 0 else 0))
        return dev[self.dep, 0] + u, dev[:, 1]


class Cells:
    """The design: cells with trait codes, person-years, and one row of 12 inputs per municipality."""

    def __init__(self, path: Path) -> None:
        """Read the file that docs/checks/fit-audit/part4.py makes."""
        z = np.load(path)
        self.codes, self.muni, self.py, self.ev = z["codes"], z["muni"], z["py"], z["ev"]
        self.x, self.names = z["x"], [str(n) for n in z["names"]]
        self.labels, self.dep = np.unique(z["dep"], return_inverse=True)
        self.nt = len(self.names)

    def work(self, ev: Array, trait: Array, place: Array, by_sex: Array) -> Work:
        """Linearise at trait effects, municipality effects and the departments' extra effect of women."""
        w, r, b, a, r_d = totals(self.codes, self.muni, self.dep, self.py, ev, trait, place, by_sex)
        nd, n = len(a), 1 + self.nt + self.x.shape[1]
        q = np.hstack([w[:, None], b, w[:, None] * self.x])
        s = by_sex[self.dep]
        c = r + b @ trait + w * place + b[:, 0] * s
        p_d, h_d = np.zeros((nd, n, n)), np.zeros((nd, n))
        t = slice(1, 1 + self.nt)
        for d in range(nd):
            at = self.dep == d
            f = np.hstack([np.ones((at.sum(), 1)), self.x[at]])
            place_cols = np.r_[0, np.arange(1 + self.nt, n)]
            p_d[d][t, t] = a[d]
            p_d[d][np.ix_(place_cols, place_cols)] = f.T @ (f * w[at, None])
            cross = f.T @ b[at]
            p_d[d][place_cols, t] = cross
            p_d[d][t, place_cols] = cross.T
            h_d[d, place_cols] = f.T @ c[at]
            h_d[d, t] = r_d[d] + a[d] @ trait + b[at].T @ place[at] + a[d][:, 0] * by_sex[d]
        return Work(self.dep, w, c, q, p_d, h_d)

    def fit_pql(  # noqa: PLR0913 - the starting point has four parts
        self, ev: Array, trait: Array, place: Array, by_sex: Array, start: Array, slope: int = -1, tol: float = 5e-3
    ) -> tuple[Work, Fit, int]:
        """Linearise and fit until no coefficient moves by `tol` standard errors and no SD by 0.5%."""
        old: Fit | None = None
        for step in range(1, 26):
            work = self.work(ev, trait, place, by_sex)
            fit = work.search(start if old is None else old.sds, slope)
            if old is not None:
                moved = np.abs((fit.beta - old.beta) / fit.se).max()
                gap = np.abs(np.log(np.maximum(fit.sds, 1e-2) / np.maximum(old.sds, 1e-2))).max()
                if moved < tol and gap < 5e-3:  # noqa: PLR2004 - half a percent, the search's own noise
                    return work, fit, step
            old = fit
            extra, dev = work.effects(fit, slope)
            trait = fit.beta[1 : 1 + self.nt]
            place = fit.beta[0] + self.x @ fit.beta[1 + self.nt :] + extra
            by_sex = dev if slope == 1 else np.zeros_like(dev)
            if slope > self.nt:
                place = place + self.x[:, slope - 1 - self.nt] * dev[self.dep]
        raise RuntimeError("no convergence in 25 rounds")
