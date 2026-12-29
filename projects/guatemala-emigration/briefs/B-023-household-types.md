# Brief B-023: household types by latent class analysis (exact-code brief)

## Goal
Create `src/household_types.py` exactly as written below. The tests in `tests/test_household_types.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_household_types.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses these, already written:
  - `src/lca.py`: `fit(x, counts, levels, k, rng, starts) -> dict` (keys `ll`, `pi`, `theta`), `posterior(x, pi,
    theta)`, `bic(ll, k, levels, n)`, `weighted_ari(a, b, w)`.
  - `src/gmm_types.py`: `child_seed(stream, index, count)`, `choose_k(bic, ari, min_size, floor)`, and the constants
    `KS`, `CANDIDATES`, `N_INIT`, `N_INIT_BOOT`, `N_BOOT`.

## Context
Households are described by five answers measured in 2008 (area, identity and language, size, children, older
adults), 192 possible patterns. This module counts households per pattern, fits latent class models for 1 to 9
types, applies the plan's rule for the number of types (BIC gain, bootstrap stability, at least 1,000 households per
type), numbers the types by urban share, and computes each type's share of households with an emigrant, with
intervals from resampled municipalities.

## File: `src/household_types.py` (copy exactly; end the file with a newline)
```python
"""Household types (design-part3 §3): latent class analysis on the 2008 answer patterns, plan §6's rule for k."""

import itertools

import numpy as np
import pandas as pd

from src import gmm_types as gt
from src import lca

INDICATORS = ["area", "ident", "size_b", "kids_b", "old_b"]
CODES = {"area": [1, 2], "ident": [1, 2, 3, 4], "size_b": ["1-2", "3-4", "5-6", "7+"], "kids_b": ["0", "1-2", "3+"],
         "old_b": ["0", "1+"]}
LEVELS = [len(CODES[c]) for c in INDICATORS]
X = np.array(list(itertools.product(*[range(n) for n in LEVELS])))
MIN_HOUSEHOLDS = 1000
N_SHARE = 2000


def pattern_index(df: pd.DataFrame) -> np.ndarray:
    """Row of X for each row of df (its five indicators coded by their position in CODES)."""
    codes = [df[c].map({v: i for i, v in enumerate(CODES[c])}).to_numpy() for c in INDICATORS]
    return np.ravel_multi_index(codes, LEVELS)


def pattern_counts(df: pd.DataFrame, version: str, depts: set[int], drop_unlisted: bool) -> np.ndarray:
    """Households per row of X: rows of `version` in `depts`, size band not '0', optionally only unlisted == 0."""
    keep = (df["version"] == version) & df["dep"].isin(depts) & (df["size_b"] != "0")
    if drop_unlisted:
        keep &= df["unlisted"] == 0
    g = df[keep]
    return np.bincount(pattern_index(g), weights=g["hogares"].to_numpy(), minlength=len(X)).astype(float)


def stability(counts: np.ndarray, k: int, labels: np.ndarray) -> float:
    """Median household-weighted ARI of N_BOOT refits; refit b draws a multinomial resample, then N_INIT_BOOT starts."""
    n = int(counts.sum())
    aris = []
    for b in range(gt.N_BOOT):
        rng = np.random.default_rng(gt.child_seed(4, b, gt.N_BOOT))
        boot = rng.multinomial(n, counts / n).astype(float)
        res = lca.fit(X, boot, LEVELS, k, rng, gt.N_INIT_BOOT)
        new = lca.posterior(X, res["pi"], res["theta"]).argmax(axis=1)
        aris.append(lca.weighted_ari(labels, new, counts.astype(int)))
    return float(np.median(aris))


def select(counts: np.ndarray) -> dict:
    """Fits for k = 1..9 (seed child k-1 of stream 3, N_INIT starts) and the plan's choice of k (floor 1,000)."""
    fits = {k: lca.fit(X, counts, LEVELS, k, np.random.default_rng(gt.child_seed(3, k - 1, len(gt.KS))), gt.N_INIT)
            for k in gt.KS}
    bic = {k: lca.bic(fits[k]["ll"], k, LEVELS, counts.sum()) for k in gt.KS}
    ari, sizes = {}, {}
    for k in gt.CANDIDATES:
        labels = lca.posterior(X, fits[k]["pi"], fits[k]["theta"]).argmax(axis=1)
        sizes[k] = int(np.bincount(labels, weights=counts, minlength=k).min())
        ari[k] = stability(counts, k, labels)
    return {"fits": fits, "choice": gt.choose_k(bic, ari, sizes, MIN_HOUSEHOLDS)}


def numbering(labels: np.ndarray, counts: np.ndarray, k: int) -> dict[int, int]:
    """Map raw classes to types 1..k by descending household-weighted urban share; empty classes last; ties by label."""
    urban = X[:, 0] == 0
    share = {}
    for c in range(k):
        n = counts[labels == c].sum()
        share[c] = counts[(labels == c) & urban].sum() / n if n > 0 else -1.0
    order = sorted(share, key=lambda c: (-share[c], c))
    return {c: i + 1 for i, c in enumerate(order)}


def shares(frame: pd.DataFrame) -> pd.DataFrame:
    """Per (run, type, sample): households, lower and upper shares, 95% intervals over municipality resamples.

    Seed: child i of stream 5, i = position of the group in sorted order; N_SHARE resamples each.
    """
    groups = sorted(frame.groupby(["corrida", "tipo", "muestra"]).groups)
    rows = []
    for i, (run, t, s) in enumerate(groups):
        g = frame[(frame["corrida"] == run) & (frame["tipo"] == t) & (frame["muestra"] == s)]
        n, lo_y, up_y = (g[c].to_numpy() for c in ("hogares", "any08", "upper"))
        rng = np.random.default_rng(gt.child_seed(5, i, len(groups)))
        boot = np.empty((N_SHARE, 2))
        for b in range(N_SHARE):
            idx = rng.integers(0, len(g), len(g))
            boot[b] = lo_y[idx].sum() / n[idx].sum(), up_y[idx].sum() / n[idx].sum()
        q = np.quantile(boot, [0.025, 0.975], axis=0)
        rows.append({"corrida": run, "tipo": int(t), "muestra": s, "municipios": len(g), "hogares": int(n.sum()),
                     "cuota": lo_y.sum() / n.sum(), "ic_inf": q[0, 0], "ic_sup": q[1, 0],
                     "cuota_sup": up_y.sum() / n.sum(), "ic_sup_inf": q[0, 1], "ic_sup_sup": q[1, 1]})
    return pd.DataFrame(rows)
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/household_types.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_household_types.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
