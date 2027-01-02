"""Part 4's published Brier scores and reliability curves (scripts/part4_scores.py; prereg-part4 §3)."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("part4_scores", ROOT / "scripts/part4_scores.py")
assert spec is not None
assert spec.loader is not None
p4s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p4s)

FOLDER = ROOT / "reports/part4_comparacion"
PERSON_YEARS, DEPARTURES = 86_968_189, 144_639  # docs/results-part4.md §1


def test_the_curve_holds_every_person_year_and_departure() -> None:
    f = pd.read_csv(FOLDER / "fiabilidad.csv")
    assert f.groupby("modelo")["grupo"].apply(list).tolist() == [list(range(1, 11))] * 3
    assert (f.groupby("modelo")["persona_anios"].sum() == PERSON_YEARS).all()
    assert (f.groupby("modelo")["salidas"].sum() == DEPARTURES).all()
    observed = 100 * f["salidas"] / f["persona_anios"]
    np.testing.assert_allclose(f["pct_observado"], observed, atol=0.000051)


def test_no_group_is_under_the_suppression_limits() -> None:
    f = pd.read_csv(FOLDER / "fiabilidad.csv")
    assert (f["persona_anios"] >= 1000).all()
    assert (f["salidas"] >= 10).all()


def planted(folder: Path, rate: float) -> Path:
    """Write a bake-off folder whose only reliability group has 2,000 person-years at `rate`."""
    cols = ["modelo", "version", "log_loss", "brier", "pendiente", "intercepto", "calibrado"]
    rows = [["mlp", "recalibrado", 0.5, 0.1, 1.0, 0.0, True], ["mlp", "original", 0.6, 0.2, 0.8, 0.1, False]]
    pd.DataFrame(rows, columns=cols).to_csv(folder / "comparacion.csv", index=False)
    group = {"decil": [0], "persona_anios": [2000.0], "p_media": [0.01], "tasa_observada": [rate], "modelo": ["mlp"]}
    pd.DataFrame(group).to_csv(folder / "fiabilidad.csv", index=False)
    return folder


def test_a_small_group_stops_the_export(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="suppression limits"):
        p4s.main([str(planted(tmp_path, 9 / 2000)), str(tmp_path / "out")])
    assert not (tmp_path / "out").exists()
    assert p4s.main([str(planted(tmp_path, 10 / 2000)), str(tmp_path / "out")]) == 0
    made = pd.read_csv(tmp_path / "out/fiabilidad.csv")
    assert made["version"].tolist() == ["recalibrado"]
    assert made["pct_observado"].tolist() == [0.5]
    for name in ("fiabilidad.csv", "puntajes.csv"):  # the same columns as the published table
        assert list(pd.read_csv(tmp_path / "out" / name)) == list(pd.read_csv(FOLDER / name))


def test_the_results_page_quotes_the_published_scores() -> None:
    page = (ROOT / "docs/results-part4.md").read_text(encoding="utf-8")
    s = pd.read_csv(FOLDER / "puntajes.csv").set_index(["modelo", "version"])["brier"]
    f = pd.read_csv(FOLDER / "fiabilidad.csv")
    f["pct_observado"] = 100 * f["salidas"] / f["persona_anios"]  # the column is rounded: 0.8345 is 0.83445
    f = f.pivot(index="grupo", columns="modelo", values=["pct_predicho", "pct_observado"])
    names = {"logistica": "Logistic regression", "boosting": "Gradient boosting", "mlp": "MLP ensemble"}
    for model, name in names.items():
        row = f"| {name} | {s[model, 'original']:.6f} | {s[model, 'recalibrado']:.6f} |"
        assert row in page
    for group in range(1, 11):
        cells = [f"{f.loc[group, ('pct_predicho', m)]:.3f} / {f.loc[group, ('pct_observado', m)]:.3f}" for m in names]
        assert f"| {group} | {' | '.join(cells)} |" in page


def test_the_warning_claim_rests_on_every_fit() -> None:
    """180 network and 36 boosting fits, no warning, equal to the published results; the planted warning was seen."""
    held = pd.read_csv(ROOT / "docs/checks/part4/mlp_warnings.csv")
    assert len(held.drop_duplicates(["pliegue", "miembro"])) == len(held) == 90
    assert not held["aviso"].any()
    assert held["dif_max"].max() == 0
    rest = pd.read_csv(ROOT / "docs/checks/part4/recal_warnings.csv")
    real, planted = rest[rest["paso"] != "planted"], rest[rest["paso"] == "planted"]
    assert real.groupby("modelo")["ajustes"].sum().to_dict() == {"boosting": 36, "mlp": 90}
    assert real["avisos"].sum() == 0
    assert planted["avisos"].tolist() == [1]
    assert rest.loc[rest["paso"].isin(["total", "directo"]), "dif_max"].max() < 1e-9
    page = " ".join((ROOT / "docs/results-part4.md").read_text(encoding="utf-8").split())
    assert "all 180 network fits were run again" in page
    assert "so were boosting's 36" in page
