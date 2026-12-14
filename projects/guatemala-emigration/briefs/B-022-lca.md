# Brief B-022: latent class analysis by EM (exact-code brief)

## Goal
Create `src/lca.py` exactly as written below. The tests in `tests/test_lca.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_lca.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/` or any other file in `src/`.**

## Context
Households are grouped into types by latent class analysis: each type has its own probabilities of each answer
(area, identity, household size, ...). No LCA package is installed, so this module fits it by EM on the counts of
each answer pattern. It also gives the BIC for choosing the number of types and an adjusted Rand index weighted by
household counts, for checking how stable the types are.

## File: `src/lca.py` (copy exactly; end the file with a newline)
```python
"""Latent class analysis by EM on answer-pattern counts (design-part3 §3): no LCA package is installed."""

import numpy as np

FLOOR = 1e-10
TOL = 1e-8
MAX_ITER = 2000


def start(levels: list[int], k: int, rng: np.random.Generator) -> tuple[np.ndarray, list[np.ndarray]]:
    """Random start: class sizes from Dirichlet(1), then for each indicator in order a k x L Dirichlet(1) draw."""
    pi = rng.dirichlet(np.ones(k))
    theta = [rng.dirichlet(np.ones(n), size=k) for n in levels]
    return pi, theta


def log_joint(x: np.ndarray, pi: np.ndarray, theta: list[np.ndarray]) -> np.ndarray:
    """P x k matrix of log pi_c + sum_j log theta_j[c, x_pj] for patterns x (P x J integer codes)."""
    out = np.tile(np.log(pi), (len(x), 1))
    for j, t in enumerate(theta):
        out += np.log(t[:, x[:, j]]).T
    return out


def em(x: np.ndarray, counts: np.ndarray, pi: np.ndarray, theta: list[np.ndarray]) -> dict:
    """Run EM from a start until the relative log-likelihood change is below TOL or MAX_ITER; floor at FLOOR."""
    path = []
    for _ in range(MAX_ITER):
        lj = log_joint(x, pi, theta)
        top = lj.max(axis=1, keepdims=True)
        lse = top[:, 0] + np.log(np.exp(lj - top).sum(axis=1))
        path.append(float(counts @ lse))
        if len(path) > 1 and abs(path[-1] - path[-2]) < TOL * abs(path[-2]):
            break
        w = counts[:, None] * np.exp(lj - lse[:, None])
        pi = np.maximum(w.sum(axis=0) / counts.sum(), FLOOR)
        pi = pi / pi.sum()
        new = []
        for j, t in enumerate(theta):
            m = np.zeros_like(t)
            for level in range(t.shape[1]):
                m[:, level] = w[x[:, j] == level].sum(axis=0)
            m = np.maximum(m / np.maximum(w.sum(axis=0), FLOOR)[:, None], FLOOR)
            new.append(m / m.sum(axis=1, keepdims=True))
        theta = new
    return {"ll": path[-1], "pi": pi, "theta": theta, "path": path}


def fit(x: np.ndarray, counts: np.ndarray, levels: list[int], k: int, rng: np.random.Generator, starts: int) -> dict:
    """Best of `starts` EM runs (highest final log-likelihood; the first wins a tie), starts drawn in order from rng."""
    best = None
    for _ in range(starts):
        res = em(x, counts, *start(levels, k, rng))
        if best is None or res["ll"] > best["ll"]:
            best = res
    return best


def posterior(x: np.ndarray, pi: np.ndarray, theta: list[np.ndarray]) -> np.ndarray:
    """P x k class probabilities of each pattern."""
    lj = log_joint(x, pi, theta)
    p = np.exp(lj - lj.max(axis=1, keepdims=True))
    return p / p.sum(axis=1, keepdims=True)


def bic(ll: float, k: int, levels: list[int], n: float) -> float:
    """-2 ll + p ln n, p = (k - 1) + k * sum(L_j - 1); n is the number of households."""
    return -2 * ll + ((k - 1) + k * sum(n_l - 1 for n_l in levels)) * np.log(n)


def weighted_ari(a: np.ndarray, b: np.ndarray, w: np.ndarray) -> float:
    """Compute the adjusted Rand index over households: labels a and b, each pattern counted w times (integers)."""
    table = np.zeros((a.max() + 1, b.max() + 1))
    np.add.at(table, (a, b), w)
    n = w.sum()
    r, c = table.sum(axis=1), table.sum(axis=0)
    idx = (table * (table - 1) / 2).sum()
    rows, cols = (r * (r - 1) / 2).sum(), (c * (c - 1) / 2).sum()
    expected = rows * cols / (n * (n - 1) / 2)
    top = (rows + cols) / 2
    return float(1.0 if top == expected else (idx - expected) / (top - expected))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/lca.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_lca.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
