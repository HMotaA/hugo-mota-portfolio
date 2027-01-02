"""Acceptance tests for src/part4_bakeoff.py (brief B-034): the leave-one-department-out bake-off runner."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit, logit

from src import part4_bakeoff as bo
from src import part4_data as p4
from src import part4_folds as pf
from src import part4_score as sc
from src.dataset import DEPT_CODES

ROOT = Path(__file__).resolve().parents[1]


def _cells() -> pd.DataFrame:
    """Cells in 4 development departments (2 real municipalities each), with exact expected events."""
    data = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    deps = sorted(data["departamento"].unique())[:4]
    rows = []
    rng = np.random.default_rng(0)
    for d in deps:
        for m in data.loc[data["departamento"] == d, "muni_2002"].head(2):
            for sex in (1, 2):
                for age in (10, 15, 20, 25):
                    p = expit(-4 + 0.5 * (sex == 2) + 0.1 * age / 5 + rng.normal(0, 0.05))
                    rows.append({"dep": d, "muni_2002": m, "sex": sex, "age_b": age, "t": 2010, "area": 1,
                                 "ident": 3, "size_b": "3-4", "kids_b": "0", "school": 2, "unlisted": 0,
                                 "py": 1e6, "ev": p * 1e6})
    return pd.DataFrame(rows)


def _fake(calls: list) -> object:
    """Build a fit_predict stand-in: logistic and MLP exact, boosting with a doubled logit (miscalibrated)."""
    def fake(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path) -> tuple:
        calls.append((name, sorted(tr["dep"].unique()), sorted(te["dep"].unique())))
        p = te["ev"].to_numpy() / te["py"].to_numpy()
        if name == "boosting":
            return expit(2 * logit(p) + 4), []
        if name == "mlp":
            # error differs by department, so the bootstrap depends on which departments are drawn
            shift = 0.02 * (te["dep"].to_numpy() % 5)
            members = [expit(logit(p) + 0.01 * (i - 2) + shift) for i in range(5)]
            return np.mean(members, axis=0), members
        return p, []
    return fake


def test_fold_predictions_and_resume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Folds by sorted code; every model per fold; a fold file on disk is not refitted."""
    calls: list = []
    monkeypatch.setattr(pf, "fit_predict", _fake(calls))
    frame = _cells()
    deps = sorted(frame["dep"].unique())
    pred = bo.fold_predictions(frame, p4.CORE, tmp_path)
    assert [c[2] for c in calls[::3]] == [[d] for d in deps]
    assert [c[0] for c in calls[:3]] == sc.ORDER and calls[0][1] == deps[1:]
    assert pred["fold"].tolist() == sorted(pred["fold"].tolist())
    assert {"logistica", "boosting", "mlp", *[f"mlp_{i}" for i in range(5)]} <= set(pred.columns)
    assert sorted(p.name for p in tmp_path.glob("fold_*.parquet")) == [f"fold_{f:02d}.parquet" for f in range(4)]
    (tmp_path / "fold_01.parquet").unlink()
    calls.clear()
    again = bo.fold_predictions(frame, p4.CORE, tmp_path)
    assert [c[2] for c in calls] == [[deps[1]]] * 3
    pd.testing.assert_frame_equal(again, pred)


def test_recalibrated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """One inner map per fold (child = fold, training = the other departments), applied to that fold's rows."""
    monkeypatch.setattr(pf, "fit_predict", _fake([]))
    frame = _cells()
    pred = bo.fold_predictions(frame, p4.CORE, tmp_path)
    seen = []

    def fake_map(name: str, tr: pd.DataFrame, keys: list[str], child: int, workdir: Path) -> tuple:
        seen.append((name, child, sorted(tr["dep"].unique())))
        return (0.1 * child, 1.0)

    monkeypatch.setattr(pf, "inner_map", fake_map)
    got = bo.recalibrated(pred, frame, p4.CORE, "boosting", tmp_path)
    deps = sorted(frame["dep"].unique())
    assert seen == [("boosting", f, [x for x in deps if x != d]) for f, d in enumerate(deps)]
    want = expit(0.1 * pred["fold"].to_numpy() + logit(pred["boosting"].to_numpy()))
    assert np.allclose(got, want)


def test_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Development only; the miscalibrated model is recalibrated; the winner rule and the outputs."""
    calls: list = []
    monkeypatch.setattr(pf, "fit_predict", _fake(calls))
    monkeypatch.setattr(pf, "inner_map", lambda name, tr, keys, child, workdir: (-2.0, 0.5))
    cells = _cells()
    test_dep = int(cells["dep"].max())
    names = json.loads((ROOT / "config/test_departments.json").read_text(encoding="utf-8"))["test_departments"]
    extra = cells[cells["dep"] == test_dep].assign(dep=99)
    path = tmp_path / "cells.parquet"
    pd.concat([cells, extra]).to_parquet(path, index=False)
    tj = tmp_path / "t.json"
    monkeypatch.setitem(DEPT_CODES, "Prueba", 99)
    tj.write_text(json.dumps({"test_departments": [*names, "Prueba"]}), encoding="utf-8")
    out = tmp_path / "out"
    args = [str(path), str(ROOT / "data/derived/dataset_dev.csv"), str(ROOT / "data/derived/geo_2002.csv"),
            str(ROOT / "config/themes.json"), str(tj), str(tmp_path / "work"), str(out)]
    assert bo.main(args) == 0
    summary = json.loads(capsys.readouterr().out)
    assert json.loads((out / "ganador.json").read_text(encoding="utf-8")) == summary
    assert all(99 not in c[1] and 99 not in c[2] for c in calls)
    assert summary["departamentos"] == 4 and summary["celdas"] == len(cells)
    assert (summary["persona_anios"], summary["eventos"]) == (int(cells["py"].sum()), int(cells["ev"].sum()))
    assert summary["recalibrados"] == ["boosting"]
    comp = pd.read_csv(out / "comparacion.csv")
    assert comp[["modelo", "version"]].values.tolist() == [["logistica", "original"], ["boosting", "original"],
                                                          ["boosting", "recalibrado"], ["mlp", "original"]]
    assert bool(comp.loc[0, "calibrado"]) is True and bool(comp.loc[1, "calibrado"]) is False
    assert bool(comp.loc[2, "calibrado"]) is True
    assert summary["calificados"] == {"logistica": True, "boosting": True, "mlp": True}
    assert summary["ganador"] == "logistica"
    steps = pd.read_csv(out / "pasos.csv")
    assert steps[["titular", "retador"]].values.tolist() == [["logistica", "boosting"], ["logistica", "mlp"]]
    assert set(pd.read_csv(out / "fiabilidad.csv")["modelo"]) == set(sc.ORDER)
    mem = pd.read_csv(out / "mlp_miembros.csv")
    assert mem["miembro"].tolist() == list(range(5)) and mem["log_loss"].nunique() == 5


def _run_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ab: tuple[float, float]) -> tuple[dict, Path]:
    """Run main on the synthetic cells with a fixed inner map; return the summary and the output folder."""
    monkeypatch.setattr(pf, "fit_predict", _fake([]))
    monkeypatch.setattr(pf, "inner_map", lambda name, tr, keys, child, workdir: ab)
    path = tmp_path / "cells.parquet"
    _cells().to_parquet(path, index=False)
    tj = tmp_path / "t.json"
    tj.write_text(json.dumps({"test_departments": []}), encoding="utf-8")
    out = tmp_path / "out"
    args = [str(path), str(ROOT / "data/derived/dataset_dev.csv"), str(ROOT / "data/derived/geo_2002.csv"),
            str(ROOT / "config/themes.json"), str(tj), str(tmp_path / "work"), str(out)]
    bo.main(args)
    return json.loads((out / "ganador.json").read_text(encoding="utf-8")), out


def test_main_comparison_uses_final_predictions_and_seed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The steps equal a recomputation from the saved folds, the recalibrated boosting and stream-3 draws."""
    _, out = _run_main(tmp_path, monkeypatch, (-2.0, 0.5))
    pred = pd.concat([pd.read_parquet(p) for p in sorted((tmp_path / "work").glob("fold_*.parquet"))])
    py, ev, dep = pred["py"].to_numpy(float), pred["ev"].to_numpy(float), pred["dep"].to_numpy()
    final = {"logistica": pred["logistica"].to_numpy(), "mlp": pred["mlp"].to_numpy(),
             "boosting": pf.apply_map(pred["boosting"].to_numpy(), (-2.0, 0.5))}
    dept = {m: sc.by_department(final[m], py, ev, dep) for m in sc.ORDER}
    idx = sc.draws(np.random.default_rng(pf.seed6(3, 0, 1)), 4)
    _, want = sc.winner(dept, {m: True for m in sc.ORDER}, idx)
    got = pd.read_csv(out / "pasos.csv")
    for col in ("d", "ic_inf", "ic_sup"):
        assert got[col].tolist() == pytest.approx([w[col] for w in want], rel=1e-9)


def test_main_disqualifies_after_failed_recalibration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An identity map leaves boosting outside the limits: disqualified and skipped in the comparison."""
    summary, out = _run_main(tmp_path, monkeypatch, (0.0, 1.0))
    assert summary["calificados"]["boosting"] is False and summary["recalibrados"] == ["boosting"]
    assert pd.read_csv(out / "pasos.csv")[["titular", "retador"]].values.tolist() == [["logistica", "mlp"]]


def test_main_comparison_seed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The draws come from default_rng(seed6(3, 0, 1)) over the number of departments."""
    seen = []
    real = sc.draws

    def spy(rng: np.random.Generator, n_dep: int) -> np.ndarray:
        seen.append((rng.bit_generator.state["state"]["state"], n_dep))
        return real(rng, n_dep)

    monkeypatch.setattr(sc, "draws", spy)
    _run_main(tmp_path, monkeypatch, (-2.0, 0.5))
    want = np.random.default_rng(pf.seed6(3, 0, 1)).bit_generator.state["state"]["state"]
    assert seen == [(want, 4)]


def test_summary_names_the_inputs_it_was_made_from(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ganador.json holds each input file's SHA-256 and the hashes the saved folds were made from; the rest stays."""
    summary, _ = _run_main(tmp_path, monkeypatch, (-2.0, 0.5))
    files = {"cells": tmp_path / "cells.parquet", "dataset": ROOT / "data/derived/dataset_dev.csv",
             "geo": ROOT / "data/derived/geo_2002.csv", "themes": ROOT / "config/themes.json",
             "test_departments": tmp_path / "t.json"}
    want = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in files.items()}
    folds = json.loads((tmp_path / "work/inputs.json").read_text(encoding="utf-8"))
    assert set(folds) == {"frame", "keys", "models"}
    assert summary.pop("entradas") == {"archivos_sha256": want, "partes": folds}
    assert set(summary) == {"ganador", "calificados", "recalibrados", "departamentos", "celdas", "persona_anios",
                            "eventos"}


def test_the_reliability_table_shows_the_recalibrated_predictions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The map undoes boosting's doubled logit, so each decile's mean prediction is its observed rate."""
    _, out = _run_main(tmp_path, monkeypatch, (-2.0, 0.5))
    rel = pd.read_csv(out / "fiabilidad.csv").query("modelo == 'boosting'")
    assert len(rel) == 10
    assert rel["p_media"].tolist() == pytest.approx(rel["tasa_observada"].tolist(), rel=1e-9)
