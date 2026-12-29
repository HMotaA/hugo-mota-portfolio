"""Acceptance tests for brief B-075: Part 4 household size without the emigrants added back (T-710).

Fixture: the five households of tests/test_person_years.py plus H5 (103): a head aged 5 in 2018 and an emigrant who
left in 2010 at 30. Worked out by hand:
- With the add-back, H2 in 2008 holds 5 people (head 49, person 50, person 9, emigrant 53, emigrant child 3) and 2
  children; without it, 3 people (the three 2018 members alive then) and 1 child (person aged 9).
- H5 has no 2018 member alive in 2008-2012: size 0 and no children without the add-back (band 1-2), size 1 with it.
- The risk set does not change: 86 person-years and 3 events either way (83 and 2 from the base fixture; H5's
  emigrant adds 2008-2010, ages 28-30, the event in 2010); 80 and 2 in 2008-2017 (six 2018 rows, one an event).
"""

import json
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from src import part4_addback as ab
from src import person_years as pyr
from src import rebuild
from tests import test_person_years as base


def _raw(tmp_path: Path) -> tuple[Path, Path]:
    """The base fixture plus H5 (municipality 103)."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    raw, xw = base._raw(tmp_path)
    people = [*base.PEOPLE, (103, 1, 1, 2, 5, 5, 25, 1)]
    homes = [*base.HOUSEHOLDS, (103, 1, 1, 1, 1, 1)]
    movers = [*base.EMIGRANTS, (103, 1, 1, 30, 2010)]
    base._write(
        raw / "PERSONA - BDP.csv",
        base.P_HEAD,
        [f"{m // 100},{m},{v},1,{r},{sx},{a},{e},{lang},{s}" for m, v, r, sx, a, e, lang, s in people],
    )
    base._write(
        raw / "HOGAR_BDP.csv",
        base.H_HEAD,
        [f"{m // 100},{m},{v},1,{ar},{p1},{p2},{p2e}" for m, v, ar, p1, p2, p2e in homes],
    )
    base._write(
        raw / "MIGRACION_BDP.csv", base.M_HEAD, [f"{m // 100},{m},{v},1,{s},{a},{y}" for m, v, s, a, y in movers]
    )
    return raw, xw


def _con(tmp_path: Path, added_back: bool) -> duckdb.DuckDBPyConnection:
    raw, xw = _raw(tmp_path)
    con = duckdb.connect()
    rebuild.load(con, raw, xw)
    rebuild.household_traits(con)
    rebuild.members_at(con, added_back=added_back)
    return con


HY = "SELECT size, kids, old FROM hy WHERE mun = ? AND viv = ? AND t = ?"


def test_members_at_default_keeps_the_add_back(tmp_path: Path) -> None:
    con = _con(tmp_path, True)
    assert con.execute(HY, [101, 2, 2008]).fetchall() == [(5, 2, 0)]
    assert con.execute(HY, [103, 1, 2008]).fetchall() == [(1, 0, 0)]
    assert con.execute(HY, [103, 1, 2011]).fetchall() == []
    con2 = duckdb.connect()
    raw, xw = _raw(tmp_path / "b")
    rebuild.load(con2, raw, xw)
    rebuild.household_traits(con2)
    rebuild.members_at(con2)
    q = "SELECT * FROM hy ORDER BY ALL"
    assert con2.execute(q).fetchall() == con.execute(q).fetchall()


def test_members_at_without_the_add_back(tmp_path: Path) -> None:
    con = _con(tmp_path, False)
    assert con.execute(HY, [101, 2, 2008]).fetchall() == [(3, 1, 0)]
    assert con.execute(HY, [101, 2, 2018]).fetchall() == [(4, 1, 1)]
    assert con.execute(HY, [101, 1, 2010]).fetchall() == [(1, 0, 0)]
    assert con.execute(HY, [103, 1, 2008]).fetchall() == [(0, 0, 0)]
    assert con.execute(HY, [103, 1, 2012]).fetchall() == [(0, 0, 0)]
    assert con.execute(HY, [103, 1, 2013]).fetchall() == [(1, 1, 0)]
    n_homes = con.execute("SELECT count(*) FROM ht").fetchone()[0]
    assert n_homes == 5
    assert con.execute("SELECT count(*), count(DISTINCT (mun, viv, hog, t)) FROM hy").fetchone() == (55, 55)
    cols = [r[0] for r in con.execute("DESCRIBE hy").fetchall()]
    assert cols == ["mun", "viv", "hog", "t", "size", "kids", "old"]


def test_same_risk_set_smaller_sizes(tmp_path: Path) -> None:
    with_ab = _con(tmp_path / "a", True)
    without = _con(tmp_path / "b", False)
    ta, tb_ = pyr.cells(with_ab), pyr.cells(without)
    assert (ta["persona_anios"], ta["eventos"]) == (tb_["persona_anios"], tb_["eventos"]) == (86, 3)
    q = "SELECT muni_2002, t, sum(py), sum(ev) FROM c GROUP BY ALL ORDER BY ALL"
    assert with_ab.execute(q).fetchall() == without.execute(q).fetchall()
    h2 = "SELECT DISTINCT size_b, kids_b FROM c WHERE muni_2002 = 101 AND area = 2 AND t = 2008"
    assert with_ab.execute(h2).fetchall() == [("5-6", "1-2")]
    assert without.execute(h2).fetchall() == [("3-4", "1-2")]
    h5 = "SELECT t, size_b, kids_b, py, ev FROM c WHERE muni_2002 = 103 ORDER BY t"
    assert without.execute(h5).fetchall() == [
        (2008, "1-2", "0", 1, 0),
        (2009, "1-2", "0", 1, 0),
        (2010, "1-2", "0", 1, 1),
    ]


def test_build_cells(tmp_path: Path) -> None:
    raw, xw = _raw(tmp_path / "raw")
    out = tmp_path / "cells.parquet"
    totals = ab.build_cells(raw, xw, out)
    cells = pd.read_parquet(out)
    assert list(cells.columns) == [*pyr.CELL, "py", "ev"]
    assert totals == {"persona_anios": 86, "eventos": 3, "celdas": len(cells)}
    h2 = cells[(cells["muni_2002"] == 101) & (cells["area"] == 2) & (cells["t"] == 2008)]
    assert set(h2["size_b"]) == {"3-4"}


def _coef(values: dict[str, tuple[float, float, float]]) -> pd.DataFrame:
    rows = [
        {"termino": k, "estimado": 0.0, "ee": 0.1, "or": v[0], "or_inf": v[1], "or_sup": v[2]}
        for k, v in values.items()
    ]
    return pd.DataFrame(rows)


WITH = {
    "sex2": (0.23, 0.22, 0.24),
    "size_b3-4": (4.57, 4.42, 4.72),
    "size_b5-6": (7.34, 7.11, 7.59),
    "size_b7+": (7.24, 6.99, 7.48),
    "kids_b1-2": (0.9, 0.85, 0.95),
    "kids_b3+": (0.8, 0.7, 0.9),
}
WITHOUT = {
    "kids_b3+": (1.1, 1.0, 1.2),
    "size_b7+": (1.5, 1.2, 1.8),
    "sex2": (0.24, 0.23, 0.25),
    "size_b5-6": (1.3, 1.1, 1.5),
    "kids_b1-2": (0.95, 0.9, 1.0),
    "size_b3-4": (1.2, 1.05, 1.35),
}


def test_compare() -> None:
    out = ab.compare(_coef(WITH), _coef(WITHOUT))
    assert list(out.columns) == ab.COLUMNS
    assert list(out["termino"]) == ["size_b3-4", "size_b5-6", "size_b7+", "kids_b1-2", "kids_b3+"]
    row = out.iloc[1].tolist()
    assert row == ["size_b5-6", 7.34, 7.11, 7.59, 1.3, 1.1, 1.5]
    assert list(out.index) == [0, 1, 2, 3, 4]
    short = {k: v for k, v in WITHOUT.items() if k != "size_b7+"}
    with pytest.raises(ValueError, match="missing"):
        ab.compare(_coef(WITH), _coef(short))


def test_size_holds() -> None:
    assert ab.SIZE_TERMS == ["size_b3-4", "size_b5-6", "size_b7+"]
    assert ab.size_holds(ab.compare(_coef(WITH), _coef(WITHOUT))) is True
    edge = {**WITHOUT, "size_b3-4": (1.2, 1.0, 1.35)}
    assert ab.size_holds(ab.compare(_coef(WITH), _coef(edge))) is False
    below = {**WITHOUT, "size_b7+": (0.9, 0.8, 1.0)}
    assert ab.size_holds(ab.compare(_coef(WITH), _coef(below))) is False
    just = {**WITHOUT, "size_b3-4": (1.2, 1.0001, 1.35)}
    assert ab.size_holds(ab.compare(_coef(WITH), _coef(just))) is True
    kids_only = ab.compare(_coef(WITH), _coef(WITHOUT))
    with pytest.raises(ValueError, match="size terms missing"):
        ab.size_holds(kids_only[kids_only["termino"] != "size_b5-6"])


def test_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    raw, xw = _raw(tmp_path / "raw")
    seen = {}

    def fake_frame(path: str, *args: object) -> pd.DataFrame:
        seen["frame_args"] = args
        return pd.read_parquet(path)

    def fake_coef(frame: pd.DataFrame, keys: list[str], workdir: Path) -> tuple[pd.DataFrame, dict]:
        seen["coef"] = (len(frame), keys, workdir)
        return _coef(WITHOUT), {"convergio": True}

    monkeypatch.setattr(ab, "dev_frame", fake_frame)
    monkeypatch.setattr(ab, "coefficients", fake_coef)
    main_coef = tmp_path / "coef.csv"
    _coef(WITH).to_csv(main_coef, index=False)
    resumen = tmp_path / "resumen.json"
    resumen.write_text(json.dumps({"persona_anios_ventana": 80, "eventos_ventana": 2}), encoding="utf-8")
    work, out = tmp_path / "work", tmp_path / "out"
    args = [
        str(raw),
        str(xw),
        "d.csv",
        "g.csv",
        "t.json",
        "test.json",
        str(resumen),
        str(main_coef),
        str(work),
        str(out),
    ]
    assert ab.main(args) == 0
    assert seen["frame_args"] == ("d.csv", "g.csv", "t.json", "test.json", ab.p4.CORE, False)
    assert seen["coef"][1:] == (ab.p4.CORE, work / "coef")
    summary = json.loads((out / "sin_reagregar_resumen.json").read_text(encoding="utf-8"))
    assert summary == {
        "persona_anios": 86,
        "eventos": 3,
        "celdas": summary["celdas"],
        "celdas_desarrollo": seen["coef"][0],
        "persona_anios_ventana": 80,
        "eventos_ventana": 2,
        "coef_convergio": True,
        "tamano_se_sostiene": True,
    }
    assert capsys.readouterr().out == json.dumps(summary, sort_keys=True) + "\n"
    comp = pd.read_csv(out / "sin_reagregar_comparacion.csv")
    assert list(comp.columns) == ab.COLUMNS
    assert len(comp) == 5
    assert len(pd.read_csv(out / "sin_reagregar_coeficientes.csv")) == 6
    assert (work / "cells_sin.parquet").exists()
    resumen.write_text(json.dumps({"persona_anios_ventana": 81, "eventos_ventana": 2}), encoding="utf-8")
    with pytest.raises(ValueError, match="risk set differs"):
        ab.main(args)
    with pytest.raises(ValueError, match="10 arguments"):
        ab.main(args[:9])
