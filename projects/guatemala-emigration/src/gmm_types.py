"""Number of Gaussian-mixture types by the plan's rule: BIC gain, bootstrap stability, minimum size (plan §6)."""

import warnings
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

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


@dataclass(frozen=True)
class Search:
    """A longer search for a new run: how many starts, and the least variance a type may have on any input."""

    starts: int
    min_variance: float


LONG_SEARCH = Search(starts=300, min_variance=0.001)  # docs/checks/fit-audit/README.md, proposed edit 10


class NoSoundFitError(ValueError):
    """No start of a search gave a fit whose variances all reach the floor."""


def child_seed(stream: int, index: int, count: int) -> int:
    """Integer seed: child `index` of `count` spawned from stream `stream` of SeedSequence(SEED)."""
    return int(np.random.SeedSequence(SEED).spawn(6)[stream].spawn(count)[index].generate_state(1)[0])


def fit_gmm(x: np.ndarray, k: int, seed: int, n_init: int) -> GaussianMixture:
    """Diagonal-covariance mixture (mclust VVI) with k components, k-means starts, fixed seed."""
    return GaussianMixture(n_components=k, covariance_type="diag", reg_covar=1e-6, max_iter=1000, tol=1e-6,
                           n_init=n_init, init_params="kmeans", random_state=seed).fit(x)


def search_gmm(x: np.ndarray, k: int, seed: int, search: Search) -> GaussianMixture:
    """Return the likeliest of many fits whose variances all reach the floor: half k-means starts, half random rows.

    Not what the published types used (fit_gmm). A type of near-identical rows has a likelihood without limit, so a
    fit with a variance under the floor is dropped, not mended; no fit left is an error.
    """
    best, top = None, -np.inf
    for i, child in enumerate(np.random.SeedSequence(seed).generate_state(search.starts)):
        init = ("kmeans", "random_from_data")[i % 2]
        fit = GaussianMixture(n_components=k, covariance_type="diag", reg_covar=1e-6, max_iter=1000, tol=1e-6,
                              init_params=init, random_state=int(child)).fit(x)
        likelihood = float(fit.score(x))
        if fit.covariances_.min() >= search.min_variance and likelihood > top:
            best, top = fit, likelihood
    if best is None:
        raise NoSoundFitError(f"none of the {search.starts} fits with {k} types has every variance at "
                              f"{search.min_variance} or more")
    return best


def bic_path(x: np.ndarray, search: Search | None = None) -> dict[int, float]:
    """BIC (lower is better) for k = 1..9, each k with N_INIT starts (or a search) and seed child k-1 of stream 0.

    A k for which the search finds no sound fit is NaN, with a warning that says why; the other ks keep their BIC.
    """
    seeds = {k: child_seed(0, k - 1, len(KS)) for k in KS}
    if not search:
        return {k: float(fit_gmm(x, k, s, N_INIT).bic(x)) for k, s in seeds.items()}
    out = {}
    for k, s in seeds.items():
        try:
            out[k] = float(search_gmm(x, k, s, search).bic(x))
        except NoSoundFitError as reason:
            warnings.warn(f"BIC missing: {reason}", RuntimeWarning, stacklevel=2)
            out[k] = np.nan
    return out


def stability(x: np.ndarray, k: int, labels: np.ndarray, search: Search | None = None) -> float:
    """Median adjusted Rand index of N_BOOT refits on resampled rows (stream 1), each assigning all original rows.

    A resample on which the search finds no sound fit counts as no agreement (0).
    """
    aris = []
    for b in range(N_BOOT):
        seed = child_seed(1, b, N_BOOT)
        idx = np.random.default_rng(seed).integers(0, len(x), len(x))
        try:
            refit = search_gmm(x[idx], k, seed, search) if search else fit_gmm(x[idx], k, seed, N_INIT_BOOT)
        except NoSoundFitError:
            aris.append(0.0)
            continue
        aris.append(adjusted_rand_score(labels, refit.predict(x)))
    return float(np.median(aris))


def missing_reason(bic: dict[int, float], k: int) -> str:
    """Return why k can't be judged: it, or the k whose BIC its gain needs, has no sound fit; empty when it can."""
    lost = [j for j in (k, k + 1) if np.isnan(bic[j])]
    return f"no sound fit with {lost[0]} types" if lost else ""


def reference_gain(bic: dict[int, float]) -> float:
    """Return the BIC gain from 1 to 2 types, which every other gain is compared with."""
    lost = [k for k in (1, 2) if np.isnan(bic[k])]
    if lost:
        raise ValueError(f"no sound fit with {lost[0]} types: the rule compares every gain with that from 1 to 2 types")
    return bic[1] - bic[2]


def with_blanks(measured: Mapping[int, float], bic: dict[int, float]) -> dict[int, float]:
    """Return the measure with NaN for each k without a fit; a k with a fit must bring its own value."""
    return {k: np.nan for k, value in bic.items() if np.isnan(value)} | dict(measured)


def add_reasons(rows: list[dict[str, Any]], why: dict[int, str]) -> list[dict[str, Any]]:
    """Return the rows with `motivo` when some k could not be judged, else as they are."""
    return [r | {"motivo": why[r["k"]]} for r in rows] if any(why.values()) else rows


def choose_k(bic: dict[int, float], ari: dict[int, float], min_size: dict[int, int], floor: int) -> dict[str, Any]:
    """Smallest candidate k passing (a) gain < 10% of the 1->2 gain, (b) median ARI >= 0.8, (c) size >= floor.

    A k without a sound fit (BIC NaN) can't be chosen, nor can the k before it, whose gain is unknown: not tested is
    not passed. Only then do the rows carry `motivo`, the reason. Without 1 or 2 types there is no rule.
    """
    ref = reference_gain(bic)
    why = {k: missing_reason(bic, k) for k in CANDIDATES}
    agree, sizes = with_blanks(ari, bic), with_blanks(min_size, bic)
    rows = []
    for k in CANDIDATES:
        gain = bic[k] - bic[k + 1]
        a = not why[k] and (ref <= 0 or gain < GAIN_SHARE * ref)
        rows.append({"k": k, "bic": bic[k], "ganancia": gain, "pasa_bic": bool(a), "ari_mediana": agree[k],
                     "pasa_ari": bool(agree[k] >= ARI_MIN), "tamano_min": sizes[k],
                     "pasa_tamano": bool(sizes[k] >= floor)})
    ok = [r["k"] for r in rows if r["pasa_bic"] and r["pasa_ari"] and r["pasa_tamano"]]
    return {"k": ok[0] if ok else 2, "estable": bool(ok), "filas": add_reasons(rows, why)}
