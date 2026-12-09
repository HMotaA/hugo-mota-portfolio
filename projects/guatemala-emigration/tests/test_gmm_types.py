"""Acceptance tests for src/gmm_types.py (brief B-014): the plan's rule for the number of mixture types."""

import numpy as np
import pytest
from sklearn.metrics import adjusted_rand_score

from src import gmm_types as gt


def _blobs(seed: int, per: int = 50) -> tuple[np.ndarray, np.ndarray]:
    """Three well-separated groups in 4 dimensions with different spreads (diagonal covariance)."""
    rng = np.random.default_rng(seed)
    centres = np.array([[0, 0, 0, 0], [8, 8, 0, 0], [0, 8, 8, 8]], dtype=float)
    spreads = np.array([[0.5, 1, 0.5, 1], [1, 0.5, 1, 0.5], [0.7, 0.7, 0.7, 0.7]])
    x = np.vstack([c + s * rng.normal(size=(per, 4)) for c, s in zip(centres, spreads, strict=True)])
    return x, np.repeat([0, 1, 2], per)


def test_constants() -> None:
    """Seed, k ranges, starts, refits and thresholds from the design note."""
    assert gt.SEED == 20261210 and gt.KS == list(range(1, 10)) and gt.CANDIDATES == list(range(2, 9))
    assert (gt.N_INIT, gt.N_INIT_BOOT, gt.N_BOOT, gt.GAIN_SHARE, gt.ARI_MIN) == (20, 5, 200, 0.1, 0.8)


def test_child_seed() -> None:
    """Child `index` of `count` from stream `stream` of SeedSequence(20261210), as an int."""
    want = int(np.random.SeedSequence(20261210).spawn(6)[1].spawn(200)[7].generate_state(1)[0])
    assert gt.child_seed(1, 7, 200) == want and isinstance(gt.child_seed(0, 0, 9), int)
    assert gt.child_seed(0, 7, 200) != want


def test_fit_gmm_settings_and_recovery() -> None:
    """Diagonal covariance, k-means starts and fixed settings; recovers three clear groups."""
    x, truth = _blobs(1)
    m = gt.fit_gmm(x, 3, 11, 4)
    assert (m.covariance_type, m.reg_covar, m.max_iter, m.tol, m.n_init, m.init_params, m.random_state) == (
        "diag", 1e-6, 1000, 1e-6, 4, "kmeans", 11)
    assert m.covariances_.shape == (3, 4) and adjusted_rand_score(truth, m.predict(x)) == 1.0


def test_bic_path() -> None:
    """BIC for k = 1..9 with 20 starts and stream-0 seeds; lowest at the true k = 3."""
    x, _ = _blobs(2, 30)
    bic = gt.bic_path(x)
    assert list(bic) == list(range(1, 10))
    assert bic[2] == pytest.approx(gt.fit_gmm(x, 2, gt.child_seed(0, 1, 9), 20).bic(x))
    assert min(bic, key=bic.get) == 3


def test_stability_exact_and_meaning() -> None:
    """Median ARI of 200 stream-1 refits (5 starts each) that assign all original rows; 1.0 for clear groups."""
    rng = np.random.default_rng(3)
    x = rng.normal(size=(40, 2))
    lab = gt.fit_gmm(x, 2, 5, 20).predict(x)
    aris = []
    for b in range(200):
        s = gt.child_seed(1, b, 200)
        idx = np.random.default_rng(s).integers(0, 40, 40)
        aris.append(adjusted_rand_score(lab, gt.fit_gmm(x[idx], 2, s, 5).predict(x)))
    assert gt.stability(x, 2, lab) == pytest.approx(float(np.median(aris)))
    assert float(np.median(aris)) != pytest.approx(float(np.mean(aris)))
    xb, _ = _blobs(4, 30)
    assert gt.stability(xb, 3, gt.fit_gmm(xb, 3, 1, 5).predict(xb)) == 1.0


def test_choose_k_rule_and_edges() -> None:
    """Smallest k passing all three tests; strict BIC test, inclusive ARI and size; fallback and 1->2 edge case."""
    bic = {1: 1000.0, 2: 900.0, 3: 850.0, 4: 840.0, 5: 835.0, 6: 830.0, 7: 829.0, 8: 828.0, 9: 827.0}
    ari = dict.fromkeys(range(2, 9), 0.9)
    size = dict.fromkeys(range(2, 9), 20)
    r = gt.choose_k(bic, ari, size, 15)
    assert r["k"] == 4 and r["estable"]
    rows = {row["k"]: row for row in r["filas"]}
    assert list(rows) == list(range(2, 9))
    assert rows[3]["ganancia"] == 10.0 and not rows[3]["pasa_bic"] and rows[4]["pasa_bic"]
    assert set(rows[2]) == {"k", "bic", "ganancia", "pasa_bic", "ari_mediana", "pasa_ari", "tamano_min",
                            "pasa_tamano"}
    assert gt.choose_k(bic, ari | {4: 0.79}, size, 15)["k"] == 5
    assert gt.choose_k(bic, ari | {4: 0.8}, size | {4: 15}, 15)["k"] == 4
    assert gt.choose_k(bic, ari | {4: 0.8}, size | {4: 14}, 15)["k"] == 5
    none = gt.choose_k(bic, dict.fromkeys(range(2, 9), 0.5), size, 15)
    assert none == {"k": 2, "estable": False, "filas": none["filas"]}
    flat = gt.choose_k(bic | {2: 1000.0, 3: 1001.0}, ari, size, 15)
    assert flat["k"] == 2 and all(row["pasa_bic"] for row in flat["filas"])


def test_calls_use_the_fixed_seeds_and_starts(monkeypatch: pytest.MonkeyPatch) -> None:
    """bic_path uses 20 starts and stream-0 seeds; stability resamples with, and refits on, stream-1 seeds, 5 starts."""
    calls: list[tuple[int, int, int, int]] = []
    real = gt.fit_gmm

    def spy(x: np.ndarray, k: int, seed: int, n_init: int):
        calls.append((len(x), k, seed, n_init))
        return real(x, k, seed, 1)

    monkeypatch.setattr(gt, "fit_gmm", spy)
    monkeypatch.setattr(gt, "N_BOOT", 3)
    x, _ = _blobs(5, 10)
    gt.bic_path(x)
    assert calls == [(30, k, gt.child_seed(0, k - 1, 9), 20) for k in range(1, 10)]
    calls.clear()
    gt.stability(x, 2, np.zeros(30, dtype=int))
    assert calls == [(30, 2, gt.child_seed(1, b, 3), 5) for b in range(3)]
