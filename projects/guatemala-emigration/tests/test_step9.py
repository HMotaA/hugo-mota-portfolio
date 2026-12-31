"""Acceptance tests for src/step9.py (brief B-013): opening the test departments once (docs/rule-step9.md)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import predict_base as pb
from src import step9 as s9
from src.compare import MODELS
from src.themes import load_config

ROOT = Path(__file__).resolve().parents[1]


def _dev() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Load the development dataset, the 2002 geography and the theme config (development rows only)."""
    return (pd.read_csv(ROOT / "data/derived/dataset_dev.csv"), pd.read_csv(ROOT / "data/derived/geo_2002.csv"),
            load_config(ROOT / "config/themes.json"))


def _pred() -> pd.DataFrame:
    """Hand-made test predictions: 2 departments of 3 municipalities; (b) off by 2 points, (c) by 0.5, others by 1."""
    n = np.full(6, 10000)
    y = np.array([300, 400, 500, 200, 600, 350])
    rows = []
    for m in MODELS:
        off = {"b": 0.02, "c": 0.005, "d": -0.01}.get(m, 0.01)
        p = y / n + off
        rows.append(pd.DataFrame({"pred": p, "lo": p - 0.03, "hi": p + 0.03, "modelo": m,
                                  "departamento": [2, 2, 2, 15, 15, 15], "muni_2002": [201, 202, 203, 1501, 1502,
                                                                                       1503], "y": y, "n": n}))
    return pd.concat(rows, ignore_index=True)


def test_constants_and_seed() -> None:
    """Threshold 0.5 points; GP seed from stream 5 of SeedSequence(20261208), used nowhere else."""
    assert (s9.THRESHOLD, s9.STREAM, s9.HELD) == (0.5, 5, 0)
    want = int(np.random.SeedSequence(20261208).spawn(6)[5].generate_state(1)[0])
    assert s9.gp_seed() == want
    assert s9.gp_seed() != int(np.random.SeedSequence(20261208).spawn(4)[3].generate_state(1)[0])


def test_combine_sorts_and_refuses() -> None:
    """Development and test rows joined and sorted by municipality; overlaps and misplaced rows refused."""
    dev = pd.DataFrame({"muni_2002": [301, 101], "departamento": [3, 1], "v": [1.0, 2.0]})
    test = pd.DataFrame({"muni_2002": [201], "departamento": [2], "v": [3.0]})
    out = s9.combine(dev, test, {2})
    assert out["muni_2002"].tolist() == [101, 201, 301] and out.index.tolist() == [0, 1, 2]
    assert out["v"].tolist() == [2.0, 3.0, 1.0]
    with pytest.raises(ValueError):
        s9.combine(dev, test, {2, 3})
    with pytest.raises(ValueError):
        s9.combine(dev, test.assign(departamento=4), {2})
    with pytest.raises(ValueError):
        s9.combine(dev, test.assign(muni_2002=101), {2})
    with pytest.raises(ValueError):
        s9.combine(dev, test.rename(columns={"v": "w"}), {2})


def test_test_frames_equal_one_fold_for_one_department() -> None:
    """With one 'test' department, the frames equal fold_frames for that department exactly."""
    data, geo, config = _dev()
    tr, te = s9.test_frames(data, geo, config, {13})
    tr0, te0 = pb.fold_frames(data, geo, config, 13)
    pd.testing.assert_frame_equal(tr, tr0)
    pd.testing.assert_frame_equal(te, te0)


def test_test_frames_pool_several_departments() -> None:
    """Several held-out departments: indices fitted on the rest only; original department codes restored."""
    data, geo, config = _dev()
    tr, te = s9.test_frames(data, geo, config, {9, 13})
    assert set(tr["departamento"]) == set(data["departamento"]) - {9, 13}
    assert sorted(te["departamento"].unique().tolist()) == [9, 13]
    held = data[data["departamento"].isin([9, 13])].sort_values("muni_2002")
    assert te["muni_2002"].tolist() == held["muni_2002"].tolist()
    assert te["y"].tolist() == held["hogares_emig_2008_2018"].tolist()
    lumped = data.assign(departamento=data["departamento"].where(~data["departamento"].isin([9, 13]), 0))
    tr0, te0 = pb.fold_frames(lumped, geo, config, 0)
    pd.testing.assert_frame_equal(tr, tr0)
    pd.testing.assert_frame_equal(te[pb.INPUTS], te0[pb.INPUTS])


def test_run_test_assembles_six_models(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each model is called once with the same frames; rows in MODELS order with department, counts and notes."""
    calls: list[str] = []

    def stub(name: str, value: float, note: bool):
        def f(tr, te, *args):
            calls.append(name)
            out = pd.DataFrame({"pred": np.full(len(te), value), "lo": value - 0.01, "hi": value + 0.01})
            return (out, {"m": name, "args": [str(a) for a in args]}) if note else out
        return f

    monkeypatch.setattr(s9.pb, "model_a", stub("a", 0.01, False))
    monkeypatch.setattr(s9.pb, "model_b", stub("b", 0.02, False))
    monkeypatch.setattr(s9, "model_c", stub("c", 0.03, False))
    monkeypatch.setattr(s9, "model_d", stub("d", 0.04, True))
    monkeypatch.setattr(s9, "model_e", stub("e", 0.05, True))
    te = pd.DataFrame({"muni_2002": [201, 1501], "departamento": [2, 15], "y": [5, 7], "n": [100, 200]})
    pred, notes = s9.run_test(te.iloc[:0], te, Path("r.R"), Path("v.csv"), 77)
    assert calls == ["a", "b", "c", "d", "e", "e"]
    assert pred["modelo"].tolist() == [m for m in MODELS for _ in range(2)]
    assert list(pred.columns) == ["pred", "lo", "hi", "modelo", "departamento", "muni_2002", "y", "n"]
    assert pred["departamento"].tolist() == [2, 15] * 6 and pred["n"].tolist() == [100, 200] * 6
    assert sorted(notes) == ["d", "e", "e_lineal"]
    assert notes["e"]["args"] == ["77", "False"] and notes["e_lineal"]["args"] == ["77", "True"]
    assert pred.loc[pred["modelo"] == "e_lineal", "pred"].tolist() == [0.05, 0.05]


def test_vs_b_descriptive_gain() -> None:
    """Mean of (b)'s absolute error minus the model's, in points, over test municipalities; (b) itself excluded."""
    g = s9.vs_b(_pred()).set_index("modelo")["mejora_vs_b"]
    assert g.index.tolist() == [m for m in MODELS if m != "b"]
    assert g["c"] == pytest.approx(1.5) and g["a"] == pytest.approx(1.0) and g["d"] == pytest.approx(1.0)
    p = _pred()
    p.loc[(p["modelo"] == "a") & (p["muni_2002"] == 201), "pred"] = 0.03 + 0.05
    assert s9.vs_b(p).set_index("modelo").loc["a", "mejora_vs_b"] == pytest.approx((5 * 1.0 + (2 - 5)) / 6)


@pytest.mark.parametrize("column", ["y", "n", "pred"])
def test_vs_b_refuses_a_missing_value(column: str) -> None:
    """A municipality without a count would drop out of the gain in silence."""
    p = _pred().astype({"y": float, "n": float})
    p.loc[p.index[0], column] = np.nan
    with pytest.raises(ValueError, match="run it on the complete predictions"):
        s9.vs_b(p)


def test_sanity_rule() -> None:
    """Consistent if test MAE <= worst development department; 'questioned' when any gain reaches the threshold."""
    sc = pd.DataFrame({"modelo": MODELS, "mae_municipio": [4.0, 3.0, 2.5, 6.0, 5.0, 3.1]})
    dev = pd.DataFrame({"departamento": [1, 3], "municipios": [17, 16], "a": [4.0, 3.0], "b": [2.0, 2.9],
                        "c": [2.5, 1.0], "d": [5.9, 1.0], "e": [5.0, 7.0], "e_lineal": [1.0, 3.0]})
    gains = pd.DataFrame({"modelo": [m for m in MODELS if m != "b"], "mejora_vs_b": [-1.0, 0.5, -3.0, -2.0, -0.1]})
    r = s9.sanity(sc, gains, dev, 0.5)
    assert {m: r["modelos"][m]["consistente"] for m in MODELS} == {
        "a": True, "b": False, "c": True, "d": False, "e": True, "e_lineal": False}
    assert r["modelos"]["d"] == {"mae_prueba": 6.0, "peor_desarrollo": 5.9, "consistente": False}
    assert r["supera_b_por_umbral"] == ["c"] and r["conclusion"] == "questioned"
    assert r["mejora_vs_b"] == {"a": -1.0, "c": 0.5, "d": -3.0, "e": -2.0, "e_lineal": -0.1}
    gains2 = gains.assign(mejora_vs_b=[0.49, 0.3, 0.0, -1.0, 0.1])
    r2 = s9.sanity(sc, gains2, dev, 0.5)
    assert r2["supera_b_por_umbral"] == [] and r2["conclusion"] == "confirmed"


def test_main_runs_once(tmp_path: Path) -> None:
    """If the output already holds sanidad.json, main refuses before reading or writing anything."""
    out = tmp_path / "prueba"
    out.mkdir()
    (out / "sanidad.json").write_text("{}\n", encoding="utf-8")
    sealed = tmp_path / "sealed"
    args = [str(tmp_path / f"missing{i}") for i in range(11)] + [str(out), str(sealed)]
    with pytest.raises(SystemExit):
        s9.main(args)
    assert not sealed.exists() and sorted(p.name for p in out.iterdir()) == ["sanidad.json"]
