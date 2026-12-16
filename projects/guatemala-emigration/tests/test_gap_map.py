"""Tests for src/gap_map.py (B-048): the gap map of plan step 10 (docs/rule-gap-map.md). Synthetic rows only."""

import json

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit

from src import gap_map as gm

Z90 = 1.6448536269514722
Z95 = 1.959963984540054


def rows(modelo: str, munis: list[int], dept: int, eta: float, sd: float, y: list[int], n: list[int]) -> pd.DataFrame:
    """Prediction rows shaped like reports/prediccion/predicciones.csv (interval built as predict_base.interval)."""
    k = len(munis)
    return pd.DataFrame({"pred": [expit(eta)] * k, "lo": [expit(eta - Z90 * sd)] * k, "hi": [expit(eta + Z90 * sd)] * k,
                         "modelo": [modelo] * k, "departamento": [dept] * k, "muni_2002": munis, "y": y, "n": n})


def files(tmp_path, dev: pd.DataFrame, test: pd.DataFrame) -> tuple[str, str]:
    """Write the two prediction files; return their paths."""
    a, b = tmp_path / "dev.csv", tmp_path / "test.csv"
    dev.to_csv(a, index=False)
    test.to_csv(b, index=False)
    return str(a), str(b)


def frames() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Dev: model c and b rows for 3 municipalities of dept 1; test: c and a rows for 2 municipalities of dept 2."""
    dev = pd.concat([rows("b", [103, 101, 102], 1, -2.0, 0.5, [50, 60, 70], [1000, 1000, 1000]),
                     rows("c", [103, 101, 102], 1, -3.0, 1.0, [900, 10, 50], [1000, 2000, 1000])])
    test = pd.concat([rows("c", [202, 201], 2, -2.5, 0.9, [5, 300], [3000, 1500]),
                      rows("a", [202, 201], 2, -1.0, 0.2, [5, 300], [3000, 1500])])
    return dev, test


def test_load_keeps_model_c_labels_sets_and_sorts(tmp_path):
    """Only model c rows, labelled by set, sorted by municipality."""
    d = gm.load_predictions(*files(tmp_path, *frames()))
    assert d["muni_2002"].tolist() == [101, 102, 103, 201, 202]
    assert d["conjunto"].tolist() == ["desarrollo"] * 3 + ["prueba"] * 2
    assert "modelo" not in d.columns
    assert np.allclose(d["pred"], [expit(-3.0)] * 3 + [expit(-2.5)] * 2)
    assert d["y"].tolist() == [10, 50, 900, 300, 5]


def test_load_refuses_a_municipality_in_both_files(tmp_path):
    """A municipality in both files is refused."""
    dev, test = frames()
    test.loc[test["muni_2002"] == 201, "muni_2002"] = 101
    with pytest.raises(ValueError):
        gm.load_predictions(*files(tmp_path, dev, test))


def test_load_refuses_a_duplicate_model_c_row_within_a_file(tmp_path):
    """A repeated model c row is refused."""
    dev, test = frames()
    dev = pd.concat([dev, dev[(dev["modelo"] == "c") & (dev["muni_2002"] == 101)]])
    with pytest.raises(ValueError):
        gm.load_predictions(*files(tmp_path, dev, test))


@pytest.mark.parametrize("col,value", [("n", 0), ("n", np.nan), ("y", np.nan), ("pred", np.nan), ("hi", np.nan)])
def test_load_refuses_empty_or_missing_values(tmp_path, col, value):
    """Zero or missing counts and missing predictions are refused."""
    dev, test = frames()
    dev.loc[(dev["modelo"] == "c") & (dev["muni_2002"] == 102), col] = value
    with pytest.raises(ValueError):
        gm.load_predictions(*files(tmp_path, dev, test))


def test_flag_boundaries_are_strict():
    """A share equal to a bound is not flagged; one just past it is."""
    lo, hi = np.full(5, 0.10), np.full(5, 0.20)
    s = np.array([0.20, np.nextafter(0.20, 1), 0.10, np.nextafter(0.10, 0), 0.15])
    assert gm.flag(s, lo, hi).tolist() == ["ninguno", "mas", "ninguno", "menos", "ninguno"]


def test_gap_table_columns_and_values(tmp_path):
    """Gap, interval and flag in points, columns in the rule's order."""
    t = gm.gap_table(gm.load_predictions(*files(tmp_path, *frames())))
    assert list(t.columns) == gm.COLUMNS
    r = t.set_index("muni_2002")
    p, lo, hi = expit(-3.0), expit(-3.0 - Z90), expit(-3.0 + Z90)
    assert r.loc[103, "observado"] == pytest.approx(90.0)
    assert r.loc[103, "predicho"] == pytest.approx(100 * p)
    assert r.loc[103, "brecha"] == pytest.approx(100 * (0.9 - p))
    assert r.loc[103, "brecha_lo"] == pytest.approx(100 * (0.9 - hi))
    assert r.loc[103, "brecha_hi"] == pytest.approx(100 * (0.9 - lo))
    assert r.loc[103, "marca"] == "mas" and r.loc[101, "marca"] == "menos" and r.loc[102, "marca"] == "ninguno"
    assert (r["brecha_lo"] <= r["brecha"]).all() and (r["brecha"] <= r["brecha_hi"]).all()
    assert r.loc[201, "conjunto"] == "prueba" and r.loc[201, "departamento"] == 2 and r.loc[201, "n"] == 1500


def test_flag_agrees_with_interval_excluding_zero(tmp_path):
    """The 90% flag is set exactly where the gap interval excludes 0."""
    t = gm.gap_table(gm.load_predictions(*files(tmp_path, *frames())))
    mas = t["brecha_lo"] > 0
    menos = t["brecha_hi"] < 0
    assert ((t["marca"] == "mas") == mas).all() and ((t["marca"] == "menos") == menos).all()


def test_95_flag_uses_the_wider_logit_interval(tmp_path):
    """The 95% flag uses the wider interval rebuilt on the logit scale."""
    eta, sd = -2.0, 0.5
    hi90, hi95, lo90, lo95 = (expit(eta + Z90 * sd), expit(eta + Z95 * sd), expit(eta - Z90 * sd),
                              expit(eta - Z95 * sd))
    n = 1_000_000
    s = [(hi90 + hi95) / 2, hi95 * 1.01, (lo90 + lo95) / 2, lo95 * 0.99]
    dev = rows("c", [1, 2, 3, 4], 1, eta, sd, [round(x * n) for x in s], [n] * 4)
    test = rows("c", [5], 2, eta, sd, [round(expit(eta) * n)], [n])
    t = gm.gap_table(gm.load_predictions(*files(tmp_path, dev, test))).set_index("muni_2002")
    assert t["marca"].tolist() == ["mas", "mas", "menos", "menos", "ninguno"]
    assert t["marca_95"].tolist() == ["ninguno", "mas", "ninguno", "menos", "ninguno"]


def test_summary_counts_with_zeros(tmp_path):
    """Counts by flag, level and set, zeros included."""
    t = gm.gap_table(gm.load_predictions(*files(tmp_path, *frames())))
    s = gm.summary(t)
    assert s["municipios"] == 5
    tot = s["total"]["marca"]
    assert set(tot) == {"mas", "menos", "ninguno"} and sum(tot.values()) == 5
    assert set(s["por_conjunto"]) == {"desarrollo", "prueba"}
    for c, k in (("desarrollo", 3), ("prueba", 2)):
        for col in ("marca", "marca_95"):
            assert set(s["por_conjunto"][c][col]) == {"mas", "menos", "ninguno"}
            assert sum(s["por_conjunto"][c][col].values()) == k
    assert s["por_conjunto"]["desarrollo"]["marca"] == {"mas": 1, "menos": 1, "ninguno": 1}
    json.dumps(s)


def test_main_writes_both_files(tmp_path):
    """The CLI writes the table and the summary."""
    a, b = files(tmp_path, *frames())
    out_csv, out_json = tmp_path / "g.csv", tmp_path / "g.json"
    assert gm.main([a, b, str(out_csv), str(out_json)]) == 0
    t = pd.read_csv(out_csv)
    assert list(t.columns) == gm.COLUMNS and len(t) == 5
    assert json.loads(out_json.read_text())["municipios"] == 5
    assert out_json.read_text().endswith("\n")


def test_main_refuses_wrong_argument_count(tmp_path):
    """The CLI refuses a wrong argument count."""
    with pytest.raises(ValueError):
        gm.main(["a", "b", "c"])
