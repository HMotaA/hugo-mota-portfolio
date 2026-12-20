"""Tests for src/emigrant_years.py (M8 T-804a, B-078). Synthetic emigration files only; no 2018 row is read."""

import json
from pathlib import Path

import pandas as pd
import pytest

from src import emigrant_years as ey

HEADER = "DEPARTAMENTO,MUNICIPIO,COD_MUNICIPIO,ZONA,AREA,NUM_VIVIENDA,NUM_HOGAR,ID_EMIGRACION,PEI3,PEI4,PEI5"


def write(tmp: Path, years_by_dept: dict[int, list[int]]) -> Path:
    """Write a file with one row per emigrant, in the 2018 file's column layout, with a byte-order mark."""
    rows = [HEADER]
    n = 0
    for dept, years in years_by_dept.items():
        for year in years:
            n += 1
            rows.append(f"{dept},{dept * 100 + 1},{dept * 100 + 1},1,1,{n},1,{n},1,30,{year}")
    path = tmp / "migracion.csv"
    path.write_text("\ufeff" + "\n".join(rows) + "\n", encoding="utf-8")
    return path


def table(counts: dict[tuple[int, str], int], depts: list[int]) -> pd.DataFrame:
    """A count_long-shaped table with the given counts and zeros elsewhere."""
    df = pd.DataFrame([(d, a) for (d, a), k in counts.items() for _ in range(k)], columns=["departamento", "anio"])
    return ey.count_long(df, depts)


def shown(t: pd.DataFrame) -> dict[tuple[int, str], int | None]:
    """Map (departamento, anio) to the published count, None when hidden."""
    return {
        (int(r.departamento), r.anio): (None if pd.isna(r.emigrantes) else int(r.emigrantes)) for r in t.itertuples()
    }


def test_constants() -> None:
    assert ey.MIN_CELL == 10
    assert [str(y) for y in range(2008, 2019)] + ["no_declarado"] == ey.YEARS
    assert ey.LINES == [["departamento", "periodo"], ["anio"]]
    assert ey.COLUMNS == ["departamento", "anio", "periodo", "emigrantes"]


def test_period_of_boundaries() -> None:
    assert [ey.period_of(a) for a in ["2008", "2012", "2013", "2018", "no_declarado"]] == [
        "2008-2012",
        "2008-2012",
        "2013-2018",
        "2013-2018",
        "no_declarado",
    ]


def test_load_years_keeps_2008_to_2018_and_9999(tmp_path: Path) -> None:
    path = write(tmp_path, {1: [2007, 2008, 2018, 9999], 13: [1990, 2012, 2013]})
    df = ey.load_years(path)
    assert list(df.columns) == ["departamento", "anio"]
    assert df.values.tolist() == [[1, "2008"], [1, "2018"], [1, "no_declarado"], [13, "2012"], [13, "2013"]]


def test_count_long_full_grid_zeros_and_order() -> None:
    t = table({(13, "2010"): 3, (1, "no_declarado"): 2}, [13, 1])
    assert list(t.columns) == ey.COLUMNS
    assert len(t) == 2 * 12
    assert t["departamento"].tolist() == [1] * 12 + [13] * 12
    assert t["anio"].tolist()[:12] == ey.YEARS
    assert t["periodo"].tolist()[:12] == ["2008-2012"] * 5 + ["2013-2018"] * 6 + ["no_declarado"]
    s = shown(t)
    assert s[(13, "2010")] == 3
    assert s[(1, "no_declarado")] == 2
    assert s[(1, "2015")] == 0
    assert str(t["departamento"].dtype) == "int64"
    assert str(t["emigrantes"].dtype) == "int64"


def base(depts: list[int], k: int = 50) -> dict[tuple[int, str], int]:
    """Every department and year at k emigrants."""
    return {(d, a): k for d in depts for a in ey.YEARS}


def test_hide_all_shown_when_every_cell_is_large() -> None:
    t = ey.hide(table(base([1, 2]), [1, 2]))
    assert t["emigrantes"].notna().all()
    assert str(t["emigrantes"].dtype) == "Int64"


def test_hide_small_cell_and_its_period_partner_and_year_partner() -> None:
    c = base([1, 2])
    c[(1, "2009")] = 4  # under 10
    c[(1, "2011")] = 30  # smallest other cell in department 1, 2008-2012
    c[(2, "2009")] = 20  # the only other cell in the 2009 column
    s = shown(ey.hide(table(c, [1, 2])))
    hidden = sorted(k for k, v in s.items() if v is None)
    # 2009 column: (1, 2009) hidden, so (2, 2009) goes; then department 2, 2008-2012 has one hidden cell: its
    # smallest other cell (first in row order on a tie: 2008) goes; then the 2008 column has one hidden cell...
    assert (1, "2009") in hidden
    assert (1, "2011") in hidden
    assert (2, "2009") in hidden
    for d in (1, 2):
        for p in ("2008-2012", "2013-2018"):
            n_hidden = sum(1 for (dd, a), v in s.items() if dd == d and ey.period_of(a) == p and v is None)
            assert n_hidden != 1
    for a in ey.YEARS:
        assert sum(1 for (dd, aa), v in s.items() if aa == a and v is None) != 1


def test_hide_tie_takes_first_in_row_order() -> None:
    c = base([1, 2, 3])
    c[(1, "2014")] = 9
    c[(1, "2013")] = 40
    c[(1, "2016")] = 40
    c[(2, "2014")] = 12
    c[(3, "2014")] = 12
    s = shown(ey.hide(table(c, [1, 2, 3])))
    assert s[(1, "2013")] is None
    assert s[(1, "2016")] == 40
    assert s[(2, "2014")] is None
    assert s[(3, "2014")] == 12


def test_hide_not_declared_alone_in_its_period_needs_a_column_partner() -> None:
    c = base([1, 2])
    c[(1, "no_declarado")] = 3
    c[(2, "no_declarado")] = 15
    s = shown(ey.hide(table(c, [1, 2])))
    assert s[(1, "no_declarado")] is None
    assert s[(2, "no_declarado")] is None
    assert all(v is not None for (d, a), v in s.items() if a != "no_declarado")


def test_hide_does_not_change_its_input() -> None:
    t = table({(1, "2010"): 3}, [1])
    before = t.copy()
    ey.hide(t)
    pd.testing.assert_frame_equal(t, before)


def test_main_writes_all_22_departments(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write(tmp_path, {1: [2010] * 12 + [9999] * 11, 22: [2015] * 3})
    out = tmp_path / "out" / "t.csv"
    assert ey.main([str(path), str(out)]) == 0
    t = pd.read_csv(out, dtype={"anio": str})
    assert list(t.columns) == ey.COLUMNS
    assert sorted(t["departamento"].unique().tolist()) == list(range(1, 23))
    assert len(t) == 22 * 12
    summary = json.loads(capsys.readouterr().out)
    assert summary == {"emigrantes": 26, "celdas": 264, "celdas_ocultas": int(t["emigrantes"].isna().sum())}
    row = t[(t["departamento"] == 1) & (t["anio"] == "2010")]
    assert row["emigrantes"].tolist() == [12]


def test_main_rejects_wrong_argument_count() -> None:
    with pytest.raises(ValueError, match="usage: emigrant_years"):
        ey.main(["only-one"])


def no_single_hidden_line(s: dict[tuple[int, str], int | None]) -> bool:
    """True when no department-period group and no year column holds exactly one hidden cell."""
    lines: dict[tuple[str, ...], int] = {}
    for (d, a), v in s.items():
        for key in ((str(d), ey.period_of(a)), (a,)):
            lines[key] = lines.get(key, 0) + (v is None)
    return all(n != 1 for n in lines.values())


def test_hide_keeps_a_cell_of_exactly_ten() -> None:
    c = base([1, 2])
    c[(1, "2010")] = 10
    s = shown(ey.hide(table(c, [1, 2])))
    assert s[(1, "2010")] == 10
    assert all(v is not None for v in s.values())


def test_hide_repeats_until_no_line_has_one_hidden_cell() -> None:
    c = base([1, 2, 3])
    c[(1, "2009")] = 4
    c[(1, "2011")] = 30
    c[(2, "2009")] = 20
    c[(3, "2011")] = 25
    s = shown(ey.hide(table(c, [1, 2, 3])))
    assert s[(1, "2009")] is None
    assert s[(1, "2011")] is None
    assert s[(2, "2009")] is None
    assert s[(3, "2011")] is None
    assert no_single_hidden_line(s)
