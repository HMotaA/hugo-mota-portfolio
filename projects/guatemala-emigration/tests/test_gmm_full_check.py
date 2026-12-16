"""Tests for src/gmm_full_check.py (B-051): full-covariance check of the municipality types. Synthetic data only."""

import json

import numpy as np
import pandas as pd
import pytest

from src import gmm_full_check as gf
from src import gmm_types as gt
from src import predict_base as pb
from src import types_muni as tm


def blobs(n: int = 60, seed: int = 0) -> np.ndarray:
    """Two well-separated correlated groups in 3 dimensions."""
    rng = np.random.default_rng(seed)
    cov = np.array([[1.0, 0.8, 0.0], [0.8, 1.0, 0.0], [0.0, 0.0, 1.0]])
    a = rng.multivariate_normal([0, 0, 0], cov, n)
    b = rng.multivariate_normal([6, 6, 6], cov, n)
    return np.vstack([a, b])


def test_fit_full_is_full_and_seeded():
    """The full form, k components, and the same answer for the same seed."""
    x = blobs()
    m1, m2 = gf.fit_full(x, 2, 7, 3), gf.fit_full(x, 2, 7, 3)
    assert m1.covariance_type == "full" and m1.n_components == 2 and m1.covariances_.shape == (2, 3, 3)
    assert m1.reg_covar == 1e-6 and m1.init_params == "kmeans" and m1.n_init == 3
    assert np.array_equal(m1.predict(x), m2.predict(x)) and m1.bic(x) == m2.bic(x)


def test_bic_table_uses_the_main_seeds(monkeypatch):
    """One row per k with both forms' BIC, each from gt.child_seed(0, k-1, len(gt.KS)) and gt.N_INIT starts."""
    monkeypatch.setattr(gt, "KS", [1, 2, 3])
    monkeypatch.setattr(gt, "N_INIT", 2)
    x = blobs()
    t = gf.bic_table(x)
    assert list(t.columns) == ["k", "bic_diag", "bic_full"] and t["k"].tolist() == [1, 2, 3]
    seed = gt.child_seed(0, 1, 3)
    assert t.loc[1, "bic_diag"] == pytest.approx(gt.fit_gmm(x, 2, seed, 2).bic(x))
    assert t.loc[1, "bic_full"] == pytest.approx(gf.fit_full(x, 2, seed, 2).bic(x))
    assert t.loc[1, "bic_full"] < t.loc[1, "bic_diag"]


def test_match_by_largest_overlap_and_ties():
    """Each full label maps to its most frequent diagonal label; a tie goes to the smaller diagonal label."""
    diag = np.array([1, 1, 1, 2, 2, 2, 1, 2])
    full = np.array([5, 5, 5, 3, 3, 3, 7, 7])
    assert gf.match(diag, full) == {3: 2, 5: 1, 7: 1}


def frame(types: np.ndarray, rates: dict[int, float]) -> pd.DataFrame:
    """Municipality rows whose emigration share depends on the given type."""
    n = np.full(len(types), 1000)
    y = np.array([round(rates[int(t)] * 1000) for t in types])
    return pd.DataFrame({"muni_2002": range(101, 101 + len(types)), "departamento": 1, pb.EARLIER: 5.0,
                         "y": y, "n": n})


DIAG = np.array([1] * 30 + [2] * 30)


def test_verdict_held_when_labels_swap():
    """Same split with swapped label numbers: ARI 1, the high-share type matches diagonal type 2, held."""
    full = np.where(DIAG == 1, 2, 1)
    v = gf.verdict(DIAG, full, frame(DIAG, {1: 0.03, 2: 0.08}))
    assert v["ari_k2"] == pytest.approx(1.0)
    assert v["emparejamiento"] == {"1": 2, "2": 1}
    assert v["tipo_mayor_cuota"] == 1 and v["lectura"] == "se mantiene"
    assert [round(c["cuota_2018"], 3) for c in v["cuotas"]] == [0.08, 0.03]
    assert all("muestra" not in c and {"ic_inf", "ic_sup", "municipios"} <= set(c) for c in v["cuotas"])
    json.dumps(v)


def test_verdict_changes_when_ari_is_low():
    """A split unrelated to the diagonal one fails the ARI bar."""
    full = np.array([1, 2] * 30)
    v = gf.verdict(DIAG, full, frame(DIAG, {1: 0.03, 2: 0.08}))
    assert v["ari_k2"] < 0.8 and v["lectura"] == "cambia"


def test_verdict_changes_when_the_high_share_type_moves():
    """Same split, but the type matching diagonal type 1 has the higher share: changed."""
    v = gf.verdict(DIAG, DIAG.copy(), frame(DIAG, {1: 0.09, 2: 0.04}))
    assert v["ari_k2"] == pytest.approx(1.0) and v["tipo_mayor_cuota"] == 1 and v["lectura"] == "cambia"


def test_verdict_ari_bar_is_inclusive(monkeypatch):
    """An ARI exactly at gt.ARI_MIN holds."""
    monkeypatch.setattr(gf, "adjusted_rand_score", lambda a, b: gt.ARI_MIN)
    v = gf.verdict(DIAG, DIAG.copy(), frame(DIAG, {1: 0.03, 2: 0.08}))
    assert v["lectura"] == "se mantiene"


def test_main_with_synthetic_frames(tmp_path, monkeypatch, capsys):
    """The CLI standardises the development frame, compares with the development assignment and writes both files."""
    monkeypatch.setattr(gt, "KS", [1, 2, 3])
    monkeypatch.setattr(gt, "N_INIT", 2)
    rng = np.random.default_rng(1)
    k = len(tm.INPUTS)
    x = np.vstack([rng.normal(0, 1, (30, k)), rng.normal(4, 1, (30, k))])
    tr = pd.DataFrame(x, columns=tm.INPUTS).assign(muni_2002=range(101, 161), departamento=1, y=[30] * 30 + [80] * 30,
                                                   n=1000, **{pb.EARLIER: 5.0})
    te = tr.head(5).assign(muni_2002=range(901, 906))
    monkeypatch.setattr(gf, "test_frames", lambda *a: (tr, te))
    monkeypatch.setattr(gf, "load_config", lambda p: {})
    (tmp_path / "d.csv").write_text("x\n1\n")
    (tmp_path / "t.json").write_text(json.dumps({"test_departments": []}))
    assign = pd.DataFrame({"muni_2002": list(range(160, 100, -1)) + [901], "departamento": 1,
                           "muestra": ["desarrollo"] * 60 + ["prueba"], "tipo": [2] * 30 + [1] * 30 + [1]})
    assign.to_csv(tmp_path / "a.csv", index=False)
    out = tmp_path / "out"
    argv = [str(tmp_path / "d.csv"), str(tmp_path / "d.csv"), "themes.json", str(tmp_path / "t.json"),
            str(tmp_path / "a.csv"), str(out)]
    assert gf.main(argv) == 0
    t = pd.read_csv(out / "full_cov.csv")
    assert t["k"].tolist() == [1, 2, 3]
    s = json.loads((out / "full_cov_resumen.json").read_text())
    assert s["ari_k2"] == pytest.approx(1.0) and s["lectura"] == "se mantiene"
    assert s["k_mejor_full"] == int(t.loc[t["bic_full"].idxmin(), "k"])
    c = pd.read_csv(out / "full_cov_cuotas.csv")
    assert list(c.columns) == ["tipo", "municipios", "emig_previa_media", "cuota_2018", "ic_inf", "ic_sup"]
    assert c.to_dict("records") == pytest.approx(s["cuotas"])
    assert c["tipo"].tolist() == [1, 2] and set(s["emparejamiento"]) == {"1", "2"}
    printed = json.loads(capsys.readouterr().out)
    assert printed == {"ari_k2": 1.0, "k_mejor_full": s["k_mejor_full"], "lectura": "se mantiene"}


def test_main_refuses_wrong_argument_count():
    """The CLI refuses a wrong argument count."""
    with pytest.raises(ValueError):
        gf.main(["a"])
