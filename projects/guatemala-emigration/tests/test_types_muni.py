"""Acceptance tests for src/types_muni.py (brief B-015): municipality types and their shares (design-part3 §2)."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import gmm_types as gt
from src import predict_base as pb
from src import types_muni as tm

ROOT = Path(__file__).resolve().parents[1]


def test_inputs_are_eleven_without_earlier_emigration() -> None:
    """The primary inputs minus earlier emigration, in the same order; 15 municipalities minimum; 2,000 resamples."""
    assert tm.INPUTS == [c for c in pb.INPUTS if c != pb.EARLIER] and len(tm.INPUTS) == 11
    assert (tm.MIN_MUNIS, tm.N_SHARE) == (15, 2000)


def test_numbering_by_urban_with_ties() -> None:
    """Type 1 has the highest mean urban input; equal means go to the lower raw label first."""
    labels = np.array([0, 0, 1, 1, 2, 2, 3])
    urban = np.array([0.0, 0.2, 1.0, 1.0, 0.1, 0.1, 1.0])
    assert tm.numbering(labels, urban) == {1: 1, 3: 2, 0: 3, 2: 4}


def test_shares_exact() -> None:
    """Household-weighted share per (type, sample), interval from stream-2 resamples of municipalities, in order."""
    rng0 = np.random.default_rng(8)
    n2 = rng0.integers(50, 5000, 12)
    y2 = np.round(n2 * rng0.uniform(0.01, 0.2, 12)).astype(int)
    df = pd.DataFrame({"tipo": [2] * 12 + [1, 1, 1, 1], "muestra": ["desarrollo"] * 12 + ["prueba", "desarrollo",
                                                                                          "desarrollo", "prueba"],
                       "y": [*y2, 7, 1, 2, 9], "n": [*n2, 70, 40, 20, 30],
                       pb.EARLIER: [4.0, 6.0, 11.0] + [5.0] * 9 + [1.0, 2.0, 3.0, 5.0]})
    out = tm.shares(df)
    assert list(out.columns) == ["tipo", "muestra", "municipios", "emig_previa_media", "cuota_2018", "ic_inf",
                                 "ic_sup"]
    assert list(zip(out["tipo"], out["muestra"], strict=True)) == [(1, "desarrollo"), (1, "prueba"),
                                                                  (2, "desarrollo")]
    assert out["cuota_2018"].tolist() == pytest.approx([3 / 60, 16 / 100, y2.sum() / n2.sum()])
    assert out["emig_previa_media"].tolist() == pytest.approx([2.5, 3.0, 66 / 12])
    g = df[(df["tipo"] == 2)]
    rng = np.random.default_rng(gt.child_seed(2, 2, 3))
    y, n = g["y"].to_numpy(), g["n"].to_numpy()
    boot = []
    for _ in range(2000):
        idx = rng.integers(0, 12, 12)
        boot.append(y[idx].sum() / n[idx].sum())
    assert (out.loc[2, "ic_inf"], out.loc[2, "ic_sup"]) == pytest.approx(tuple(np.quantile(boot, [0.025, 0.975])))


def test_profiles() -> None:
    """Mean of each standardised input per type, types ascending."""
    x = np.arange(33, dtype=float).reshape(3, 11)
    out = tm.profiles(x, np.array([2, 1, 2]))
    assert list(out.columns) == ["tipo", *tm.INPUTS] and out["tipo"].tolist() == [1, 2]
    assert out.loc[0, "Services"] == 11.0 and out.loc[1, "dist_frontera_mx_km"] == pytest.approx((10 + 32) / 2)


def test_main_on_development_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """End to end with two development departments playing the test set (fewer refits for speed)."""
    monkeypatch.setattr(gt, "N_BOOT", 8)
    monkeypatch.setattr(gt, "N_INIT", 3)
    tj = tmp_path / "t.json"
    tj.write_text(json.dumps({"test_departments": ["Huehuetenango", "Petén"]}), encoding="utf-8")
    out = tmp_path / "o"
    assert tm.main([str(ROOT / "data/derived/dataset_dev.csv"), str(ROOT / "data/derived/geo_2002.csv"),
                    str(ROOT / "config/themes.json"), str(tj), str(out)]) == 0
    summary = json.loads((out / "resumen.json").read_text(encoding="utf-8"))
    sel = pd.read_csv(out / "seleccion_k.csv")
    assert sel["k"].tolist() == list(range(2, 9)) and summary["k"] in range(2, 9)
    asg = pd.read_csv(out / "asignacion.csv")
    assert list(asg.columns) == ["muni_2002", "departamento", "muestra", "tipo"] and len(asg) == 266
    assert set(asg.loc[asg["muestra"] == "prueba", "departamento"]) == {13, 17}
    assert set(asg.loc[asg["muestra"] == "desarrollo", "tipo"]) == set(range(1, summary["k"] + 1))
    prof = pd.read_csv(out / "perfiles.csv")
    assert prof["Urban__urbana"].is_monotonic_decreasing and len(prof) == summary["k"]
    cuotas = pd.read_csv(out / "cuotas.csv")
    dev = cuotas[cuotas["muestra"] == "desarrollo"]
    assert dev["municipios"].sum() == (asg["muestra"] == "desarrollo").sum()


def test_main_standardises_and_numbers_test_rows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Profiles are of development-standardised inputs; test rows get the same raw-to-type mapping as development."""
    from src.step9 import test_frames
    from src.themes import load_config

    monkeypatch.setattr(gt, "N_BOOT", 4)
    monkeypatch.setattr(gt, "N_INIT", 2)
    fitted: list = []
    real_fit = gt.fit_gmm

    def spy(x: np.ndarray, k: int, seed: int, n_init: int):
        model = real_fit(x, k, seed, n_init)
        fitted.append((len(x), k, n_init, model))
        return model

    monkeypatch.setattr(gt, "fit_gmm", spy)
    maps: list[dict[int, int]] = []
    real_num = tm.numbering

    def num_spy(labels: np.ndarray, urban: np.ndarray) -> dict[int, int]:
        maps.append(real_num(labels, urban))
        return maps[-1]

    monkeypatch.setattr(tm, "numbering", num_spy)
    tj = tmp_path / "t.json"
    tj.write_text(json.dumps({"test_departments": ["Huehuetenango", "Petén"]}), encoding="utf-8")
    out = tmp_path / "o"
    data, geo = pd.read_csv(ROOT / "data/derived/dataset_dev.csv"), pd.read_csv(ROOT / "data/derived/geo_2002.csv")
    tm.main([str(ROOT / "data/derived/dataset_dev.csv"), str(ROOT / "data/derived/geo_2002.csv"),
             str(ROOT / "config/themes.json"), str(tj), str(out)])
    k = json.loads((out / "resumen.json").read_text(encoding="utf-8"))["k"]
    tr, te = test_frames(data, geo, load_config(ROOT / "config/themes.json"), {13, 17})
    xtr, xte = pb.standardise(tr, te, tm.INPUTS)
    model = [m for n, kk, ni, m in fitted if n == len(tr) and kk == k and ni == 2][-1]
    asg = pd.read_csv(out / "asignacion.csv")
    want = [maps[-1][int(v)] for v in model.predict(xte)]
    assert asg.loc[asg["muestra"] == "prueba", "tipo"].tolist() == want
    prof = pd.read_csv(out / "perfiles.csv").set_index("tipo")
    sizes = asg[asg["muestra"] == "desarrollo"].groupby("tipo").size()
    for col in tm.INPUTS:
        assert float((prof[col] * sizes).sum() / sizes.sum()) == pytest.approx(0.0, abs=1e-9)
