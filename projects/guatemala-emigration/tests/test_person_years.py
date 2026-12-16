"""Acceptance tests for src/person_years.py (brief B-028): Part 4 person-year cells and the year-9999 imputation.

Fixture, worked out by hand (design-part4 step 3):
- H1 (101, urban, Ladino): head 30 (11 person-years); child 5 (never 10 in the window); emigrant 25 in 2010
  (2008-2010, event in 2010). 14 person-years, 1 event.
- H2 (101, rural, Maya Mayan-speaking): head 59 (49-59, 11); person 60 (50-60: 2018 out, 10); person 19 (9-19: 2008
  out, 10); person 9 (never); a collective member (PCP5 15, out). Emigrants: 60 in 2015 (53-59 in 2008-2014, no
  event: 60 at departure); 9 in 2012 (no rows, a child at home); 30 in 2007 (no rows); 20 in 9999 (no rows in run a).
  38 person-years, 0 events.
- H3 (514 -> 507, urban, other identity, unlisted): head 40 (11); emigrant 18 in 2018 (10-18 in 2010-2018, event in
  2018); emigrant 15 in 9999. 20 person-years, 1 event.
- H4 (102, urban): head 35 (11); emigrant 40 in 9999; municipality 102 has no declared year (national fallback).
Run (a): 83 person-years, 2 events.
"""

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

from src import person_years as pyr
from src import rebuild

P_HEAD = "DEPARTAMENTO,MUNICIPIO,NUM_VIVIENDA,NUM_HOGAR,PCP5,PCP6,PCP7,PCP12,PCP15,PCP17_A"
# (mun, viv, pcp5, sex, age, pcp12, pcp15, pcp17a)
PEOPLE = [(101, 1, 1, 1, 30, 5, 25, 4), (101, 1, 3, 2, 5, 5, 25, 1),
          (101, 2, 1, 2, 59, 1, 10, 1), (101, 2, 3, 2, 60, 1, 10, 1), (101, 2, 3, 1, 19, 1, 10, 3),
          (101, 2, 3, 1, 9, 1, 10, 2), (101, 2, 15, 1, 40, 1, 10, 7),
          (514, 1, 1, 1, 40, 2, 24, 3),
          (102, 1, 1, 1, 35, 5, 25, 4)]
H_HEAD = "DEPARTAMENTO,MUNICIPIO,NUM_VIVIENDA,NUM_HOGAR,AREA,PEI1,PEI2,PEI2_E"
HOUSEHOLDS = [(101, 1, 1, 1, 1, 1), (101, 2, 2, 1, 4, 4), (514, 1, 1, 1, 3, 2), (102, 1, 1, 1, 1, 1)]
M_HEAD = "DEPARTAMENTO,MUNICIPIO,NUM_VIVIENDA,NUM_HOGAR,PEI3,PEI4,PEI5"
# (mun, viv, sex, age at departure, year)
EMIGRANTS = [(101, 1, 1, 25, 2010), (101, 2, 1, 60, 2015), (101, 2, 2, 9, 2012), (101, 2, 1, 30, 2007),
             (101, 2, 1, 20, 9999), (514, 1, 2, 18, 2018), (514, 1, 1, 15, 9999), (102, 1, 1, 40, 9999)]


def _write(path: Path, head: str, rows: list[str]) -> None:
    """Write a CSV with CRLF line ends, like the raw files."""
    path.write_text("\r\n".join([head, *rows]) + "\r\n", encoding="utf-8")


def _raw(tmp_path: Path) -> tuple[Path, Path]:
    """Write the three raw files and the crosswalk; return (raw folder, crosswalk)."""
    _write(tmp_path / "PERSONA - BDP.csv", P_HEAD,
           [f"{m // 100},{m},{v},1,{r},{sx},{a},{e},{lang},{s}" for m, v, r, sx, a, e, lang, s in PEOPLE])
    _write(tmp_path / "HOGAR_BDP.csv", H_HEAD,
           [f"{m // 100},{m},{v},1,{ar},{p1},{p2},{p2e}" for m, v, ar, p1, p2, p2e in HOUSEHOLDS])
    _write(tmp_path / "MIGRACION_BDP.csv", M_HEAD, [f"{m // 100},{m},{v},1,{s},{a},{y}" for m, v, s, a, y in EMIGRANTS])
    xw = tmp_path / "xw.csv"
    xw.write_text("cod_2018,municipio_2018,cod_padre_2018\n514,Sipacate,507\n", encoding="utf-8")
    return tmp_path, xw


@pytest.fixture
def con(tmp_path: Path) -> duckdb.DuckDBPyConnection:
    """Load the fixture as main does, up to the 2008-2018 household table."""
    raw, xw = _raw(tmp_path)
    c = duckdb.connect()
    rebuild.load(c, raw, xw)
    rebuild.household_traits(c)
    c.execute("CREATE OR REPLACE TABLE m0 AS SELECT * FROM m")
    rebuild.members_at(c)
    return c


def test_constants_and_seed() -> None:
    """Part 4 seed base, ages, imputations, cell key; seeds are children of stream 0."""
    assert (pyr.SEED, pyr.AGE_MIN, pyr.AGE_MAX, pyr.N_IMP) == (20261209, 10, 59, 20)
    assert pyr.CELL == ["dep", "muni_2002", "sex", "age_b", "t", "area", "ident", "size_b", "kids_b", "school",
                        "unlisted"]
    want = np.random.SeedSequence(20261209).spawn(3)[0].spawn(20)[7].generate_state(1)[0]
    assert pyr.seed4(0, 7, 20) == int(want)
    assert pyr.seed4(1, 7, 20) != pyr.seed4(0, 7, 20)


def test_cells_totals(con: duckdb.DuckDBPyConnection) -> None:
    """Run (a): 83 person-years, 2 events; per household as worked out in the module docstring."""
    tot = pyr.cells(con)
    assert tot == {"persona_anios": 83, "eventos": 2, "celdas": con.execute("SELECT count(*) FROM c").fetchone()[0]}
    by = con.execute("SELECT muni_2002, area, sum(py), sum(ev) FROM c GROUP BY ALL ORDER BY ALL").fetchall()
    assert by == [(101, 1, 14, 1), (101, 2, 38, 0), (102, 1, 11, 0), (507, 1, 20, 1)]
    cols = [r[0] for r in con.execute("DESCRIBE c").fetchall()]
    assert cols == [*pyr.CELL, "py", "ev"]


def test_cells_pinned_rows(con: duckdb.DuckDBPyConnection) -> None:
    """H2 in 2008 and 2013: age bands, rebuilt size and children (emigrants back in), traits."""
    pyr.cells(con)
    q = """SELECT sex, age_b, size_b, kids_b, ident, school, unlisted, py, ev FROM c
           WHERE muni_2002 = 101 AND area = 2 AND t = ? ORDER BY ALL"""
    assert con.execute(q, [2008]).fetchall() == [(1, 50, "5-6", "1-2", 1, 1, 0, 1, 0),
                                                 (2, 45, "5-6", "1-2", 1, 1, 0, 1, 0),
                                                 (2, 50, "5-6", "1-2", 1, 1, 0, 1, 0)]
    assert con.execute(q, [2013]).fetchall() == [(1, 10, "5-6", "1-2", 1, 1, 0, 1, 0),
                                                 (1, 55, "5-6", "1-2", 1, 1, 0, 1, 0),
                                                 (2, 50, "5-6", "1-2", 1, 1, 0, 1, 0),
                                                 (2, 55, "5-6", "1-2", 1, 1, 0, 1, 0)]
    # 2018: head 59 and person 19 in; person 60 out; person 9 is a child at home
    assert con.execute(q, [2018]).fetchall() == [(1, 15, "3-4", "1-2", 1, 1, 0, 1, 0),
                                                 (2, 55, "3-4", "1-2", 1, 1, 0, 1, 0)]
    h3 = con.execute("""SELECT t, sex, age_b, size_b, ident, school, unlisted, ev FROM c WHERE muni_2002 = 507
        AND t IN (2009, 2010, 2018) ORDER BY ALL""").fetchall()
    assert h3 == [(2009, 1, 30, "1-2", 4, 2, 1, 0), (2010, 1, 30, "1-2", 4, 2, 1, 0), (2010, 2, 10, "1-2", 4, 2, 1, 0),
                  (2018, 1, 40, "1-2", 4, 2, 1, 0), (2018, 2, 15, "1-2", 4, 2, 1, 1)]
    # H1 men: head and emigrant share band 20-24 in 2008-2009 (one cell, 2 person-years), split in 2010; the child is
    # born in 2013
    h1 = con.execute("""SELECT t, age_b, size_b, kids_b, py, ev FROM c WHERE muni_2002 = 101 AND area = 1 AND sex = 1
        ORDER BY t, age_b""").fetchall()
    assert h1[:6] == [(2008, 20, "1-2", "0", 2, 0), (2009, 20, "1-2", "0", 2, 0), (2010, 20, "1-2", "0", 1, 0),
                      (2010, 25, "1-2", "0", 1, 1), (2011, 20, "1-2", "0", 1, 0), (2012, 20, "1-2", "0", 1, 0)]
    assert [r[2:4] for r in h1[6:]] == [("1-2", "1-2")] * 6


def _added(year: int, age: int) -> tuple[int, int]:
    """Person-years and events one emigrant adds, enumerated year by year (independent of the SQL)."""
    rows = [t for t in range(2008, 2019) if t <= year and 10 <= age - (year - t) <= 59]
    return len(rows), int(2008 <= year <= 2018 and 10 <= age <= 59)


def test_impute(con: duckdb.DuckDBPyConnection) -> None:
    """Draw order, municipality distribution, national fallback, and the cells that follow."""
    info = pyr.impute(con, np.random.default_rng(5))
    u = np.random.default_rng(5).random(3)
    years = np.arange(2002, 2019)
    muni101 = np.isin(years, [2007, 2010, 2012, 2015]).astype(float)
    national = muni101 + (years == 2018)
    want = [years[np.searchsorted(np.cumsum(w) / w.sum(), x, side="right")]
            for w, x in zip([muni101, national, (years == 2018).astype(float)], u, strict=True)]
    got = con.execute("SELECT mun, age, yr FROM m WHERE (mun, viv, sex, age) IN ((101, 2, 1, 20), (102, 1, 1, 40),"
                      " (514, 1, 1, 15)) ORDER BY mun").fetchall()
    assert [r[2] for r in got] == [want[0], want[1], want[2]] and want[2] == 2018
    assert con.execute("SELECT count(*), count(*) FILTER (WHERE yr = 9999) FROM m").fetchone() == (8, 0)
    assert info == {"en_ventana": sum(2008 <= y <= 2018 for y in want), "sin_distribucion": 1}
    rebuild.members_at(con)
    tot = pyr.cells(con)
    add = [_added(y, a) for y, a in zip(want, [20, 40, 15], strict=True)]
    assert tot["persona_anios"] == 83 + sum(p for p, _ in add) and tot["eventos"] == 2 + sum(e for _, e in add)
    h3 = con.execute("SELECT DISTINCT size_b FROM c WHERE muni_2002 = 507 AND t = 2008").fetchall()
    assert h3 == [("3-4",)]


def test_impute_order_and_window(tmp_path: Path) -> None:
    """Over 20 seeds: draws follow the stated row order, and en_ventana counts only years in 2008-2018."""
    raw, xw = _raw(tmp_path)
    years = np.arange(2002, 2019)
    muni101 = np.isin(years, [2007, 2010, 2012, 2015]).astype(float)
    dists = [muni101, muni101 + (years == 2018), (years == 2018).astype(float)]
    outside = 0
    for seed in range(20):
        c = duckdb.connect()
        rebuild.load(c, raw, xw)
        c.execute("CREATE OR REPLACE TABLE m0 AS SELECT * FROM m")
        info = pyr.impute(c, np.random.default_rng(seed))
        u = np.random.default_rng(seed).random(3)
        want = [int(years[np.searchsorted(np.cumsum(w) / w.sum(), x, side="right")])
                for w, x in zip(dists, u, strict=True)]
        got = c.execute("SELECT yr FROM m WHERE (mun, viv, sex, age) IN ((101, 2, 1, 20), (102, 1, 1, 40),"
                        " (514, 1, 1, 15)) ORDER BY mun").fetchall()
        assert [g[0] for g in got] == want
        assert info["en_ventana"] == sum(2008 <= y <= 2018 for y in want)
        outside += sum(y < 2008 for y in want)
    assert outside > 0


def test_impute_draws_vary() -> None:
    """Different seeds give different draws for a municipality with several declared years."""
    draws = set()
    for s in range(30):
        c = duckdb.connect()
        c.execute("CREATE TABLE h AS SELECT 1 mun, 1::BIGINT viv, 1 hog, 101 muni_2002")
        c.execute("""CREATE TABLE m0 AS SELECT * FROM (VALUES (1, 1::BIGINT, 1, 1, 30, 2005), (1, 1::BIGINT, 1, 1, 30,
            2016), (1, 1::BIGINT, 1, 2, 30, 9999)) v(mun, viv, hog, sex, age, yr)""")
        pyr.impute(c, np.random.default_rng(s))
        draws.add(c.execute("SELECT yr FROM m WHERE sex = 2").fetchone()[0])
    assert draws == {2005, 2016}


def test_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Writes run (a) and N_IMP imputations as parquet, a summary, and prints run (a)'s totals only."""
    monkeypatch.setattr(pyr, "N_IMP", 2)
    raw, xw = _raw(tmp_path / "raw" if (tmp_path / "raw").mkdir() is None else tmp_path)
    out = tmp_path / "out"
    assert pyr.main([str(raw), str(xw), str(out)]) == 0
    assert json.loads(capsys.readouterr().out) == {"persona_anios": 83, "eventos": 2,
                                                   "celdas": len(pd.read_parquet(out / "cells_a.parquet"))}
    summary = json.loads((out / "resumen.json").read_text(encoding="utf-8"))
    assert sorted(summary) == ["a", "b_00", "b_01"]
    for i in range(2):
        cells = pd.read_parquet(out / f"cells_b_{i:02d}.parquet")
        assert list(cells.columns) == [*pyr.CELL, "py", "ev"]
        assert summary[f"b_{i:02d}"]["persona_anios"] == cells["py"].sum()
        assert summary[f"b_{i:02d}"]["sin_distribucion"] == 1
    c = duckdb.connect()
    rebuild.load(c, raw, xw)
    rebuild.household_traits(c)
    c.execute("CREATE OR REPLACE TABLE m0 AS SELECT * FROM m")
    pyr.impute(c, np.random.default_rng(pyr.seed4(0, 1, 2)))
    rebuild.members_at(c)
    pyr.cells(c)
    pd.testing.assert_frame_equal(pd.read_parquet(out / "cells_b_01.parquet"), c.execute("SELECT * FROM c").df())
