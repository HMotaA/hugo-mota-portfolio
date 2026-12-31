"""The corrected Part 4 fit: what the correction changes and what it leaves alone (docs/checks/part4-variance)."""

import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parents[1] / "docs/checks/part4-variance"


def table(name: str) -> pd.DataFrame:
    """Return one of the correction's tables by term."""
    return pd.read_csv(HERE / name).set_index("termino")


def test_correction_leaves_people_and_moves_places() -> None:
    """The 29 coefficients of traits and years are the published ones; municipal ones move."""
    t = table("coeficientes.csv")
    moved = (t["estimado"] - t["publicado"]).abs()
    assert len(t) == 41
    assert moved.iloc[:29].max() < 5e-4
    assert moved.iloc[29:].max() > 0.1


def test_department_effect_is_back_and_fits_better() -> None:
    """The lost spread is far from 0 and the corrected score is lower."""
    s = json.loads((HERE / "resumen.json").read_text(encoding="utf-8"))
    assert s["sd_departamento"] > 0.3
    assert s["freml_corregido"] < s["freml_publicado"] - 20


def test_published_rates_stay_inside_their_intervals() -> None:
    """All 286 shown rates, corrected, lie inside the published intervals."""
    rates = pd.read_csv(HERE / "tasas.csv")
    assert rates["celdas"].sum() == 286
    assert (rates["dentro_del_intervalo_publicado"] == 1).all()


def test_holm_verdicts() -> None:
    """Four municipal inputs survive with the model's interval, none with departments left out."""
    t = table("coeficientes.csv").iloc[-12:]
    assert set(t.index[t["holm_modelo"] < 0.05]) == {
        "emig_previa_1992_2002_pct",
        "Education",
        "Farm",
        "Urban__urbana",
    }
    assert round(t["holm"].min(), 2) == 0.16


def test_intervals_from_searched_refits() -> None:
    """200 refits; the corrected intervals hold every published rate and are about as wide."""
    s = json.loads((HERE / "intervalos.json").read_text(encoding="utf-8"))
    t = pd.read_csv(HERE / "intervalos.csv")
    assert s["remuestreos"] == 200
    assert t["publicado_fuera"].sum() == 0
    assert t["ancho_mediana"].between(0.9, 1.1).all()
    assert f"{t['cambiados'].sum()} of the {t['celdas'].sum()}" in (HERE / "README.md").read_text(encoding="utf-8")


def test_the_corrected_model_still_wins() -> None:
    """The comparison repeated with the published call gives the published scores; corrected, it still qualifies."""
    s = json.loads((HERE / "comparacion_modelos.json").read_text(encoding="utf-8"))
    assert round(s["bam"]["raw"]["log_loss"], 6) == 0.011137
    assert round(s["bam"]["recalibrated"]["log_loss"], 6) == 0.011253
    assert qualifies_and_wins(s["best"]["recalibrated"], scores())


def scores() -> pd.DataFrame:
    """Return the published scores of the comparison, recalibrated, by model."""
    s = pd.read_csv(HERE.parents[2] / "reports/part4_comparacion/puntajes.csv")
    return s[s["version"] == "recalibrado"].set_index("modelo")


def qualifies_and_wins(corrected: dict[str, float], published: pd.DataFrame) -> bool:
    """Return whether the corrected model is calibrated, no worse than as published, and has no calibrated rival.

    The neural network's log loss is lower, but it fails the calibration limits, so the rule leaves it out.
    """
    rivals = published.drop("logistica")
    assert set(rivals.index) == {"boosting", "mlp"}
    qualified = rivals[rivals["calibrado"]]
    best = min([published.loc["logistica", "log_loss"], *qualified["log_loss"]])
    return corrected["calibrado"] is True and corrected["log_loss"] <= best


def test_a_worse_corrected_model_does_not_win() -> None:
    """Planted: a log loss worse than all its rivals, a failed calibration, and a better rival that qualifies."""
    good = {"calibrado": True, "log_loss": 0.0112}
    assert qualifies_and_wins(good, scores())
    assert not qualifies_and_wins(good | {"log_loss": 0.0199}, scores())
    assert not qualifies_and_wins(good | {"calibrado": False}, scores())
    rival = scores()
    rival.loc["mlp", "calibrado"] = True
    assert not qualifies_and_wins(good, rival)


def control_passes(control: dict[str, float]) -> bool:
    """Return whether the search on the full data meets the limits of RULE-refits.md, amendment 1."""
    return abs(control["sd_departamento"] - 0.60) <= 0.03 and abs(control["freml"] - 2_301_124.58) <= 0.2


def test_control_of_the_search_is_on_the_page_and_within_the_rule() -> None:
    """The recorded control meets the rule, the page quotes it, and a lost spread or a worse score would fail."""
    control = json.loads((HERE / "control.json").read_text(encoding="utf-8"))
    assert control_passes(control)
    assert not control_passes(control | {"sd_departamento": 0.02})
    assert not control_passes(control | {"freml": 2_301_150.05})
    rule = (HERE / "RULE-refits.md").read_text(encoding="utf-8")
    assert "within 0.03 of 0.60 and a score within 0.2 of 2,301,124.58" in rule
    page = (HERE / "README.md").read_text(encoding="utf-8")
    said = f"SD {control['sd_departamento']:.3f}, score {control['freml']:,.2f}, after {control['rondas']} rounds"
    assert said in page
