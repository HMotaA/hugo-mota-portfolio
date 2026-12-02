# Brief B-013e2: simulator checks 1-3

## Goal
Create **one new file**, `spike/src/checks/checks.py`, with exactly the code below: the pre-registered checks 1-3 of simulator-design.md §6 (structural bias, estimation coverage, honest labels).

Tests: `spike/tests/test_checks_checks.py` (already written). **Do not edit any test. Do not open or change any other file.** Don't `cd`: run every command from the current directory.

## The file `spike/src/checks/checks.py` (write it exactly)
```python
"""Simulator checks 1-3 (B-013e2), pre-registered in docs/spike/simulator-design.md section 6.

1. Structural: does A = R*S + (1-R)*B fit, with exact cells? Logit bias per type x offer.
2. Estimation: do the simulated contrasts get the sign right and do their 90% ranges cover the truth?
3. Labels: are "Robust" calls right (the truly best option, or within delta of it)?
"""

from itertools import combinations
from typing import Any

import numpy as np

from spike.src.simulator.cells import ACCEPT_KEYS
from spike.src.simulator.engine import (
    DECISIONS,
    DELTA,
    ROBUST,
    decision_values,
    regret_summary,
)

MAX_BIAS, MEAN_BIAS = 0.25, 0.10          # check 1 thresholds (logit)
SIGN_AGREE = 0.95                         # check 2: sign agreement among contrasts with |truth| >= delta
COVER_LO, COVER_HI = 0.80, 0.98           # check 2: 90% ranges cover the truth in 80-98% of contrasts
ROBUST_RIGHT, MIN_ROBUST = 0.90, 10       # check 3
Z90 = 1.645


def logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return np.log(p / (1 - p))


def structural_acceptance(R: np.ndarray, S: np.ndarray, B: np.ndarray) -> np.ndarray:
    """A from cells, for one set of cells: R (T, C, Tau), S (T, C, Tau, K, L, Rt), B (T, C)."""
    r = R[..., None, None, None]
    return r * S + (1 - r) * B[:, :, None, None, None, None]


def structural_check(exact: dict[str, np.ndarray]) -> dict[str, Any]:
    """Check 1. sigma_model is set so the 90% range covers the largest bias: max|bias| / 1.645."""
    bias = logit(structural_acceptance(exact["R"], exact["S"], exact["B"])) - logit(exact["truth"])
    mx, mean = float(np.abs(bias).max()), float(np.abs(bias).mean())
    return {"max_abs_bias": mx, "mean_abs_bias": mean, "n_cells": int(bias.size),
            "passed": mx <= MAX_BIAS and mean <= MEAN_BIAS, "sigma_model": mx / Z90,
            "bias": bias}


def contrasts(A: np.ndarray) -> dict[str, np.ndarray]:
    """Marginal contrasts per type: for each decision key, level a minus level b of A averaged over every other
    key. A has a leading (..., T) part then the ACCEPT_KEYS axes; returns {name: array (..., T)}."""
    lead = A.ndim - len(ACCEPT_KEYS)
    out = {}
    for i, key in enumerate(ACCEPT_KEYS):
        axis = lead + i
        others = tuple(a for a in range(lead, A.ndim) if a != axis)
        marg = A.mean(axis=others)                                       # (..., levels)
        for a, b in combinations(range(marg.shape[-1]), 2):
            out[f"{key}:{a}-{b}"] = marg[..., a] - marg[..., b]
    return out


def estimation_check(A_draws: np.ndarray, truth: np.ndarray, delta: float = DELTA) -> dict[str, Any]:
    """Check 2 on every type x contrast."""
    sim, true = contrasts(A_draws), contrasts(truth)
    agree, n_big, covered, n_all = 0, 0, 0, 0
    for name, t in true.items():
        d = sim[name]                                                   # (n, T)
        lo, hi = np.percentile(d, 5, axis=0), np.percentile(d, 95, axis=0)
        big = np.abs(t) >= delta
        agree += int((np.sign(d.mean(axis=0)) == np.sign(t))[big].sum())
        n_big += int(big.sum())
        covered += int(((lo <= t) & (t <= hi)).sum())
        n_all += t.size
    sign_rate = agree / n_big if n_big else float("nan")
    coverage = covered / n_all
    return {"sign_agreement": sign_rate, "n_contrasts_ge_delta": n_big, "coverage_90": coverage,
            "n_contrasts": n_all,
            "passed": bool(n_big and sign_rate >= SIGN_AGREE and COVER_LO <= coverage <= COVER_HI)}


def label_check(A_draws: np.ndarray, truth: np.ndarray, delta: float = DELTA) -> dict[str, Any]:
    """Check 3: the engine's labels against the exact best option, over type x decision calls."""
    calls = []
    for d in DECISIONS:
        exact = decision_values(truth[None], d)[0]                      # (T, options)
        for t, s in enumerate(regret_summary(decision_values(A_draws, d), delta)):
            right = bool(exact[t, s["best"]] >= exact[t].max() - delta - 1e-12)
            calls.append({"decision": d, "type": t, "label": s["label"], "right": right})
    by_label = {}
    for lab in ("Robust", "Leaning", "Depends on assumptions"):
        sel = [c["right"] for c in calls if c["label"] == lab]
        by_label[lab] = {"calls": len(sel), "right": sum(sel)}
    robust = by_label["Robust"]
    if robust["calls"] < MIN_ROBUST:
        status = "no evidence"
    else:
        status = "pass" if robust["right"] / robust["calls"] >= ROBUST_RIGHT else "fail"
    return {"status": status, "by_label": by_label, "calls": calls, "passed": status == "pass",
            "robust_threshold": ROBUST}
```

## Rules
- Use the write tool once per file listed above; don't rewrite other files.
- Run `.venv/bin/python -m pytest spike/tests/test_checks_checks.py -q`, `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy --warn-unused-ignores spike/src/checks`; all must pass.
- Reply with a one-line summary.
