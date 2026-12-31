"""The simulated world of the design check: where a dataset comes from and what its signal is worth. No real outcome."""

import json
import os
from pathlib import Path
from typing import Any

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_name, "1")
import numpy as np
from scipy.linalg import eigh
from scipy.special import expit

HERE = Path(__file__).resolve().parent
SEED = 20261230
N_CONDITIONS = 11
DRAWS = np.random.default_rng(99).standard_normal((3, 400_000))  # common draws behind every "true gain"
SECOND_INDEX = np.random.default_rng(98).standard_normal(400_000)
World = dict[str, Any]


def settings() -> World:
    """Return the calibration (calibrate.py wrote it) with its matrices as arrays."""
    c: World = json.loads((HERE / "settings.json").read_text(encoding="utf-8"))
    return c | {k: np.array(c[k]) for k in ("between", "within", "with_earlier")}


def spread(c: World) -> float:
    """Return the variance between places that earlier emigration leaves unexplained, on the log-odds scale."""
    return float(c["sd_dep"] ** 2 + c["sd_muni"] ** 2)


def size_variance(c: World) -> float:
    """Return the part of that variance that goes with the size of a municipality."""
    return float((c["size_slope"] * c["sd_log_n"]) ** 2)


def true_gain(c: World, signal: float, form: str = "linear") -> float:
    """Return the gain in points of someone who knows the coefficients and the conditions over one who knows only z."""
    base = c["mu"] + c["slope"] * DRAWS[0]
    root = np.sqrt(signal)
    f = {"linear": root * DRAWS[1], "step": root * np.sign(DRAWS[1]), "product": root * DRAWS[1] * SECOND_INDEX}[form]
    p = expit(base + f + np.sqrt(max(spread(c) - signal, 0)) * DRAWS[2])
    return 100 * float((np.abs(p - expit(base)) - np.abs(p - expit(base + f))).mean())


def signal_for(c: World, gain: float, form: str = "linear") -> float:
    """Return the signal's variance that is worth `gain` points, by bisection."""
    if gain == 0:
        return 0.0
    lo, hi = 0.0, spread(c) - size_variance(c)
    if true_gain(c, hi, form) < gain:
        raise ValueError(f"a gain of {gain} points cannot be reached with the form '{form}'")
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if true_gain(c, mid, form) < gain else (lo, mid)
    return (lo + hi) / 2


def index_weights(rng: np.random.Generator, between: np.ndarray, within: np.ndarray, ratio: float) -> np.ndarray:
    """Draw weights of the conditions whose index has the given ratio of between to within variance (within = 1)."""
    lam, vectors = eigh(between, within)
    g = rng.standard_normal(len(lam))
    x = np.log(np.maximum(lam, 1e-6))
    x = (x - x.mean()) / x.std()

    def tilt(t: float) -> tuple[float, np.ndarray]:
        w = np.exp(t * x - (t * x).max())
        q = (g * w) ** 2
        return (q * lam).sum() / q.sum(), g * w

    lo, hi = -60.0, 60.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if tilt(mid)[0] < ratio else (lo, mid)
    b = vectors @ tilt((lo + hi) / 2)[1]
    return np.asarray(b / np.sqrt(b @ within @ b))


def shaped(rng: np.random.Generator, c: World, e: np.ndarray, ratio: float, form: str) -> np.ndarray:
    """Return the signal of each municipality with variance 1, in the form asked."""
    b = index_weights(rng, c["between"], c["within"], ratio)
    f = e @ b / np.sqrt(1 + ratio)
    if form == "step":
        return np.sign(f)
    if form == "product":
        both = c["between"] + c["within"]
        b2 = index_weights(rng, c["between"], c["within"], ratio)
        b2 = b2 - b * (b2 @ both @ b) / (b @ both @ b)
        return np.asarray(f * (e @ b2 / np.sqrt(b2 @ both @ b2)))
    return np.asarray(f)


def make(  # noqa: PLR0913 - one dataset, every assumption that a cell may change
    rng: np.random.Generator, c: World, signal: float, departments: int = 18, times: int = 1, ratio_mult: float = 1.0,
    share_mult: float = 1.0, tail: int | None = None, form: str = "linear", noise_off: float = 0.0,
    persistence: float | None = None, z_muni: float | None = None, vary: float = 0.0, alike: float = 0.0,
) -> dict[str, Any]:  # fmt: skip
    """Return one dataset. `persistence` adds a second period; `z_muni` makes the baseline known by municipality.

    `vary` is the SD between departments of each condition's weight: that part of the outcome belongs to the department
    and is taken out of the unexplained spread, as far as that goes. `alike` is the share of the conditions and of the
    unexplained spread that groups of about 5 neighbours in a department have in common.
    """
    sizes, d_n = np.array(c["sizes"]), departments
    m = rng.permutation(sizes) if d_n == len(sizes) else rng.choice(sizes, d_n)
    dep = np.repeat(np.arange(d_n), m * times)
    n_m = len(dep)
    share = min(c["sd_dep"] ** 2 / spread(c) * share_mult, 0.95)
    var_dep, var_muni = share * spread(c), (1 - share) * spread(c)
    z = rng.standard_normal(d_n)[dep]
    if z_muni:
        z = np.sqrt(1 - z_muni) * z + np.sqrt(z_muni) * rng.standard_normal(n_m)
    root_b = np.linalg.cholesky(c["between"] + 1e-9 * np.eye(N_CONDITIONS))
    root_w = np.linalg.cholesky(c["within"])
    xb = rng.standard_normal((d_n, N_CONDITIONS)) @ root_b.T
    xw = rng.standard_normal((n_m, N_CONDITIONS)) @ root_w.T
    near = np.cumsum((np.arange(n_m) - np.searchsorted(dep, dep)) % 5 == 0) - 1  # groups of 5 within departments
    if alike:
        shared = rng.standard_normal((near.max() + 1, N_CONDITIONS)) @ root_w.T
        xw = np.sqrt(1 - alike) * xw + np.sqrt(alike) * shared[near]
    e = xb[dep] + xw
    room = var_muni - size_variance(c)
    ratio = var_dep / room * ratio_mult
    sig_dep, sig_muni = signal * ratio / (1 + ratio), signal / (1 + ratio)
    if sig_dep > var_dep + 1e-9 or sig_muni > room + 1e-9:
        raise ValueError("the signal is larger than the spread it has to explain")
    f = np.sqrt(signal) * shaped(rng, c, e, ratio, form)
    log_n = rng.standard_normal(n_m) * c["sd_log_n"]
    n = np.maximum(np.round(np.exp(c["mean_log_n"] + log_n)), 100).astype(np.int64)

    def departments_draw() -> np.ndarray:
        if tail:
            return rng.standard_t(tail, d_n) / np.sqrt(tail / (tail - 2))
        return rng.standard_normal(d_n)

    left_dep, left_muni = max(var_dep - sig_dep, 0), max(room - sig_muni - noise_off, 0)
    u, v = departments_draw(), rng.standard_normal(n_m)
    if alike:
        v = np.sqrt(1 - alike) * v + np.sqrt(alike) * rng.standard_normal(near.max() + 1)[near]
    parts = [z[:, None] * c["with_earlier"] + xb[dep], xw]
    size = [np.trace(c["between"]) + c["with_earlier"] @ c["with_earlier"], np.trace(c["within"])]
    own = [min(vary**2 * q, left) for q, left in zip(size, (left_dep, left_muni), strict=True)]
    sd_u, sd_v = np.sqrt(left_dep - own[0]), np.sqrt(left_muni - own[1])

    def local(weights: np.ndarray) -> np.ndarray:
        return sum(np.sqrt(o / q) * (x * weights[dep]).sum(1) for o, q, x in zip(own, size, parts, strict=True))

    weights = rng.standard_normal((d_n, N_CONDITIONS)) if vary else np.zeros((d_n, N_CONDITIONS))
    base = c["mu"] + c["slope"] * z
    known = base + f + c["size_slope"] * log_n
    y = rng.binomial(n, expit(known + local(weights) + sd_u * u[dep] + sd_v * v))
    out = {"dep": dep, "D": d_n, "z": z, "X": z[:, None] * c["with_earlier"] + e, "n": n, "y": y}
    out |= {"known_z": expit(base), "known_all": expit(base + f)}
    if persistence is not None:
        new = np.sqrt(1 - persistence**2)
        u2, v2 = persistence * u + new * departments_draw(), persistence * v + new * rng.standard_normal(n_m)
        if vary:
            weights = persistence * weights + new * rng.standard_normal(weights.shape)
        out["y2"] = rng.binomial(n, expit(known + local(weights) + sd_u * u2[dep] + sd_v * v2))
    return out
