"""Latent class analysis by EM on answer-pattern counts (design-part3 §3): no LCA package is installed."""

import warnings
from dataclasses import dataclass
from functools import partial
from typing import Any

import numpy as np

FLOOR = 1e-10
TOL = 1e-8
MAX_ITER = 2000


@dataclass(frozen=True)
class Stop:
    """Another stop rule for a new run: `steps` steps together gain under `gain` log-likelihood units."""

    steps: int
    gain: float
    max_iter: int

    def __post_init__(self) -> None:
        """Refuse a rule that every run meets at once, or that none can meet."""
        if self.steps < 1:
            raise ValueError(f"steps must be at least 1, got {self.steps}")
        if not self.gain > 0:
            raise ValueError(f"gain must be above 0, got {self.gain}")
        if self.max_iter <= self.steps:
            raise ValueError(f"max_iter must be above steps, got {self.max_iter} and {self.steps}")


LONG_STOP = Stop(steps=200, gain=0.001, max_iter=20_000)  # docs/checks/fit-audit/README.md, proposed edit 10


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


def finished(path: list[float], stop: Stop | None) -> bool:
    """Return whether the log-likelihoods so far meet the stop rule: the published one-step rule, or the given one."""
    if stop:
        return len(path) > stop.steps and path[-1] - path[-1 - stop.steps] < stop.gain
    return len(path) > 1 and abs(path[-1] - path[-2]) < TOL * abs(path[-2])


def em(
    x: np.ndarray, counts: np.ndarray, pi: np.ndarray, theta: list[np.ndarray], stop: Stop | None = None
) -> dict[str, Any]:
    """Run EM from a start until the relative log-likelihood change is below TOL or MAX_ITER; floor at FLOOR.

    `stop` replaces both limits. `converged` is False when the run stopped at its iteration limit.
    """
    path = []
    converged = False
    for _ in range(stop.max_iter if stop else MAX_ITER):
        lj = log_joint(x, pi, theta)
        top = lj.max(axis=1, keepdims=True)
        lse = top[:, 0] + np.log(np.exp(lj - top).sum(axis=1))
        path.append(float(counts @ lse))
        if finished(path, stop):
            converged = True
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
    return {"ll": path[-1], "pi": pi, "theta": theta, "path": path, "converged": converged}


def fit(  # noqa: PLR0913 - one run's inputs, passed explicitly
    x: np.ndarray,
    counts: np.ndarray,
    levels: list[int],
    k: int,
    rng: np.random.Generator,
    starts: int,
    stop: Stop | None = None,
) -> dict[str, Any]:
    """Best of `starts` EM runs (highest final log-likelihood; the first wins a tie), starts drawn in order from rng.

    Warns when the run it returns stopped at its iteration limit: its log-likelihood was still rising. `stop` is
    another stop rule for a new run; the published fits used none.
    """
    run = partial(em, stop=stop) if stop else em
    best = None
    for _ in range(starts):
        res = run(x, counts, *start(levels, k, rng))
        if best is None or res["ll"] > best["ll"]:
            best = res
    if best is None:
        raise ValueError("starts must be at least 1")
    if not best["converged"]:
        warnings.warn(
            f"LCA with {k} classes: the best of {starts} EM runs stopped at {len(best['path'])} iterations",
            RuntimeWarning,
            stacklevel=2,
        )
    return best


def posterior(x: np.ndarray, pi: np.ndarray, theta: list[np.ndarray]) -> np.ndarray:
    """P x k class probabilities of each pattern."""
    lj = log_joint(x, pi, theta)
    p = np.exp(lj - lj.max(axis=1, keepdims=True))
    probs: np.ndarray = p / p.sum(axis=1, keepdims=True)
    return probs


def bic(ll: float, k: int, levels: list[int], n: float) -> float:
    """-2 ll + p ln n, p = (k - 1) + k * sum(L_j - 1); n is the number of households."""
    value: float = -2 * ll + ((k - 1) + k * sum(n_l - 1 for n_l in levels)) * np.log(n)
    return value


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
