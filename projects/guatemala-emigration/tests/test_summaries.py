"""Acceptance tests for src/summaries.py (brief B-012): GP length-scale rule and errors per department."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import summaries as su

ROOT = Path(__file__).resolve().parents[1]


def _notes() -> dict:
    """Five folds, four inputs; u is shortest in every fold, v in 4 of 5, w and x share the rest."""
    folds = {
        "1": {"u": 0.1, "v": 0.2, "w": 5.0, "x": 9.0},
        "2": {"u": 0.1, "v": 0.3, "w": 9.0, "x": 5.0},
        "3": {"u": 0.2, "v": 0.1, "w": 1.0, "x": 1.0},
        "4": {"u": 0.1, "v": 0.5, "w": 0.4, "x": 3.0},
        "5": {"u": 0.1, "v": 9.0, "w": 0.2, "x": 0.3},
    }
    return {k: {"e": {"length_scales": v}} for k, v in folds.items()}


def test_constants() -> None:
    """Top 3 in at least 80% of folds (plan §5 (e))."""
    assert (su.TOP, su.SHARE) == (3, 0.8)


def test_length_scale_rule_counts_ties_and_threshold() -> None:
    """Counts the top-k by shortest length scale (ties by name); reads only inputs at or above the share."""
    out = su.length_scale_rule(_notes(), "e", 2, 0.8)
    assert list(out.columns) == ["entrada", "pliegues_top", "proporcion", "se_lee"]
    assert dict(zip(out["entrada"], out["pliegues_top"], strict=True)) == {"u": 5, "v": 3, "w": 2, "x": 0}
    assert out["entrada"].tolist() == ["u", "v", "w", "x"]
    assert out["se_lee"].tolist() == [True, False, False, False]
    top3 = su.length_scale_rule(_notes(), "e", 3, 0.8).set_index("entrada")
    assert top3.loc["v", "pliegues_top"] == 4 and bool(top3.loc["v", "se_lee"])
    assert top3.loc["v", "proporcion"] == pytest.approx(0.8)
    # fold 3 ties w and x at 1.0 for third place: the name breaks it, so w gets it
    assert (top3.loc["w", "pliegues_top"], top3.loc["x", "pliegues_top"]) == (4, 2)


def test_per_department() -> None:
    """Mean absolute error in points per department and model, municipality counts first."""
    pred = pd.DataFrame({"pred": [0.05, 0.03, 0.04, 0.06, 0.02, 0.02], "y": [40, 40, 40, 40, 10, 10],
                         "n": [1000] * 6, "modelo": ["b", "c", "b", "c", "b", "c"], "departamento": [1, 1, 1, 1, 2, 2]})
    out = su.per_department(pred)
    assert list(out.columns) == ["departamento", "municipios", "b", "c"]
    assert out["municipios"].tolist() == [2, 1]
    assert out["b"].tolist() == pytest.approx([0.5, 1.0]) and out["c"].tolist() == pytest.approx([1.5, 1.0])


def test_real_outputs(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """On the committed comparison: border, capital and earlier emigration are read; 18 departments, 266 rows."""
    (tmp_path / "ajustes.json").write_bytes((ROOT / "reports/prediccion/ajustes.json").read_bytes())
    # The published file hides y for 15 small municipalities (D-35); restore it from the study input.
    pred = pd.read_csv(ROOT / "reports/prediccion/predicciones.csv")
    target = pd.read_csv(ROOT / "data/derived/target_2018_dev.csv")[["muni_2002", "hogares_emig_2008_2018"]]
    pred = pred.merge(target, on="muni_2002", how="left", validate="many_to_one")
    pred["y"] = pred["hogares_emig_2008_2018"]
    pred.drop(columns="hogares_emig_2008_2018").to_csv(tmp_path / "predicciones.csv", index=False)
    assert su.main([str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out) == {"se_leen": ["dist_frontera_mx_km", "dist_capital_km",
                                                                "emig_previa_1992_2002_pct"]}
    dep = pd.read_csv(tmp_path / "errores_departamento.csv")
    assert len(dep) == 18 and dep["municipios"].sum() == 266
    assert dep.loc[dep["departamento"] == 13, "b"].iloc[0] == pytest.approx(7.13, abs=0.005)
    assert np.isclose(dep["a"].mul(dep["municipios"]).sum() / 266, 4.002887, atol=1e-6)
