"""Acceptance tests for src/gmm_types.py (brief B-014): the plan's rule for the number of mixture types."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import adjusted_rand_score

from src import gmm_types as gt
from src import part4_data as p4
from src.themes import load_config
from src.types_muni import INPUTS

ROOT = Path(__file__).resolve().parents[1]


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


def test_more_starts_reach_the_answer_the_published_starts_miss() -> None:
    """The published two types: 20 k-means starts give -3,495.3; the fit audit's better answer needs random rows."""
    data = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    geo = pd.read_csv(ROOT / "data/derived/geo_2002.csv")
    everyone = pd.Series(True, index=data.index)
    f = p4.municipal_inputs(data, geo, load_config(ROOT / "config/themes.json"), everyone)[INPUTS].to_numpy(float)
    x = (f - f.mean(axis=0)) / f.std(axis=0)
    seed = gt.child_seed(0, 1, len(gt.KS))
    published = gt.fit_gmm(x, 2, seed, gt.N_INIT)
    assert published.score(x) * len(x) == pytest.approx(-3495.3, abs=0.05)
    found = gt.search_gmm(x, 2, seed, gt.LONG_SEARCH)
    assert found.score(x) * len(x) >= -3484.05
    assert found.covariances_.min() >= gt.LONG_SEARCH.min_variance
    again = gt.search_gmm(x, 2, seed, gt.LONG_SEARCH)
    assert np.array_equal(found.means_, again.means_)


def test_a_variance_floor_refuses_a_type_of_identical_rows() -> None:
    """Six equal rows make a type of variance 0, whose likelihood has no limit: the published fit takes it."""
    rng = np.random.default_rng(3)
    x = np.vstack([rng.normal(-3, 1, (60, 2)), rng.normal(3, 1, (60, 2)), np.full((6, 2), 0.5)])
    assert gt.fit_gmm(x, 3, 1, gt.N_INIT).covariances_.min() < 2e-6
    kept = gt.search_gmm(x, 3, 1, gt.Search(starts=40, min_variance=0.001))
    assert kept.covariances_.min() >= 0.001
    assert gt.search_gmm(x, 3, 1, gt.Search(starts=40, min_variance=0.0)).covariances_.min() < 2e-6
    with pytest.raises(ValueError, match="none of the 40 fits with 3 types has every variance at 50 or more"):
        gt.search_gmm(x, 3, 1, gt.Search(starts=40, min_variance=50))


def test_the_search_is_an_option_and_the_published_fit_the_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a search nothing calls it; with one, every k and every refit uses it, with the published seeds."""
    assert (gt.LONG_SEARCH.starts, gt.LONG_SEARCH.min_variance) == (300, 0.001)
    calls: list[tuple[int, int, gt.Search]] = []
    real = gt.fit_gmm

    def spy(x: np.ndarray, k: int, seed: int, search: gt.Search):
        calls.append((k, seed, search))
        return real(x, k, seed, 1)

    monkeypatch.setattr(gt, "search_gmm", spy)
    monkeypatch.setattr(gt, "N_BOOT", 3)
    x, _ = _blobs(5, 10)
    labels = np.zeros(30, dtype=int)
    gt.bic_path(x)
    gt.stability(x, 2, labels)
    assert calls == []
    few = gt.Search(starts=2, min_variance=0.0)
    gt.bic_path(x, few)
    gt.stability(x, 2, labels, few)
    want = [(k, gt.child_seed(0, k - 1, 9), few) for k in range(1, 10)]
    assert calls == want + [(2, gt.child_seed(1, b, 3), few) for b in range(3)]


def _inputs_2002() -> np.ndarray:
    """Return the 11 published inputs of the 266 development municipalities, standardised."""
    data = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    geo = pd.read_csv(ROOT / "data/derived/geo_2002.csv")
    everyone = pd.Series(True, index=data.index)
    f = p4.municipal_inputs(data, geo, load_config(ROOT / "config/themes.json"), everyone)[INPUTS].to_numpy(float)
    x: np.ndarray = (f - f.mean(axis=0)) / f.std(axis=0)
    return x


def test_the_long_path_on_the_real_inputs_keeps_the_sound_ks_and_names_the_others() -> None:
    """With 8 and 9 types no fit clears the variance floor; the error used to lose the other seven as well."""
    x = _inputs_2002()
    with pytest.warns(RuntimeWarning, match="none of the 300 fits with 8 types") as told:
        bic = gt.bic_path(x, gt.LONG_SEARCH)
    assert len(told) == 2
    assert list(bic) == gt.KS
    assert [k for k in gt.KS if np.isnan(bic[k])] == [8, 9]
    assert bic[2] < gt.fit_gmm(x, 2, gt.child_seed(0, 1, 9), gt.N_INIT).bic(x) - 20
    known = [k for k in gt.CANDIDATES if k != 8]
    r = gt.choose_k(bic, dict.fromkeys(known, 0.5), dict.fromkeys(known, 20), 15)
    assert (r["k"], r["estable"]) == (2, False)
    why = {f["k"]: f["motivo"] for f in r["filas"]}
    assert why == dict.fromkeys(range(2, 7), "") | {7: "no sound fit with 8 types", 8: "no sound fit with 8 types"}


def test_choose_k_never_picks_a_k_it_could_not_test() -> None:
    """A missing fit can't pass, nor can the k before it, whose gain is unknown; the rest are judged as before."""
    bic = {1: 1000.0, 2: 800.0, 3: 700.0, 4: 690.0, 5: 689.0, 6: 688.0, 7: 687.0, 8: 686.0, 9: 685.0}
    ks = range(2, 9)
    ari, size = dict.fromkeys(ks, 0.9), dict.fromkeys(ks, 30)
    whole = gt.choose_k(bic, ari, size, 15)
    assert whole["k"] == 3
    assert all("motivo" not in row for row in whole["filas"])
    lost = gt.choose_k(bic | {4: np.nan}, {k: v for k, v in ari.items() if k != 4}, size, 15)
    assert lost["k"] == 5
    rows = {row["k"]: row for row in lost["filas"]}
    assert (rows[3]["pasa_bic"], rows[4]["pasa_bic"], rows[4]["pasa_ari"]) == (False, False, False)
    assert np.isnan(rows[3]["ganancia"])
    assert np.isnan(rows[4]["ari_mediana"])
    assert rows[5] == whole["filas"][3] | {"motivo": ""}
    with pytest.raises(KeyError, match="5"):  # only a missing fit excuses a missing stability
        gt.choose_k(bic | {4: np.nan}, {k: v for k, v in ari.items() if k != 5}, size, 15)
    for k in (1, 2):
        with pytest.raises(ValueError, match=f"no sound fit with {k} types: the rule compares every gain with"):
            gt.choose_k(bic | {k: np.nan}, ari, size, 15)


def test_a_resample_without_a_sound_fit_counts_as_no_agreement(monkeypatch: pytest.MonkeyPatch) -> None:
    """One such resample must not lose the stability of a k; it counts 0, never left out in the k's favour."""
    x, _ = _blobs(5, 10)
    labels = gt.fit_gmm(x, 3, 1, 4).predict(x)
    outcomes = iter([True, False, False])

    def spy(rows: np.ndarray, k: int, seed: int, _search: gt.Search):
        if not next(outcomes):
            raise gt.NoSoundFitError("none")
        return gt.fit_gmm(x, k, seed, 4)

    monkeypatch.setattr(gt, "search_gmm", spy)
    monkeypatch.setattr(gt, "N_BOOT", 3)
    assert gt.stability(x, 3, labels, gt.LONG_SEARCH) == 0.0


def test_half_of_the_starts_are_k_means_and_half_random_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    inits: list[str] = []
    real = gt.GaussianMixture

    def spy(**settings: object):
        inits.append(str(settings["init_params"]))
        return real(**settings)

    monkeypatch.setattr(gt, "GaussianMixture", spy)
    x, _ = _blobs(5, 10)
    gt.search_gmm(x, 2, 1, gt.Search(starts=6, min_variance=0.0))
    assert inits == ["kmeans", "random_from_data"] * 3
