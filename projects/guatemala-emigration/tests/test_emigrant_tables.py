"""Acceptance tests for src/emigrant_tables.py (brief B-025): emigrant cross-tabulations with small cells hidden."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import emigrant_tables as et

ROOT = Path(__file__).resolve().parents[1]
RAW = Path.home() / "Documents/Datos Guatemala/db_csv_/MIGRACION_BDP.csv"
HEAD = "DEPARTAMENTO,MUNICIPIO,COD_MUNICIPIO,ZONA,AREA,NUM_VIVIENDA,NUM_HOGAR,ID_EMIGRACION,PEI3,PEI4,PEI5"
# (dep, area, sex, age, year)
ROWS = [(1, 1, 1, 14, 2008), (1, 1, 1, 15, 2012), (1, 2, 2, 17, 2013), (1, 2, 2, 18, 2018), (1, 1, 1, 29, 2010),
        (1, 1, 1, 30, 9999), (1, 2, 2, 44, 2015), (1, 2, 1, 45, 2016), (1, 1, 1, 0, 2009), (1, 1, 2, 99, 2017),
        (1, 1, 1, 25, 2007), (2, 1, 1, 25, 2010)]


def _csv(path: Path) -> Path:
    """Write the fixture with the raw file's columns and a byte-order mark."""
    lines = [HEAD] + [f"{d},{d * 100 + 1},1,1,{a},{i},1,1,{s},{age},{y}" for i, (d, a, s, age, y) in enumerate(ROWS)]
    path.write_text("﻿" + "\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_constants() -> None:
    """Bands, periods, tables and the cell minimum from the design note."""
    assert et.MIN_CELL == 10
    assert et.AGE_BANDS == ["<15", "15-17", "18-29", "30-44", "45+"]
    assert et.PERIODS == ["2008-2012", "2013-2018", "no_declarado"]
    assert et.TABLES == {"sexo_edad": ["sexo", "edad"], "departamento": ["departamento"], "area": ["area"]}


def test_load_bands_and_periods(tmp_path: Path) -> None:
    """Age 14/15, 17/18, 29/30, 44/45; years 2007 (out), 2012/2013, 9999; other departments out."""
    df = et.load(_csv(tmp_path / "m.csv"), {1})
    assert list(df.columns) == ["sexo", "edad", "departamento", "area", "periodo"]
    assert df["edad"].tolist() == ["<15", "15-17", "15-17", "18-29", "18-29", "30-44", "30-44", "45+", "<15", "45+"]
    assert df["periodo"].tolist() == ["2008-2012", "2008-2012", "2013-2018", "2013-2018", "2008-2012",
                                      "no_declarado", "2013-2018", "2013-2018", "2008-2012", "2013-2018"]
    assert df["sexo"].tolist()[:4] == ["hombre", "hombre", "mujer", "mujer"]
    assert df["area"].tolist()[:4] == ["urbana", "urbana", "rural", "rural"]
    assert set(df["departamento"]) == {1}


def test_crosstab_full_grid(tmp_path: Path) -> None:
    """Every seen sex x every age band, in band order; zeros kept; all three period columns."""
    t = et.crosstab(et.load(_csv(tmp_path / "m.csv"), {1}), ["sexo", "edad"])
    assert list(t.columns) == et.PERIODS and t.dtypes.eq("int64").all()
    assert t.index.tolist() == [(s, a) for s in ("hombre", "mujer") for a in et.AGE_BANDS]
    assert t.loc[("hombre", "<15")].tolist() == [2, 0, 0]
    assert t.loc[("mujer", "30-44")].tolist() == [0, 1, 0]
    assert t.loc[("hombre", "30-44")].tolist() == [0, 0, 1]
    assert int(t.to_numpy().sum()) == 10
    a = et.crosstab(et.load(_csv(tmp_path / "m.csv"), {1}), ["area"])
    assert a.index.tolist() == ["rural", "urbana"]


def test_suppress_primary_and_complementary() -> None:
    """Under 10 hidden (a 10 stays shown); a line left with one hidden cell loses its smallest shown cell too.

    Traced by hand: x.a = 9 is hidden; row x then hides x.b (20); column a hides y.a (40), column b hides y.b (50);
    every line now has 0 or 2 hidden cells, and z.c = 10 stays shown.
    """
    t = pd.DataFrame({"a": [9, 40, 45], "b": [20, 50, 80], "c": [30, 60, 10]}, index=["x", "y", "z"])
    out = et.suppress(t)
    assert str(out["a"].dtype) == "Int64"
    hidden = {(r, c) for r in out.index for c in out.columns if pd.isna(out.loc[r, c])}
    assert hidden == {("x", "a"), ("x", "b"), ("y", "a"), ("y", "b")}
    assert out.loc["z", "c"] == 10 and out.loc["x", "c"] == 30
    for line in [*(out.loc[r] for r in out.index), *(out[c] for c in out.columns)]:
        assert line.isna().sum() != 1


def test_suppress_nothing_small() -> None:
    """A table with every cell at least 10 is unchanged."""
    t = pd.DataFrame({"a": [10, 11], "b": [12, 13]}, index=["x", "y"])
    assert et.suppress(t).astype("int64").equals(t)


def test_main(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Development departments only; one file per table; the summary counts hidden cells."""
    tj = tmp_path / "t.json"
    tj.write_text(json.dumps({"test_departments": ["El Progreso"]}), encoding="utf-8")
    out = tmp_path / "o"
    assert et.main([str(_csv(tmp_path / "m.csv")), str(tj), str(out)]) == 0
    got = json.loads(capsys.readouterr().out)
    assert got["emigrantes"] == 10
    for name in et.TABLES:
        t = pd.read_csv(out / f"emigrantes_{name}.csv")
        assert t[et.PERIODS].isna().sum().sum() == got["celdas_ocultas"][name]
    d = pd.read_csv(out / "emigrantes_departamento.csv")
    assert d["departamento"].tolist() == [1]


@pytest.mark.skipif(not RAW.exists(), reason="2018 microdata not on this machine")
def test_real_data_ties_out(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Each table sums to Part 1's development totals: 150,278 in 2008-2018 and 10,609 with year 9999."""
    et.main([str(RAW), str(ROOT / "config/test_departments.json"), str(tmp_path)])
    capsys.readouterr()
    dev = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    for name in et.TABLES:
        t = pd.read_csv(tmp_path / f"emigrantes_{name}.csv")
        assert int(np.nansum(t[et.PERIODS[:2]].to_numpy())) == dev["emigrantes_2008_2018"].sum() == 150_278
        assert int(np.nansum(t["no_declarado"])) == dev["emigrantes_9999"].sum() == 10_609
