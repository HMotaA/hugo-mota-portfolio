"""Acceptance tests for src/rebuild.py (brief B-021): the 2008 household rebuild shared by Parts 3 and 4.

The fixture is 11 households worked out by hand; each sits on a boundary the code must get right (age 9 vs 10, 24 vs
25, 59 vs 60, 2 children vs 3, departure 2007 vs 2008, 9999, an emigrant aged 0 or −2 at the year, PCP15 22 vs 23,
a tie in identity broken by the head, a household empty in 2008, a crosswalk child municipality, a person in a
collective dwelling).
"""

from pathlib import Path

import duckdb
import pandas as pd
import pytest

from src import rebuild

ROOT = Path(__file__).resolve().parents[1]
RAW = Path.home() / "Documents/Datos Guatemala/db_csv_"

P_HEAD = "DEPARTAMENTO,MUNICIPIO,NUM_VIVIENDA,NUM_HOGAR,PCP5,PCP6,PCP7,PCP12,PCP15,PCP17_A"
# (mun, viv, pcp5, age, pcp12, pcp15, pcp17a)
PEOPLE = [
    (101, 1, 1, 40, 1, 10, 3), (101, 1, 2, 38, 1, 25, 4), (101, 1, 3, 10, 5, 25, 3),
    (101, 1, 15, 50, 5, 25, 3),
    (101, 2, 1, 59, 1, 23, 1), (101, 2, 3, 25, 1, 25, 2), (101, 2, 3, 24, 1, 25, 7), (101, 2, 3, 9, 1, 22, 2),
    (101, 2, 3, 8, 1, 22, 2),
    (101, 3, 1, 70, 5, 25, 5), (101, 3, 2, 69, 5, 25, 7),
    (514, 1, 1, 8, 2, 24, 2),
    *[(101, 4, 1 if i == 0 else 3, 30, 5, 25, 4) for i in range(7)],
    *[(101, 5, 1 if i == 0 else 2, 40, 1, 22, 3) for i in range(3)], *[(101, 5, 3, 9, 1, 22, 2) for _ in range(3)],
    (101, 6, 1, 45, 5, 25, 3),
    (101, 7, 1, 35, 1, 23, 4),
    (101, 8, 1, 40, 5, 25, 4), (101, 8, 3, 30, 1, 10, 4), (101, 8, 3, 9, 1, 10, 2),
    (101, 9, 1, 35, 5, 25, 3), (101, 9, 3, 20, 5, 25, 3),
    (101, 10, 1, 50, 5, 25, 3), (101, 10, 2, 60, 5, 25, 3),
]
H_HEAD = "DEPARTAMENTO,MUNICIPIO,NUM_VIVIENDA,NUM_HOGAR,AREA,PEI1,PEI2,PEI2_E"
# (mun, viv, area, pei1, pei2, pei2e); blank written as " " like the raw file
HOUSEHOLDS = [(101, 1, 1, 1, 2, 2), (101, 2, 2, 1, 1, 1), (101, 3, 1, 1, 3, 2), (514, 1, 2, 2, " ", " "),
              (101, 4, 1, 1, 1, 1), (101, 5, 2, 2, " ", " "), (101, 6, 1, 1, 1, 1), (101, 7, 2, 2, " ", " "),
              (101, 8, 1, 2, " ", " "), (101, 9, 2, 2, " ", " "), (101, 10, 2, 1, 2, 1)]
M_HEAD = "DEPARTAMENTO,MUNICIPIO,NUM_VIVIENDA,NUM_HOGAR,PEI3,PEI4,PEI5"
# (mun, viv, sex, age at departure, year)
EMIGRANTS = [(101, 1, 1, 20, 2008), (101, 1, 1, 18, 2007), (101, 2, 1, 30, 9999), (101, 3, 2, 2, 2012),
             (101, 3, 1, 3, 2010), (101, 4, 1, 25, 2018), (101, 6, 1, 30, 2007), (101, 10, 1, 22, 2005)]

# version, muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted, hogares
EXPECTED = [
    ("2008", 101, 1, 1, 1, "3-4", "1-2", "0", 3, 1, 1, 0, 1),
    ("2008", 101, 1, 2, 2, "3-4", "0", "0", 1, 0, 1, 0, 1),
    ("2008", 101, 1, 1, 3, "3-4", "1-2", "1+", 3, 1, 1, 1, 1),
    ("2008", 507, 5, 2, 4, "0", "0", "0", 9, 0, 0, 0, 1),
    ("2008", 101, 1, 1, 3, "7+", "0", "0", 3, 1, 1, 0, 1),
    ("2008", 101, 1, 2, 1, "3-4", "0", "0", 2, 0, 0, 0, 1),
    ("2008", 101, 1, 1, 3, "1-2", "0", "0", 2, 0, 0, 0, 1),
    ("2008", 101, 1, 2, 4, "1-2", "0", "0", 3, 0, 0, 0, 1),
    ("2008", 101, 1, 1, 3, "1-2", "0", "0", 3, 0, 0, 0, 1),
    ("2008", 101, 1, 2, 3, "1-2", "0", "0", 2, 0, 0, 0, 1),
    ("2008", 101, 1, 2, 3, "1-2", "0", "0", 2, 0, 1, 1, 1),
    ("2018", 101, 1, 1, 1, "3-4", "0", "0", 3, 1, 1, 0, 1),
    ("2018", 101, 1, 2, 2, "5-6", "1-2", "0", 1, 0, 1, 0, 1),
    ("2018", 101, 1, 1, 3, "1-2", "0", "1+", 3, 1, 1, 1, 1),
    ("2018", 507, 5, 2, 4, "1-2", "1-2", "0", 9, 0, 0, 0, 1),
    ("2018", 101, 1, 1, 3, "7+", "0", "0", 3, 1, 1, 0, 1),
    ("2018", 101, 1, 2, 1, "5-6", "3+", "0", 2, 0, 0, 0, 1),
    ("2018", 101, 1, 1, 3, "1-2", "0", "0", 2, 0, 0, 0, 1),
    ("2018", 101, 1, 2, 4, "1-2", "0", "0", 3, 0, 0, 0, 1),
    ("2018", 101, 1, 1, 3, "3-4", "1-2", "0", 3, 0, 0, 0, 1),
    ("2018", 101, 1, 2, 3, "1-2", "0", "0", 2, 0, 0, 0, 1),
    ("2018", 101, 1, 2, 3, "1-2", "0", "1+", 2, 0, 1, 1, 1),
]


def _write(path: Path, head: str, rows: list[str]) -> None:
    """Write a CSV with CRLF line ends, like the raw files."""
    path.write_text("\r\n".join([head, *rows]) + "\r\n", encoding="utf-8")


@pytest.fixture
def con(tmp_path: Path) -> duckdb.DuckDBPyConnection:
    """Load the hand-built fixture through rebuild.load and build every table."""
    _write(tmp_path / "PERSONA - BDP.csv", P_HEAD,
           [f"{m // 100},{m},{v},1,{r},1,{a},{e},{lang},{s}" for m, v, r, a, e, lang, s in PEOPLE])
    _write(tmp_path / "HOGAR_BDP.csv", H_HEAD,
           [f"{m // 100},{m},{v},1,{ar},{p1},{p2},{p2e}" for m, v, ar, p1, p2, p2e in HOUSEHOLDS])
    _write(tmp_path / "MIGRACION_BDP.csv", M_HEAD, [f"{m // 100},{m},{v},1,{s},{a},{y}" for m, v, s, a, y in EMIGRANTS])
    xw = tmp_path / "xw.csv"
    xw.write_text("cod_2018,municipio_2018,cod_padre_2018\n514,Sipacate,507\n", encoding="utf-8")
    c = duckdb.connect()
    rebuild.load(c, tmp_path, xw)
    rebuild.household_traits(c)
    rebuild.members_at(c)
    return c


def test_constants() -> None:
    """Window and output columns."""
    assert (rebuild.FIRST, rebuild.LAST) == (2008, 2018)
    assert rebuild.COLUMNS == ["version", "muni_2002", "dep", "area", "ident", "size_b", "kids_b", "old_b", "school",
                               "any08", "upper", "unlisted", "hogares"]


def test_collective_people_dropped(con: duckdb.DuckDBPyConnection) -> None:
    """PCP5 = 15 never enters p."""
    assert con.execute("SELECT count(*), count(*) FILTER (WHERE pcp5 = 15) FROM p").fetchone() == (len(PEOPLE) - 1, 0)


def test_traits(con: duckdb.DuckDBPyConnection) -> None:
    """Identity (tie → head; only ages 10+), schooling (ages 25+), flags and the crosswalk, per household."""
    got = con.execute("""SELECT mun, viv, muni_2002, dep, area, ident, school, any08, upper, unlisted FROM ht
        ORDER BY mun, viv""").fetchall()
    assert got == [
        (101, 1, 101, 1, 1, 1, 3, 1, 1, 0), (101, 2, 101, 1, 2, 2, 1, 0, 1, 0), (101, 3, 101, 1, 1, 3, 3, 1, 1, 1),
        (101, 4, 101, 1, 1, 3, 3, 1, 1, 0), (101, 5, 101, 1, 2, 1, 2, 0, 0, 0), (101, 6, 101, 1, 1, 3, 2, 0, 0, 0),
        (101, 7, 101, 1, 2, 4, 3, 0, 0, 0), (101, 8, 101, 1, 1, 3, 3, 0, 0, 0), (101, 9, 101, 1, 2, 3, 2, 0, 0, 0),
        (101, 10, 101, 1, 2, 3, 2, 0, 1, 1), (514, 1, 507, 5, 2, 4, 9, 0, 0, 0),
    ]


def test_members_by_year(con: duckdb.DuckDBPyConnection) -> None:
    """Household 101-3 in 2008, 2010 and 2011: an emigrant aged 0 at the year counts; one gone the year before not."""
    got = con.execute("SELECT t, size, kids, old FROM hy WHERE mun = 101 AND viv = 3 ORDER BY t").fetchall()
    assert len(got) == 11 and [g[0] for g in got] == list(range(2008, 2019))
    assert got[0] == (2008, 3, 1, 1)
    assert got[2] == (2010, 4, 2, 2)
    assert got[3] == (2011, 3, 1, 2)
    assert got[10] == (2018, 2, 0, 2)
    assert con.execute("SELECT count(*) FROM hy WHERE mun = 514 AND t = 2008").fetchone() == (0,)
    # 101-9: a member aged 20 in 2018 is 10 in 2008, not a child
    assert con.execute("SELECT size, kids FROM hy WHERE mun = 101 AND viv = 9 AND t = 2008").fetchone() == (2, 0)


def test_pattern_counts(con: duckdb.DuckDBPyConnection) -> None:
    """Both versions, every column, sorted by all keys, int64 except the three bands."""
    df = rebuild.pattern_counts(con)
    want = pd.DataFrame(EXPECTED, columns=rebuild.COLUMNS).sort_values(rebuild.COLUMNS[:-1]).reset_index(drop=True)
    assert list(df.columns) == rebuild.COLUMNS
    assert df.astype(str).values.tolist() == want.astype(str).values.tolist()
    assert all(df[c].dtype == "int64" for c in rebuild.COLUMNS if c not in ("version", "size_b", "kids_b", "old_b"))


def test_main_writes(tmp_path: Path, con: duckdb.DuckDBPyConnection, capsys: pytest.CaptureFixture[str]) -> None:
    """The CLI writes the same table and prints the household total per version."""
    raw = tmp_path
    out = tmp_path / "o" / "pat.csv"
    assert rebuild.main([str(raw), str(tmp_path / "xw.csv"), str(out)]) == 0
    assert capsys.readouterr().out.strip() == "{'2008': 11, '2018': 11}"
    df = pd.read_csv(out, dtype={"version": str, "size_b": str, "kids_b": str, "old_b": str})
    assert len(df) == 22 and df["hogares"].sum() == 22


@pytest.mark.skipif(not (RAW / "PERSONA - BDP.csv").exists(), reason="2018 microdata not on this machine")
def test_real_data_ties_out() -> None:
    """On the real files: every household in both versions; flags per development municipality equal Part 1's target."""
    c = duckdb.connect()
    rebuild.load(c, RAW, ROOT / "data/crosswalk/crosswalk_2018_to_2002.csv")
    rebuild.household_traits(c)
    rebuild.members_at(c)
    df = rebuild.pattern_counts(c)
    assert df.groupby("version")["hogares"].sum().to_dict() == {"2008": 3_275_931, "2018": 3_275_931}
    dev = pd.read_csv(ROOT / "data/derived/dataset_dev.csv").set_index("muni_2002")
    for version in ("2008", "2018"):
        g = df[df["version"] == version]
        a = g.assign(e=g["any08"] * g["hogares"], u=g["upper"] * g["hogares"]).groupby("muni_2002")[
            ["hogares", "e", "u"]].sum().loc[dev.index]
        assert (a["hogares"] == dev["hogares"]).all()
        assert (a["e"] == dev["hogares_emig_2008_2018"]).all()
        assert (a["u"] == dev["hogares_emig_cota_sup"]).all()


def test_identity_counts_a_member_aged_exactly_10() -> None:
    """Head Ladino, two Mayan-speaking members of 10: they are the majority. At 9 they do not count."""
    for age, ident in ((10, 1), (9, 3)):
        c = duckdb.connect()
        c.execute("""CREATE TABLE h AS SELECT 101 mun, 1 viv, 1 hog, 101 muni_2002, 1 dep, 1 area, 2 pei1, 0 pei2,
            0 pei2e""")
        c.execute("CREATE TABLE p (mun INT, viv INT, hog INT, pcp5 INT, age INT, pcp12 INT, pcp15 INT, pcp17a INT)")
        c.executemany("INSERT INTO p VALUES (101, 1, 1, ?, ?, ?, ?, 3)", [(1, 40, 5, 25), *[(3, age, 1, 10)] * 2])
        c.execute("CREATE TABLE m (mun INT, viv INT, hog INT, sex INT, age INT, yr INT)")
        rebuild.household_traits(c)
        assert c.execute("SELECT ident FROM ht").fetchall() == [(ident,)]
