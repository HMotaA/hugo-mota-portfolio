"""Fast fitter for the study's models: binomial, random department intercept and municipality effect, Laplace REML.

The same criterion as mgcv `gam(..., method = "REML")` in src/glmm.R and cluster-intervals/slopes.R, with the
municipality and department effects eliminated block by block, so one fit takes milliseconds. `run.py check` compares it
with mgcv. Rows must be sorted by department; `start` holds the first row of each department and the row count.
"""

import numpy as np
from numba import njit

LOW, HIGH = -7.0, 2.5  # bounds of the log standard deviations
STEP = 1e-3  # finite-difference step on the log standard deviations


@njit(cache=True)
def mode(x, z, start, y, n, theta, eta):
    """Penalised IRLS at fixed log SDs (municipality, department, slope); returns criterion, coefs, covariance, eta."""
    m, p = x.shape
    q = len(theta) - 1
    tau2 = np.exp(2 * theta[0])
    prec = np.exp(-2 * theta[1:])
    beta, cov, w = np.zeros(p), np.zeros((p, p)), np.zeros(m)
    crit, ok = -1e300, False
    for _ in range(100):
        xx, xr, logdet = np.zeros((p, p)), np.zeros(p), 0.0
        work, wt = np.zeros(m), np.zeros(m)
        for i in range(m):
            mu = 1 / (1 + np.exp(-eta[i]))
            w[i] = max(n[i] * mu * (1 - mu), 1e-10)
            work[i] = eta[i] + (y[i] - n[i] * mu) / w[i]
            wt[i] = 1 / (1 / w[i] + tau2)
            logdet += np.log1p(w[i] * tau2)
        blocks = []
        for g in range(len(start) - 1):
            a, b = start[g], start[g + 1]
            d = np.ones((b - a, q))
            if q == 2:
                d[:, 1] = z[a:b]
            wd = d * wt[a:b].reshape(-1, 1)
            cc = wd.T @ d + np.diag(prec)
            ci = np.linalg.inv(cc)
            dx, dr = wd.T @ x[a:b], wd.T @ work[a:b]
            wx = x[a:b] * wt[a:b].reshape(-1, 1)
            xx += wx.T @ x[a:b] - dx.T @ ci @ dx
            xr += wx.T @ work[a:b] - dx.T @ (ci @ dr)
            det = cc[0, 0] if q == 1 else cc[0, 0] * cc[1, 1] - cc[0, 1] * cc[1, 0]
            logdet += np.log(det)
            blocks.append((ci, dx, dr))
        cov = np.linalg.inv(xx)
        beta = cov @ xr
        logdet += np.linalg.slogdet(xx)[1] - (len(start) - 1) * np.sum(np.log(prec))
        new, pen = np.zeros(m), 0.0
        for g in range(len(start) - 1):
            a, b = start[g], start[g + 1]
            ci, dx, dr = blocks[g]
            u = ci @ (dr - dx @ beta)
            pen += np.sum(prec * u * u)
            for i in range(a, b):
                f = np.dot(x[i], beta) + u[0]
                if q == 2:
                    f += z[i] * u[1]
                v = tau2 * wt[i] * (work[i] - f)
                pen += v * v / tau2
                new[i] = f + v
        change = np.max(np.abs(new - eta))
        eta = new if change < 5 else eta + (new - eta) * 5 / change
        if change < 1e-9:
            ok = True
            loglik = 0.0
            for i in range(m):
                loglik += y[i] * eta[i] - n[i] * np.logaddexp(0.0, eta[i])
            crit = loglik - pen / 2 - logdet / 2
            break
    return crit, beta, cov, eta, ok


@njit(cache=True)
def fit(x, z, start, y, n, theta):
    """Maximise the Laplace REML over the log SDs; returns coefs, covariance (mgcv's Vp), log SDs, eta, converged."""
    k = len(theta)
    p0 = np.sum(y) / np.sum(n)
    eta = np.log((y + 10 * p0) / (n - y + 10 * (1 - p0)))
    theta = theta.copy()
    crit, beta, cov, eta, ok = mode(x, z, start, y, n, theta, eta)
    done = False
    for _ in range(60):
        up, down, hess, grad = np.zeros(k), np.zeros(k), np.zeros((k, k)), np.zeros(k)
        for i in range(k):
            t = theta.copy()
            t[i] += STEP
            up[i] = mode(x, z, start, y, n, t, eta)[0]
            t[i] -= 2 * STEP
            down[i] = mode(x, z, start, y, n, t, eta)[0]
            grad[i] = (up[i] - down[i]) / (2 * STEP)
            hess[i, i] = (up[i] + down[i] - 2 * crit) / STEP**2
        for i in range(k):
            for j in range(i):
                t = theta.copy()
                t[i] += STEP
                t[j] += STEP
                both = mode(x, z, start, y, n, t, eta)[0]
                hess[i, j] = hess[j, i] = (both - up[i] - up[j] + crit) / STEP**2
        free = np.ones(k, dtype=np.bool_)
        for i in range(k):
            if (theta[i] <= LOW and grad[i] < 0) or (theta[i] >= HIGH and grad[i] > 0):
                free[i] = False
        if np.max(np.abs(grad * free)) < 1e-4:
            done = True
            break
        val, vec = np.linalg.eigh(-hess)
        step = vec @ ((vec.T @ (grad * free)) / np.maximum(np.abs(val), 1e-3)) * free
        step *= min(1.0, 1.5 / np.max(np.abs(step)))
        better = False
        for _ in range(12):
            t = np.minimum(np.maximum(theta + step, LOW), HIGH)
            out = mode(x, z, start, y, n, t, eta)
            if out[4] and out[0] > crit:
                gain = out[0] - crit
                theta, (crit, beta, cov, eta, ok), better = t, out, True
                break
            step /= 2
        if not better or gain < 1e-9:
            done = bool(np.max(np.abs(grad * free)) < 1e-2)
            break
    return beta, cov, theta, eta, ok and done


@njit(cache=True)
def cr2(x, start, y, n, theta, eta, c):
    """CR2 standard error of coefficient c, clustered by department, on the working linear model at convergence.

    Whitened by the working covariance (sampling, municipality and department parts); Bell-McCaffrey adjustment and
    Satterthwaite degrees of freedom under that working covariance.
    """
    m, p = x.shape
    mu = 1 / (1 + np.exp(-eta))
    w = n * mu * (1 - mu)
    work = eta + (y - n * mu) / w
    xs, rs = np.zeros((m, p)), np.zeros(m)
    for g in range(len(start) - 1):
        a, b = start[g], start[g + 1]
        v = np.diag(1 / w[a:b] + np.exp(2 * theta[0])) + np.exp(2 * theta[1])
        low = np.linalg.cholesky(v)
        xs[a:b] = np.linalg.solve(low, x[a:b])
        rs[a:b] = np.linalg.solve(low, work[a:b])
    val, vec = np.linalg.eigh(xs.T @ xs)
    root = (vec / np.sqrt(val)) @ vec.T
    hat = xs @ root
    e = rs - hat @ (hat.T @ rs)
    total, size = 0.0, np.zeros(len(start) - 1)
    h = np.zeros((len(start) - 1, p))
    for g in range(len(start) - 1):
        a, b = start[g], start[g + 1]
        lam, ev = np.linalg.eigh(hat[a:b].T @ hat[a:b])
        f = np.zeros(p)
        for j in range(p):
            if lam[j] > 1e-10:
                f[j] = ((1 / np.sqrt(1 - lam[j]) if 1 - lam[j] > 1e-8 else 0.0) - 1) / lam[j]
        base = hat[a:b] @ root[:, c]
        s = base + hat[a:b] @ (ev @ (f * (ev.T @ (hat[a:b].T @ base))))
        total += np.dot(s, e[a:b]) ** 2
        size[g] = np.dot(s, s)
        h[g] = hat[a:b].T @ s
    gram = np.diag(size) - h @ h.T
    return np.sqrt(total), np.trace(gram) ** 2 / np.sum(gram * gram)
