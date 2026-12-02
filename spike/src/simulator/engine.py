"""Decision A scenario engine (B-013c): 200 futures per persona type, regret and labels.

A_t(o) = R_t(c, tau) * S_t(c, tau, k, l, r) + (1 - R_t(c, tau)) * B_t(c): the open rate times the
yes-rate once opened, plus the call-back route for unopened messages. Every cell is drawn from its
Beta posterior once per scenario; R is shared by every content option. Model uncertainty and thin
data add noise on the logit scale.
"""

from typing import Any

import numpy as np
import pandas as pd

from spike.src.simulator.cells import ACCEPT_KEYS, CALLBACK_KEYS, OPEN_KEYS

N_SCENARIOS = 200
SEED = 20251130
DELTA = 0.01                    # minimum meaningful difference: 1 percentage point
THIN_N = 100                    # a cell with fewer weighted messages is "thin"
THIN_FLOOR_SD = 0.5 / 1.645     # +-0.5 on the logit scale as a 90% range
ROBUST = 0.8
LEANING = 0.5
DECISIONS = ["channel", "timing", "clarity", "lock_in_months"]


def posterior_arrays(tables: dict[str, pd.DataFrame]) -> dict[str, Any]:
    """Reshape cell tables into typed arrays indexed by (type, *key_levels)."""
    levels = {k: sorted(tables["accept"][k].unique().tolist()) for k in ACCEPT_KEYS}
    n_types = int(tables["accept"]["type"].max()) + 1
    out: dict[str, Any] = {"levels": levels, "n_types": n_types}
    for name, table, keys in [
        ("R", tables["open"], OPEN_KEYS),
        ("B", tables["callback"], CALLBACK_KEYS),
        ("S", tables["accept"], ACCEPT_KEYS)]:
        shape = (n_types, *[len(levels[k]) for k in keys])
        ordered = table.sort_values(["type", *keys])
        if len(ordered) != int(np.prod(shape)):
            raise ValueError(f"{name} missing cells")
        out[name] = {c: ordered[c].to_numpy(dtype=float).reshape(shape) for c in
                     ["alpha", "beta", "n_w"]}
    return out


def draw_cells(cell: dict[str, np.ndarray], rng: np.random.Generator,
               n: int, sigma_model: float) -> np.ndarray:
    """Draw cells from Beta posteriors with logit-scale noise."""
    p = rng.beta(cell["alpha"], cell["beta"], size=(n, *cell["alpha"].shape))
    z = rng.standard_normal(size=p.shape)
    sd = np.where(cell["n_w"] < THIN_N, max(sigma_model, THIN_FLOOR_SD), sigma_model)
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return 1 / (1 + np.exp(-(np.log(p / (1 - p)) + sd * z)))


def acceptance(R: np.ndarray, S: np.ndarray, B: np.ndarray) -> np.ndarray:
    """A = R * S + (1 - R) * B for every offer: open rate, yes-rate once opened,
   call-back yes-rate. Shapes: R (n, T, C, Tau), B (n, T, C), S (n, T, C, Tau, K, L, Rt)."""
    r = R[..., None, None, None]
    b = B[:, :, :, None, None, None, None]
    return r * S + (1 - r) * b


def decision_values(A: np.ndarray, decision: str) -> np.ndarray:
    """Collapse A to (n_scenarios, n_types, options) for one decision."""
    axis = 2 + ACCEPT_KEYS.index(decision)
    axes_to_collapse = [a for a in range(2, A.ndim) if a != axis]
    result = np.max(A, axis=tuple(axes_to_collapse), keepdims=True)
    return np.squeeze(result, axis=tuple(axes_to_collapse))


def regret_summary(values: np.ndarray, delta: float = DELTA) -> list[dict[str, Any]]:
    """For each type, compute regret metrics and a robustness label."""
    summaries: list[dict[str, Any]] = []
    for t in range(values.shape[1]):
        v = values[:, t, :]  # scenarios x options
        mean = v.mean(axis=0)
        best = int(np.argmax(mean))
        top = v.max(axis=1)
        within = (top[:, None] - v) <= delta + 1e-12
        p_within = float(within[:, best].mean())
        if p_within >= ROBUST:
            label = "Robust"
        elif p_within >= LEANING:
            label = "Leaning"
        else:
            label = "Depends on assumptions"
        equivalent = [o for o in range(v.shape[1]) if o != best and
                      float(within[:, o].mean()) >= ROBUST]
        summaries.append({
            "best": best,
            "mean": mean.tolist(),
            "expected_regret": float((top - v[:, best]).mean()),
            "p_within": p_within,
            "label": label,
            "equivalent": equivalent})
    return summaries


def run(tables: dict[str, pd.DataFrame], n: int = N_SCENARIOS,
        seed: int = SEED, sigma_model: float = 0.0, delta: float = DELTA) -> dict[str, Any]:
    """Draw scenarios, compute acceptance for all offers, summarise decisions."""
    post = posterior_arrays(tables)
    rng = np.random.default_rng(seed)
    R = draw_cells(post["R"], rng, n, sigma_model)
    B = draw_cells(post["B"], rng, n, sigma_model)
    S = draw_cells(post["S"], rng, n, sigma_model)
    A = acceptance(R, S, B)
    result: dict[str, Any] = {
        "n_scenarios": n, "seed": seed, "sigma_model": sigma_model,
        "delta": delta, "levels": post["levels"], "decisions": {}}
    for d in DECISIONS:
        summaries = regret_summary(decision_values(A, d), delta)
        for s in summaries:
            s["best_option"] = post["levels"][d][s["best"]]
            s["equivalent_options"] = [post["levels"][d][o] for o in
                                       s["equivalent"]]
        result["decisions"][d] = summaries
    return result
