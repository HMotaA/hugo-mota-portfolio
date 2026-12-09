# Brief B-014: the number of mixture types (exact-code brief: the rule is pre-registered)

## Goal
Create `src/gmm_types.py` exactly as written below. The tests in `tests/test_gmm_types.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_gmm_types.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/` or any file in `src/`.**

## Context
Part 3 groups municipalities into types with a Gaussian mixture. The approved design fixes how many types to
keep: fit k = 1..9, then take the smallest k from 2 to 8 whose BIC gain is small, whose bootstrap refits agree
(median adjusted Rand index at least 0.8) and whose smallest type is large enough. This file holds that rule and
its fixed seeds; another file (written later) applies it to the data.

## File: `src/gmm_types.py` (copy exactly; end the file with a newline)
```python
"""Number of Gaussian-mixture types by the plan's rule: BIC gain, bootstrap stability, minimum size (plan §6)."""

import numpy as np
from sklearn.metrics import adjusted_rand_score
from sklearn.mixture import GaussianMixture

SEED = 20261210
KS = list(range(1, 10))
CANDIDATES = list(range(2, 9))
N_INIT = 20
N_INIT_BOOT = 5
N_BOOT = 200
GAIN_SHARE = 0.1
ARI_MIN = 0.8


def child_seed(stream: int, index: int, count: int) -> int:
    """Integer seed: child `index` of `count` spawned from stream `stream` of SeedSequence(SEED)."""
    return int(np.random.SeedSequence(SEED).spawn(6)[stream].spawn(count)[index].generate_state(1)[0])


def fit_gmm(x: np.ndarray, k: int, seed: int, n_init: int) -> GaussianMixture:
    """Diagonal-covariance mixture (mclust VVI) with k components, k-means starts, fixed seed."""
    return GaussianMixture(n_components=k, covariance_type="diag", reg_covar=1e-6, max_iter=1000, tol=1e-6,
                           n_init=n_init, init_params="kmeans", random_state=seed).fit(x)


def bic_path(x: np.ndarray) -> dict[int, float]:
    """BIC (lower is better) for k = 1..9, each k with N_INIT starts and seed child k-1 of stream 0."""
    return {k: float(fit_gmm(x, k, child_seed(0, k - 1, len(KS)), N_INIT).bic(x)) for k in KS}


def stability(x: np.ndarray, k: int, labels: np.ndarray) -> float:
    """Median adjusted Rand index of N_BOOT refits on resampled rows (stream 1), each assigning all original rows."""
    aris = []
    for b in range(N_BOOT):
        seed = child_seed(1, b, N_BOOT)
        idx = np.random.default_rng(seed).integers(0, len(x), len(x))
        refit = fit_gmm(x[idx], k, seed, N_INIT_BOOT)
        aris.append(adjusted_rand_score(labels, refit.predict(x)))
    return float(np.median(aris))


def choose_k(bic: dict[int, float], ari: dict[int, float], min_size: dict[int, int], floor: int) -> dict:
    """Smallest candidate k passing (a) gain < 10% of the 1->2 gain, (b) median ARI >= 0.8, (c) size >= floor."""
    ref = bic[1] - bic[2]
    rows = []
    for k in CANDIDATES:
        gain = bic[k] - bic[k + 1]
        a = True if ref <= 0 else gain < GAIN_SHARE * ref
        rows.append({"k": k, "bic": bic[k], "ganancia": gain, "pasa_bic": bool(a), "ari_mediana": ari[k],
                     "pasa_ari": bool(ari[k] >= ARI_MIN), "tamano_min": min_size[k],
                     "pasa_tamano": bool(min_size[k] >= floor)})
    ok = [r["k"] for r in rows if r["pasa_bic"] and r["pasa_ari"] and r["pasa_tamano"]]
    return {"k": ok[0] if ok else 2, "estable": bool(ok), "filas": rows}
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.
- Do not run `python -m` on any module in `src/`; the judge runs the full data.

## Rules
- Only create `src/gmm_types.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_gmm_types.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
