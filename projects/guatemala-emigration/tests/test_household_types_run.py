"""Acceptance tests for src/household_types_run.py (brief B-024): the step 3.4 run and its aggregate outputs."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.cluster import AgglomerativeClustering

from src import gmm_types as gt
from src import household_types as ht
from src import household_types_run as run
from src import lca

ROOT = Path(__file__).resolve().parents[1]
# k = 2: class 0 is mostly urban, class 1 mostly rural, every other answer uniform
FIT = {"pi": np.array([0.5, 0.5]), "ll": 0.0,
       "theta": [np.array([[0.9, 0.1], [0.1, 0.9]])] + [np.full((2, n), 1 / n) for n in ht.LEVELS[1:]]}
FIT_SWAP = {"pi": FIT["pi"], "ll": 0.0, "theta": [FIT["theta"][0][::-1]] + FIT["theta"][1:]}
# k = 2 split on identity instead (Maya vs not), for the runs beside the main one
FIT_ID = {"pi": FIT["pi"], "ll": 0.0, "theta": [np.full((2, 2), 0.5), np.array([[0.4, 0.4, 0.1, 0.1],
                                                                                [0.1, 0.1, 0.4, 0.4]])]
          + [np.full((2, n), 1 / n) for n in ht.LEVELS[2:]]}


def _df() -> pd.DataFrame:
    """Rows in a development (1) and a test department (2), both versions, one size-0 row, one unlisted row."""
    base = {"ident": 3, "size_b": "3-4", "kids_b": "0", "old_b": "0", "school": 2, "upper": 0, "unlisted": 0}
    rows = [
        {**base, "version": "2008", "muni_2002": 101, "dep": 1, "area": 1, "any08": 1, "upper": 1, "hogares": 10},
        {**base, "version": "2008", "muni_2002": 101, "dep": 1, "area": 1, "any08": 0, "hogares": 30, "school": 3},
        {**base, "version": "2008", "muni_2002": 102, "dep": 1, "area": 2, "any08": 0, "hogares": 20, "unlisted": 1,
         "upper": 1},
        {**base, "version": "2008", "muni_2002": 102, "dep": 1, "area": 2, "any08": 1, "hogares": 5, "size_b": "0"},
        {**base, "version": "2008", "muni_2002": 201, "dep": 2, "area": 2, "any08": 1, "upper": 1, "hogares": 8,
         "school": 9},
        {**base, "version": "2018", "muni_2002": 101, "dep": 1, "area": 1, "any08": 1, "upper": 1, "hogares": 10,
         "size_b": "7+"},
        {**base, "version": "2018", "muni_2002": 101, "dep": 1, "area": 2, "any08": 0, "hogares": 45, "ident": 1},
        {**base, "version": "2018", "muni_2002": 201, "dep": 2, "area": 2, "any08": 1, "upper": 1, "hogares": 8},
        {**base, "version": "2008", "muni_2002": 101, "dep": 1, "area": 1, "any08": 0, "hogares": 15, "ident": 1},
    ]
    return pd.DataFrame(rows)


def test_types_of() -> None:
    """Modal class of each pattern, numbered by urban share: the urban class is type 1 whatever its raw label."""
    counts = np.ones(192)
    urban = ht.X[:, 0] == 0
    assert (run.types_of(FIT, counts, 2) == np.where(urban, 1, 2)).all()
    assert (run.types_of(FIT_SWAP, counts, 2) == np.where(urban, 1, 2)).all()


def test_frame_for() -> None:
    """Version, size band '0' dropped, samples by department, emigrant counts weighted by households."""
    types = np.where(ht.X[:, 0] == 0, 1, 2)
    f = run.frame_for(_df(), "principal", "2008", types, {2}, False)
    assert list(f.columns) == ["corrida", "tipo", "muestra", "muni_2002", "hogares", "any08", "upper"]
    assert f.values.tolist() == [["principal", 1, "desarrollo", 101, 55, 10, 10],
                                 ["principal", 2, "desarrollo", 102, 20, 0, 20],
                                 ["principal", 2, "prueba", 201, 8, 8, 8]]
    u = run.frame_for(_df(), "sin_no_listados", "2008", types, {2}, True)
    assert u["hogares"].tolist() == [55, 8]
    r = run.frame_for(_df(), "sin_reconstruccion", "2018", types, {2}, False)
    assert r["hogares"].tolist() == [10, 45, 8] and r["corrida"].unique().tolist() == ["sin_reconstruccion"]


def test_profiles() -> None:
    """Shares of each indicator level within a type, for every level, in CODES order."""
    counts = np.zeros(192)
    counts[0] = 30
    counts[ht.pattern_index(pd.DataFrame({"area": [1], "ident": [4], "size_b": ["7+"], "kids_b": ["3+"],
                                          "old_b": ["1+"]}))] = 10
    counts[191] = 60
    types = np.where(ht.X[:, 0] == 0, 1, 2)
    p = run.profiles(counts, types, 2)
    assert len(p) == 2 * sum(ht.LEVELS)
    t1 = p[p["tipo"] == 1].set_index(["indicador", "valor"])["cuota"]
    assert t1[("area", "1")] == 1.0 and t1[("ident", "1")] == pytest.approx(0.75) and t1[("ident", "4")] == 0.25
    assert t1[("old_b", "1+")] == pytest.approx(0.25) and t1[("size_b", "5-6")] == 0
    assert p[p["tipo"] == 2]["hogares"].unique().tolist() == [60]
    assert p["valor"].tolist()[:6] == ["1", "2", "1", "2", "3", "4"]


def test_schooling() -> None:
    """Development households of 2008 only, size '0' dropped; every code column present, rows sum to 1."""
    types = np.where(ht.X[:, 0] == 0, 1, 2)
    s = run.schooling(_df(), types, {1})
    assert list(s.columns) == ["tipo", "escolaridad_1", "escolaridad_2", "escolaridad_3", "escolaridad_9"]
    assert np.allclose(s.to_numpy(float), [[1, 0.0, 25 / 55, 30 / 55, 0.0], [2, 0.0, 1.0, 0.0, 0.0]], atol=1e-12)


def test_agglomerative_ari() -> None:
    """Average-linkage Hamming clusters of the observed patterns only, compared with weights."""
    rng = np.random.default_rng(4)
    counts = np.where(rng.random(192) < 0.4, 0, rng.integers(1, 50, 192)).astype(float)
    labels = (ht.X[:, 1] >= 2).astype(int)
    seen = counts > 0
    onehot = np.hstack([np.eye(n)[ht.X[seen, j]] for j, n in enumerate(ht.LEVELS)])
    other = AgglomerativeClustering(n_clusters=3, metric="hamming", linkage="average").fit_predict(onehot)
    want = lca.weighted_ari(labels[seen], other, counts[seen].astype(int))
    assert run.agglomerative_ari(counts, labels, 3) == pytest.approx(want)


def test_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Three runs, both rule tables, publicable flag, 192 patterns without counts, the summary."""
    calls = []

    def fake_select(counts: np.ndarray) -> dict:
        calls.append(("select", counts.sum()))
        rows = [{"k": 2, "pasa_bic": True}]
        return {"fits": {2: FIT if len(calls) == 1 else FIT_ID}, "choice": {"k": 2, "estable": True, "filas": rows}}

    def fake_fit(x: np.ndarray, counts: np.ndarray, levels: list[int], k: int, rng: np.random.Generator,
                 starts: int) -> dict:
        calls.append(("fit", counts.sum(), k, starts, rng.random()))
        return FIT_ID

    monkeypatch.setattr(ht, "select", fake_select)
    monkeypatch.setattr(lca, "fit", fake_fit)
    monkeypatch.setattr(ht, "N_SHARE", 20)
    src = tmp_path / "p.csv"
    _df().to_csv(src, index=False)
    test_json = tmp_path / "t.json"
    test_json.write_text(json.dumps({"test_departments": ["El Progreso"]}), encoding="utf-8")
    out = tmp_path / "out"
    assert run.main([str(src), str(test_json), str(out)]) == 0
    rng = np.random.default_rng(gt.child_seed(3, 1, len(gt.KS)))
    assert calls == [("select", 75.0), ("select", 55.0), ("fit", 55.0, 2, gt.N_INIT, rng.random())]
    sh = pd.read_csv(out / "cuotas.csv")
    assert sorted(sh["corrida"].unique()) == ["principal", "sin_no_listados", "sin_reconstruccion"]
    assert "publicable" in sh and not sh["publicable"].any()
    pat = pd.read_csv(out / "patrones.csv", dtype=str)
    assert len(pat) == 192 and list(pat.columns) == [*ht.INDICATORS, "tipo", "prob_tipo"]
    assert "hogares" not in pat
    assert (pat["tipo"].astype(int) == np.where(ht.X[:, 0] == 0, 1, 2)).all()
    for name in ("seleccion_k.csv", "seleccion_k_sin_reconstruccion.csv", "perfiles.csv", "escolaridad.csv"):
        assert (out / name).exists()
    summary = json.loads((out / "resumen.json").read_text(encoding="utf-8"))
    assert summary == json.loads(capsys.readouterr().out)
    assert set(summary) == {"k", "estable", "k_sin_reconstruccion", "estable_sin_reconstruccion",
                            "hogares_desarrollo", "ari_sin_no_listados", "ari_sin_reconstruccion",
                            "ari_aglomerativo"}
    assert (summary["k"], summary["hogares_desarrollo"]) == (2, 75)
    df = _df()
    main_t = run.types_of(FIT, ht.pattern_counts(df, "2008", {1}, False), 2)
    c18, cu = ht.pattern_counts(df, "2018", {1}, False), ht.pattern_counts(df, "2008", {1}, True)
    t18, tu = run.types_of(FIT_ID, c18, 2), run.types_of(FIT_ID, cu, 2)
    c08 = ht.pattern_counts(df, "2008", {1}, False)
    assert summary["ari_sin_reconstruccion"] == pytest.approx(lca.weighted_ari(main_t - 1, t18 - 1, c08.astype(int)))
    assert summary["ari_sin_no_listados"] == pytest.approx(lca.weighted_ari(main_t - 1, tu - 1, cu.astype(int)))
    assert not (main_t == t18).all()
    dev = sh[sh["muestra"] == "desarrollo"].groupby("corrida")["hogares"].sum().to_dict()
    assert dev == {"principal": 75, "sin_no_listados": 55, "sin_reconstruccion": 55}
    assert summary["ari_sin_no_listados"] < 0.5
    r18 = sh[(sh["corrida"] == "sin_reconstruccion") & (sh["muestra"] == "desarrollo")]
    assert r18.set_index("tipo")["hogares"].to_dict() == {int(t18[ht.pattern_index(df.iloc[[5]])][0]): 10,
                                                          int(t18[ht.pattern_index(df.iloc[[6]])][0]): 45}
