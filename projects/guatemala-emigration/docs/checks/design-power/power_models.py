"""The study's five models and its comparison with (b), in own code fast enough for thousands of datasets.

(a) household-weighted mean; (b) binomial GLM; (c) multilevel model, fixed part (no spatial term); (d) gradient
boosting; (e) and (el, "e-linear") Gaussian processes; "cre" is (c) with the department's own effect.
"""

from typing import Any

import numpy as np
import power_world  # noqa: F401 - sets one math thread before numba starts
from numba import njit
from scipy.linalg.lapack import dpotrf, dpotri, dpotrs
from scipy.optimize import minimize
from scipy.special import expit

SIGMAS = np.geomspace(0.15, 1.8, 13)
TAUS = np.r_[0.0, np.geomspace(0.08, 1.8, 13)]
STEP, MAX_TREES, RATE, MIN_LEAF = 50, 2000, 0.05, 20  # 20 municipalities are the study's 40 rows (two for each)
BAR, RESAMPLES = 0.5, 2000
Data = dict[str, Any]


def glm2(z: np.ndarray, k: np.ndarray, n: np.ndarray) -> np.ndarray:
    """Fit a binomial GLM with one input by iteratively reweighted least squares, halving a step that overshoots."""
    x = np.c_[np.ones_like(z), z]
    b = np.array([np.log(k.sum() / (n - k).sum()), 0.0])

    def loglik(q: np.ndarray) -> float:
        return float((k * (x @ q) - n * np.logaddexp(0, x @ q)).sum())

    for _ in range(30):
        p = expit(x @ b)
        step = np.linalg.solve(x.T @ ((n * p * (1 - p))[:, None] * x), x.T @ (k - n * p))
        now = loglik(b)
        while loglik(b + step) < now - 1e-9 * abs(now) and np.abs(step).max() > 1e-9:
            step = step / 2
        b = b + step
        if np.abs(step).max() < 1e-10:
            break
    return b


@njit(cache=True, fastmath=True)
def reml(x, y, a, dep, n_dep, train, sigmas, taus):  # noqa: ANN001, ANN201, C901, PLR0912, PLR0913
    """Fit y = x b + department + municipality + noise of known variance a, by REML over a grid of the two SDs."""
    n, p = x.shape
    best = 1e300
    coef, effect = np.zeros(p), np.zeros(n_dep)
    for sg in sigmas:
        s, r, c, ld = np.zeros((p, p)), np.zeros(p), 0.0, 0.0
        t, m, w_sum = np.zeros((n_dep, p)), np.zeros(n_dep), np.zeros(n_dep)
        for i in range(n):
            if not train[i]:
                continue
            w, d = 1.0 / (sg * sg + a[i]), dep[i]
            ld -= np.log(w)
            c += w * y[i] * y[i]
            w_sum[d] += w
            m[d] += w * y[i]
            for j in range(p):
                wx = w * x[i, j]
                t[d, j] += wx
                r[j] += wx * y[i]
                for q in range(j + 1):
                    s[j, q] += wx * x[i, q]
        for tau in taus:
            am, b, cc, l2, t2 = s.copy(), r.copy(), c, ld, tau * tau
            for d in range(n_dep):
                if w_sum[d] == 0:
                    continue
                g = t2 / (1 + t2 * w_sum[d])
                l2 += np.log(1 + t2 * w_sum[d])
                cc -= g * m[d] * m[d]
                for j in range(p):
                    gt = g * t[d, j]
                    b[j] -= gt * m[d]
                    for q in range(j + 1):
                        am[j, q] -= gt * t[d, q]
            for j in range(p):
                for q in range(j):
                    am[q, j] = am[j, q]
            low = np.linalg.cholesky(am)
            half = np.linalg.solve(low, b)
            score = l2 + cc - (half * half).sum() + 2 * np.log(np.diag(low)).sum()
            if score < best:
                best = score
                coef = np.linalg.solve(low.T, half)
                for d in range(n_dep):
                    rest = m[d]
                    for j in range(p):
                        rest -= t[d, j] * coef[j]
                    effect[d] = t2 * rest / (1 + t2 * w_sum[d])
    return coef, effect


@njit(cache=True, fastmath=True)
def boost(xt, order, k, n, train, f, trees, depth):  # noqa: ANN001, ANN201, C901, PLR0912, PLR0913, PLR0915
    """Add trees (log loss, Friedman's split) to f in place; a municipality is one weighted pair of rows."""
    p, n_all = xt.shape
    n_train = 0
    for i in range(n_all):
        n_train += train[i]
    rows, vals = np.empty((p, n_train), np.int64), np.empty((p, n_train))
    for j in range(p):
        q = 0
        for o in range(n_all):
            i = order[j, o]
            if train[i]:
                rows[j, q] = i
                vals[j, q] = xt[j, i]
                q += 1
    grad, hess, node = np.empty(n_all), np.empty(n_all), np.empty(n_all, np.int64)
    top = 2**depth
    all_g, all_w, all_c = np.empty(top), np.empty(top), np.empty(top, np.int64)
    best_gain, best_x, best_f = np.empty(top), np.empty(top), np.empty(top, np.int64)
    left_g, left_w, left_c, last = np.empty(top), np.empty(top), np.empty(top, np.int64), np.empty(top)
    num, den = np.empty(top), np.empty(top)
    for _ in range(trees):
        for i in range(n_all):
            q = 1 / (1 + np.exp(-f[i]))
            grad[i] = k[i] - n[i] * q
            hess[i] = n[i] * q * (1 - q)
            node[i] = 0
        for _level in range(depth):
            all_g[:] = 0
            all_w[:] = 0
            all_c[:] = 0
            best_gain[:] = 1e-12
            best_f[:] = -1
            for i in range(n_all):
                if train[i]:
                    all_g[node[i]] += grad[i]
                    all_w[node[i]] += n[i]
                    all_c[node[i]] += 1
            for j in range(p):
                left_g[:] = 0
                left_w[:] = 0
                left_c[:] = 0
                last[:] = 0
                for o in range(n_train):
                    i, x = rows[j, o], vals[j, o]
                    e = node[i]
                    if left_c[e] >= MIN_LEAF and all_c[e] - left_c[e] >= MIN_LEAF and x > last[e] + 1e-7:
                        wl = left_w[e]
                        wr = all_w[e] - wl
                        diff = left_g[e] * wr - (all_g[e] - left_g[e]) * wl
                        gain = diff * diff / (wl * wr * all_w[e])
                        if gain > best_gain[e]:
                            best_gain[e] = gain
                            best_f[e] = j
                            best_x[e] = 0.5 * (x + last[e])
                    left_g[e] += grad[i]
                    left_w[e] += n[i]
                    left_c[e] += 1
                    last[e] = x
            for i in range(n_all):
                e = node[i]
                node[i] = 2 * e + (1 if best_f[e] >= 0 and xt[best_f[e], i] > best_x[e] else 0)
        num[:] = 0
        den[:] = 0
        for i in range(n_all):
            if train[i]:
                num[node[i]] += grad[i]
                den[node[i]] += hess[i]
        for i in range(n_all):
            if den[node[i]] > 0:
                f[i] += RATE * num[node[i]] / den[node[i]]


def boosting(  # noqa: PLR0913 - the arrays of one fold
    x: np.ndarray, k: np.ndarray, n: np.ndarray, train: np.ndarray, folds: np.ndarray, groups: int | None
) -> tuple[np.ndarray, int, int]:
    """Tune trees and depth on inner folds (or `groups` sets of them) as the study does; return shares, depth, trees."""
    xt = np.ascontiguousarray(x.T)
    order = np.argsort(xt, axis=1, kind="stable")
    k, n = k.astype(float), n.astype(float)
    labels = np.unique(folds[train])
    if groups and len(labels) > groups:
        to = np.zeros(folds.max() + 1, int)
        to[labels] = np.arange(len(labels)) % groups
        folds, labels = to[folds], np.arange(groups)

    def start(rows: np.ndarray) -> np.ndarray:
        return np.full(len(k), np.log(k[rows].sum() / (n - k)[rows].sum()))

    best = {}
    for depth in (2, 3):
        inner = [(train & (folds != g), train & (folds == g)) for g in labels]
        scores = [start(a) for a, _ in inner]
        before = np.inf
        for trees in range(STEP, MAX_TREES + 1, STEP):
            deviance = 0.0
            for (a, b), f in zip(inner, scores, strict=True):
                boost(xt, order, k, n, a, f, STEP, depth)
                deviance += -2 * float((k[b] * f[b] - n[b] * np.logaddexp(0, f[b])).sum())
            if deviance >= before:
                break
            before = deviance
            best[depth] = (deviance, trees)
    depth = min((2, 3), key=lambda d: (best[d][0], d))
    f = start(train)
    boost(xt, order, k, n, train, f, best[depth][1], depth)
    return np.asarray(expit(f)), depth, best[depth][1]


@njit(cache=True, fastmath=True)
def _kernel(z, c, diagonal):  # noqa: ANN001, ANN202
    n, p = z.shape
    k = np.empty((n, n))
    for i in range(n):
        for j in range(i):
            s = 0.0
            for q in range(p):
                t = z[i, q] - z[j, q]
                s += t * t
            k[i, j] = c * np.exp(-0.5 * s)
            k[j, i] = k[i, j]
        k[i, i] = diagonal[i]
    return k


@njit(cache=True, fastmath=True)
def _slopes(z, k, inverse, a, c, w):  # noqa: ANN001, ANN202, PLR0913
    n, p = z.shape
    g, trace = np.zeros(p + 2), 0.0
    for i in range(n):
        for j in range(i):
            m = (a[i] * a[j] - inverse[i, j]) * k[i, j]
            g[0] -= m
            for q in range(p):
                t = z[i, q] - z[j, q]
                g[q + 1] -= m * t * t
        trace += a[i] * a[i] - inverse[i, i]
    g[0] -= 0.5 * trace * c
    g[p + 1] = -0.5 * trace * w
    return g


def gp_loss(th: np.ndarray, x: np.ndarray, y: np.ndarray, noise: np.ndarray) -> tuple[float, np.ndarray]:
    """Return the negative log marginal likelihood and its gradient: constant x ARD kernel + white + known noise."""
    p = x.shape[1]
    c, w, z = np.exp(th[0]), np.exp(th[p + 1]), x * np.exp(-th[1 : p + 1])
    k = _kernel(z, c, c + w + noise + 1e-10)
    low, bad = dpotrf(k, lower=1)
    if bad:
        return 1e25, np.zeros(p + 2)
    inverse = np.ascontiguousarray(dpotri(low, lower=1)[0])
    a = dpotrs(low, y, lower=1)[0]
    loss = 0.5 * float(y @ a) + float(np.log(np.diag(low)).sum()) + 0.5 * len(y) * np.log(2 * np.pi)
    return loss, _slopes(z, k, inverse, a, c, w)


def gp_best(x: np.ndarray, y: np.ndarray, noise: np.ndarray, starts: list[np.ndarray]) -> np.ndarray:
    """Return the best parameters (logs) over the starts, inside the study's bounds."""
    p = x.shape[1]
    logs = [(1e-5, 1e5), *[(0.01, 1000.0)] * p, (1e-6, 10.0)]
    bounds = [(np.log(a), np.log(b)) for a, b in logs]
    found = [
        minimize(gp_loss, s, args=(x, y, noise), jac=True, method="L-BFGS-B", bounds=bounds, options={"maxiter": 200})
        for s in starts
    ]
    return np.asarray(min(found, key=lambda r: r.fun).x)


def gp_mean(th: np.ndarray, x: np.ndarray, y: np.ndarray, noise: np.ndarray, new: np.ndarray) -> np.ndarray:
    """Return the predicted mean at new rows."""
    p = x.shape[1]
    scale = np.exp(-th[1 : p + 1])

    def k(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        a, b = a * scale, b * scale
        far = (a * a).sum(1)[:, None] + (b * b).sum(1) - 2 * a @ b.T
        return np.asarray(np.exp(th[0]) * np.exp(-0.5 * np.maximum(far, 0)))

    kk = k(x, x)
    kk[np.diag_indices(len(x))] = np.exp(th[0]) + np.exp(th[p + 1]) + noise + 1e-10
    return np.asarray(k(new, x) @ np.linalg.solve(kk, y))


def default_start(p: int) -> np.ndarray:
    """Return the study's own first start."""
    return np.r_[0.0, np.zeros(p), np.log(0.1)]


def eleven_starts(p: int, rng: np.random.Generator) -> list[np.ndarray]:
    """Return the study's search: its own start and 10 over the whole range allowed."""
    low, high = np.log([1e-5, 0.01, 1e-6]), np.log([1e5, 1000.0, 10.0])
    more = [
        np.r_[rng.uniform(low[0], high[0]), rng.uniform(low[1], high[1], p), rng.uniform(low[2], high[2])]
        for _ in range(10)
    ]
    return [default_start(p), *more]


def gaussian(  # noqa: PLR0913 - the arrays of one fold and the search
    d: Data, k: np.ndarray, n: np.ndarray, train: np.ndarray, linear: bool, warm: np.ndarray | None,
    rng: np.random.Generator, many: bool = False,
) -> tuple[np.ndarray, np.ndarray, float]:  # fmt: skip
    """Fit (e) or (e-linear); return the held-out shares, the parameters and the loss."""
    y, noise = np.log((k + 0.5) / (n - k + 0.5)), 1 / (k + 0.5) + 1 / (n - k + 0.5)
    x = d["X"] if linear else np.c_[d["X"], d["z"]]
    x = (x - x[train].mean(0)) / x[train].std(0)
    base = np.zeros(len(y))
    if linear:
        a = np.c_[np.ones_like(d["z"]), d["z"]]
        base = a @ np.linalg.lstsq(a[train], y[train], rcond=None)[0]
    r = (y - base)[train]
    p = x.shape[1]
    if many:
        starts = eleven_starts(p, rng)
    elif warm is None:
        starts = [default_start(p)]
        starts += [np.r_[rng.uniform(-2, 2), rng.uniform(-1, 5, p), rng.uniform(-5, 0)] for _ in range(2)]
    else:
        starts = [warm]
    unit, small = (r - r.mean()) / r.std(), noise[train] / r.var()
    th = gp_best(x[train], unit, small, starts)
    held = base[~train] + r.mean() + r.std() * gp_mean(th, x[train], unit, small, x[~train])
    return np.asarray(expit(held)), th, gp_loss(th, x[train], unit, small)[0]


def logits(d: Data) -> tuple[np.ndarray, np.ndarray]:
    """Return each municipality's empirical logit (the mean of two periods if there are two) and its variance."""
    n, periods = d["n"], [d[k] for k in ("y", "y2") if k in d]
    ls = [np.log((q + 0.5) / (n - q + 0.5)) for q in periods]
    vs = [1 / (q + 0.5) + 1 / (n - q + 0.5) for q in periods]
    return sum(ls) / len(ls), sum(vs) / len(vs) ** 2


def predict(  # noqa: PLR0913 - the models and how they are tuned
    d: Data, folds: np.ndarray, models: list[str], rng: np.random.Generator, groups: int | None = 6, many: bool = False
) -> dict[str, np.ndarray]:
    """Return every model's held-out shares; `folds` gives the fold of each municipality."""
    k = sum(d[q].astype(float) for q in ("y", "y2") if q in d)
    n = d["n"].astype(float) * (2 if "y2" in d else 1)
    lo, noise = logits(d)
    x = np.c_[np.ones(len(k)), d["z"], d["X"]]
    out = {m: np.empty(len(k)) for m in models}
    warm: dict[str, np.ndarray | None] = {"e": None, "el": None}
    for g in np.unique(folds):
        te = folds == g
        tr = ~te
        if "a" in models:
            out["a"][te] = k[tr].sum() / n[tr].sum()
        b = glm2(d["z"][tr], k[tr], n[tr])
        out["b"][te] = expit(b[0] + b[1] * d["z"][te])
        if "c" in models or "cre" in models:
            coef, effect = reml(x, lo, noise, d["dep"], d["D"], tr, SIGMAS, TAUS)
            for m, extra in (("c", 0.0), ("cre", effect[d["dep"][te]])):
                if m in models:
                    out[m][te] = expit(x[te] @ coef + extra)
        if "d" in models:
            out["d"][te] = boosting(np.c_[d["X"], d["z"]], k, n, tr, folds, groups)[0][te]
        for m in ("e", "el"):
            if m in models:
                out[m][te], warm[m], _ = gaussian(d, k, n, tr, m == "el", warm[m], rng, many)
    return out


def errors(d: Data, pred: np.ndarray) -> np.ndarray:
    """Return each municipality's absolute error in points, the mean of the two periods if there are two."""
    return np.asarray(np.mean([100 * np.abs(pred - d[q] / d["n"]) for q in ("y", "y2") if q in d], axis=0))


def compare(
    d: Data, preds: dict[str, np.ndarray], rng: np.random.Generator, base: str = "b", by_place: bool = False
) -> dict[str, Any]:
    """Return per model its gain over the base with a 95% interval from resampled departments.

    With `by_place`, a fourth number is the lower end when single municipalities are resampled instead.
    """
    count = np.bincount(d["dep"], minlength=d["D"]).astype(float)
    w = rng.multinomial(d["D"], np.full(d["D"], 1 / d["D"]), RESAMPLES).astype(float)
    size = w @ count
    mine = errors(d, preds[base])
    rows = rng.integers(0, len(mine), (RESAMPLES, len(mine))) if by_place else None
    out: dict[str, Any] = {}
    for m, q in preds.items():
        if m == base:
            continue
        diff = mine - errors(d, q)
        boot = w @ np.bincount(d["dep"], diff, minlength=d["D"]) / size
        out[m] = [float(diff.mean()), float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))]
        if rows is not None:
            out[m].append(float(np.quantile(diff[rows].mean(1), 0.025)))
    return out | {"_mae_b": float(mine.mean())}


def passes(row: list[float], low: int = 1) -> bool:
    """Say whether a gain passes the study's rule: at least 0.5 points, with the lower end above 0."""
    return row[0] >= BAR and row[low] > 0
