"""Acceptance tests for src/sensitivity.py (brief B-134; docs/rule-sensitivity.md)."""

from pathlib import Path

import pandas as pd
import pytest

from src import sensitivity as s

T = "hogares_emig_2008_2018"
INPUTS = ["geo.csv", "themes.json", "glmm.R", "glmm_pred.R", "vecinos.csv"]


def data() -> pd.DataFrame:
    """Return five municipalities with a different count in each target column."""
    return pd.DataFrame(
        {
            "muni_2002": [101, 507, 1302, 1303, 1901],
            "departamento": [1, 5, 13, 13, 19],
            T: [10, 20, 30, 40, 50],
            "hogares_emig_2009_2018": [9, 18, 27, 36, 45],
            "hogares_emig_cota_sup": [12, 24, 36, 48, 60],
        }
    )


def models(est: float = -0.5, lo: float = -0.9, hi: float = -0.1) -> pd.DataFrame:
    """Return a two-row theme table, the second row with no signal."""
    return pd.DataFrame(
        {
            "modelo": ["Geography", "Labour"],
            "termino": ["dist_frontera_mx_km", "Labour"],
            "estimado": [est, -0.0123456],
            "ee": [0.2, 0.06],
            "ic_inf": [lo, -0.14],
            "ic_sup": [hi, 0.12],
            "signo_estable": [1.0, 0.62],
            "estable": [True, False],
        }
    )


def gains(est: float = 0.32, lo: float = -0.13, hi: float = 0.72, bar: bool = False) -> pd.DataFrame:
    """Return a two-row gain table."""
    return pd.DataFrame(
        {
            "modelo": ["a", "e_lineal"],
            "mejora_vs_b": [-0.561234, est],
            "ic_inf": [-1.11, lo],
            "ic_sup": [0.02, hi],
            "supera_b": [False, bar],
        }
    )


def scores() -> pd.DataFrame:
    """Return a one-row score table at full precision."""
    return pd.DataFrame(
        {
            "modelo": ["b"],
            "mae_municipio": [3.4512345],
            "mae_hogar": [2.9512345],
            "pendiente": [1.1612345],
            "cobertura_90": [0.8912345],
            "calibrado": [True],
        }
    )


def test_published_decimals_follow_the_suppression_rule() -> None:
    assert s.ROUND_SCORES == {"mae_municipio": 2, "mae_hogar": 2, "pendiente": 2, "cobertura_90": 3}
    assert set(s.ROUND_GAINS.values()) == {2}
    assert set(s.ROUND_MODELS.values()) == {4}


def test_variants_change_only_the_target_or_the_rows() -> None:
    d = data()
    v = s.variants(d, {507, 1302, 1901, 1002})
    assert list(v) == ["base", "sin_divididos", "ventana_2009", "cota_superior"]
    pd.testing.assert_frame_equal(v["base"], data())
    assert v["sin_divididos"]["muni_2002"].tolist() == [101, 1303]
    assert v["sin_divididos"].index.tolist() == [0, 1]
    assert v["sin_divididos"][T].tolist() == [10, 40]
    assert v["ventana_2009"][T].tolist() == [9, 18, 27, 36, 45]
    assert v["cota_superior"][T].tolist() == [12, 24, 36, 48, 60]
    for name in ["ventana_2009", "cota_superior"]:
        assert list(v[name].columns) == list(d.columns)
        pd.testing.assert_frame_equal(v[name].drop(columns=T), d.drop(columns=T))
    pd.testing.assert_frame_equal(d, data())


def test_run_variant_passes_the_table_to_both_pipelines(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, object] = {}

    def fake_part2(argv: list[str]) -> int:
        seen["part2"] = (pd.read_csv(argv[0])[T].tolist(), argv[1:4])
        seen["folder"] = Path(argv[0]).parent
        models().to_csv(argv[4], index=False)
        return 0

    def fake_compare(argv: list[str]) -> int:
        seen["compare"] = (pd.read_csv(argv[0])[T].tolist(), argv[1:5])
        out = Path(argv[5])
        out.mkdir(parents=True)
        data().to_csv(out / "predicciones.csv", index=False)
        scores().to_csv(out / "puntajes.csv", index=False)
        gains().to_csv(out / "comparacion.csv", index=False)
        return 0

    monkeypatch.setattr(s.part2, "main", fake_part2)
    monkeypatch.setattr(s.compare, "main", fake_compare)
    got = s.run_variant(data(), INPUTS)
    assert seen["part2"] == ([10, 20, 30, 40, 50], ["geo.csv", "themes.json", "glmm.R"])
    assert seen["compare"] == ([10, 20, 30, 40, 50], ["geo.csv", "themes.json", "glmm_pred.R", "vecinos.csv"])
    assert set(got) == {"modelos", "puntajes", "comparacion"}
    pd.testing.assert_frame_equal(got["modelos"], models())
    pd.testing.assert_frame_equal(got["comparacion"], gains())
    assert not Path(str(seen["folder"])).exists(), "municipal predictions must not outlive the run"


def write_published(folder: Path) -> dict[str, Path]:
    """Write the three published files: models at full precision, scores and gains rounded."""
    paths = {k: folder / f"{k}.csv" for k in ["modelos", "puntajes", "comparacion"]}
    models().to_csv(paths["modelos"], index=False)
    scores().round(s.ROUND_SCORES).to_csv(paths["puntajes"], index=False)
    gains().round(s.ROUND_GAINS).to_csv(paths["comparacion"], index=False)
    return paths


def test_control_passes_at_the_printed_decimals(tmp_path: Path) -> None:
    got = {"modelos": models(), "puntajes": scores(), "comparacion": gains()}
    s.check_control(got, write_published(tmp_path))


@pytest.mark.parametrize(
    ("name", "col", "value"),
    [
        ("modelos", "estimado", -0.50001),
        ("modelos", "termino", "Farm"),
        ("modelos", "estable", False),
        ("puntajes", "mae_municipio", 3.4561),
        ("puntajes", "cobertura_90", 0.8921),
        ("comparacion", "supera_b", True),
    ],
)
def test_control_stops_on_any_other_number(tmp_path: Path, name: str, col: str, value: object) -> None:
    got = {"modelos": models(), "puntajes": scores(), "comparacion": gains()}
    bad = got[name].astype({col: object})
    bad.loc[0, col] = value
    got[name] = bad.infer_objects()
    with pytest.raises(ValueError, match=f"control run: {name}.*{col}"):
        s.check_control(got, write_published(tmp_path))


def test_control_stops_on_a_missing_row(tmp_path: Path) -> None:
    got = {"modelos": models().iloc[:1], "puntajes": scores(), "comparacion": gains()}
    with pytest.raises(ValueError, match="control run: modelos"):
        s.check_control(got, write_published(tmp_path))


@pytest.mark.parametrize(
    ("est", "lo", "hi", "why", "moved"),
    [
        (-0.4, -0.8, -0.01, "", False),
        (-0.4, -0.8, 0.0, "intervalo", False),  # an interval that touches 0 includes it
        (0.4, 0.0, 0.8, "signo+intervalo", True),
        (0.4, 0.1, 0.8, "signo", True),  # both intervals exclude 0, on opposite sides
        (0.1, -0.2, 0.4, "signo+intervalo", True),
        (-0.75, -1.2, -0.3, "", False),  # exactly half its size is not more than half
        (-0.76, -1.2, -0.3, "", True),
    ],
)
def test_changes_on_the_theme_models(est: float, lo: float, hi: float, why: str, moved: bool) -> None:
    new = models(est, lo, hi).iloc[::-1].reset_index(drop=True)  # another row order must not matter
    out = s.changes(new, models(), ["modelo", "termino"], "estimado").set_index("modelo")
    assert out.loc["Geography", ["publicado", "publicado_inf", "publicado_sup"]].tolist() == [-0.5, -0.9, -0.1]
    assert out.loc["Geography", "motivo"] == why
    assert bool(out.loc["Geography", "cambio"]) is (why != "")
    assert bool(out.loc["Geography", "se_movio"]) is moved
    assert not out.loc["Labour", "cambio"]


@pytest.mark.parametrize(
    ("est", "lo", "hi", "bar", "why"),
    [
        (0.32, -0.2, 0.7, False, ""),
        (0.45, 0.05, 0.9, False, "intervalo"),
        (0.6, 0.05, 1.1, True, "intervalo+umbral"),
        (-0.1, -0.6, 0.4, False, "signo"),
    ],
)
def test_changes_on_the_gains(est: float, lo: float, hi: float, bar: bool, why: str) -> None:
    out = s.changes(gains(est, lo, hi, bar), gains(), ["modelo"], "mejora_vs_b").set_index("modelo")
    assert out.loc["e_lineal", "motivo"] == why
    assert out.loc["a", "motivo"] == ""
    lost = s.changes(gains(), gains(0.6, 0.05, 1.1, True), ["modelo"], "mejora_vs_b").set_index("modelo")
    assert lost.loc["e_lineal", "motivo"] == "intervalo+umbral"


def cli(tmp_path: Path) -> list[str]:
    """Return main's arguments over small files."""
    data().to_csv(tmp_path / "datos.csv", index=False)
    pd.DataFrame({"cod_2018": [514, 1331], "cod_padre_2018": [507, 1302]}).to_csv(tmp_path / "cruce.csv", index=False)
    pub = write_published(tmp_path)
    files = [str(pub[k]) for k in ["modelos", "puntajes", "comparacion"]]
    return [str(tmp_path / "datos.csv"), str(tmp_path / "cruce.csv"), *INPUTS, *files, str(tmp_path / "salida")]


def test_main_runs_the_control_first_and_publishes_no_municipality(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[tuple[list[int], list[str]]] = []

    def fake_run(frame: pd.DataFrame, inputs: list[str]) -> dict[str, pd.DataFrame]:
        calls.append((frame[T].tolist(), inputs))
        upper = frame[T].iloc[0] == 12
        m = models(0.123456, -0.2, 0.4) if upper else models()
        return {"modelos": m, "puntajes": scores(), "comparacion": gains(0.6, 0.051, 1.1, True) if upper else gains()}

    monkeypatch.setattr(s, "run_variant", fake_run)
    assert s.main(cli(tmp_path)) == 0
    assert [c[0] for c in calls] == [
        [10, 20, 30, 40, 50],
        [10, 40, 50],
        [9, 18, 27, 36, 45],
        [12, 24, 36, 48, 60],
    ]
    assert all(c[1] == INPUTS for c in calls)
    out = tmp_path / "salida"
    assert sorted(p.name for p in out.iterdir()) == ["comparacion.csv", "modelos_tema.csv", "puntajes.csv"]
    m = pd.read_csv(out / "modelos_tema.csv", keep_default_na=False)
    assert list(m.columns) == s.MODEL_COLS
    assert m["corrida"].tolist() == ["sin_divididos"] * 2 + ["ventana_2009"] * 2 + ["cota_superior"] * 2
    assert m["motivo"].tolist() == ["", "", "", "", "signo+intervalo", ""]
    assert m["estimado"].tolist()[-2:] == [0.1235, -0.0123]
    g = pd.read_csv(out / "comparacion.csv", keep_default_na=False)
    assert list(g.columns) == s.GAIN_COLS
    assert g["mejora_vs_b"].tolist() == [-0.56, 0.32, -0.56, 0.32, -0.56, 0.6]
    assert g["ic_inf"].tolist()[-1] == 0.05
    assert g["motivo"].tolist()[-1] == "intervalo+umbral"
    p = pd.read_csv(out / "puntajes.csv")
    assert p["corrida"].tolist() == ["base", "sin_divididos", "ventana_2009", "cota_superior"]
    assert p.iloc[0, 1:].tolist() == ["b", 3.45, 2.95, 1.16, 0.891, True]
    assert capsys.readouterr().out.strip() == '{"cambios_modelos": 1, "cambios_mejoras": 1}'


def test_main_stops_before_the_other_runs_when_the_control_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = []

    def fake_run(frame: pd.DataFrame, _inputs: list[str]) -> dict[str, pd.DataFrame]:
        calls.append(len(frame))
        return {"modelos": models(-0.49), "puntajes": scores(), "comparacion": gains()}

    monkeypatch.setattr(s, "run_variant", fake_run)
    with pytest.raises(ValueError, match="control run"):
        s.main(cli(tmp_path))
    assert calls == [5]
    assert not (tmp_path / "salida").exists()
