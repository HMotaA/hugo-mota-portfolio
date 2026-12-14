"""Data contract for the 2018 microdata used by Parts 3 and 4 (audit 3.2). National aggregate queries only.

The raw files stay outside the repo (D-03), so this test runs only where they are (the owner's Mac; the gate runs
there). Hashes and counts are written by hand from the audit of 2026-12-13, never by a script.
"""

import hashlib
from pathlib import Path

import pytest

duckdb = pytest.importorskip("duckdb")

RAW = Path.home() / "Documents/Datos Guatemala/db_csv_"
FILES = {
    "PERSONA - BDP.csv": "c202561e82a5931bd4ffc6b1320659f313990b0311b4843b9ca7943d95a2c4df",
    "HOGAR_BDP.csv": "acefbcc15c8b859eded4b8bc0101bde5c6c513a4dcdd57dcfab325dcc84ceef2",
    "MIGRACION_BDP.csv": "b864f7c65c38735aa75bb30c37366fcb7889a1a86cbad1378572911e48f2c88a",
    "VIVIENDA_BDP.csv": "235f0e8f1d3f95c06553a38c2c5c1ad67b5565b2f3fe97bafbe2898235f0005f",
}
OPTS = "all_varchar=true, header=true, quote='\"', escape='\"', delim=','"

pytestmark = pytest.mark.skipif(not all((RAW / f).exists() for f in FILES), reason="2018 microdata not on this machine")


@pytest.fixture(scope="module")
def con() -> "duckdb.DuckDBPyConnection":
    """Load the few columns the audit needs into an in-memory DuckDB."""
    c = duckdb.connect()
    c.execute(f"""CREATE TABLE p AS SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
        trim(NUM_HOGAR)::INT hog, trim(AREA) area, trim(PCP5) pcp5, trim(PCP6) pcp6, trim(PCP7)::INT age,
        trim(PCP12) pcp12, trim(PCP15) pcp15, trim(PCP17_A) pcp17a
        FROM read_csv('{RAW / "PERSONA - BDP.csv"}', {OPTS})""")
    c.execute(f"""CREATE TABLE h AS SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
        trim(NUM_HOGAR)::INT hog, trim(PEI1) pei1, try_cast(trim(PEI2) AS INT) pei2,
        try_cast(trim(PEI2_E) AS INT) pei2e, trim(TOTAL_PERS)::INT tot
        FROM read_csv('{RAW / "HOGAR_BDP.csv"}', {OPTS})""")
    c.execute(f"""CREATE TABLE m AS SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
        trim(NUM_HOGAR)::INT hog, trim(PEI3) sex, trim(PEI4)::INT age, trim(PEI5)::INT yr
        FROM read_csv('{RAW / "MIGRACION_BDP.csv"}', {OPTS})""")
    return c


def one(c: "duckdb.DuckDBPyConnection", sql: str) -> tuple:
    """First row of a query."""
    return c.execute(sql).fetchone()


@pytest.mark.parametrize("name", sorted(FILES))
def test_hashes(name: str) -> None:
    """Each file is the one audited (three differ from INE's listing; content checked, D-02 and D-23)."""
    h = hashlib.sha256()
    with (RAW / name).open("rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    assert h.hexdigest() == FILES[name]


def test_counts(con: "duckdb.DuckDBPyConnection") -> None:
    """Rows equal INE's published totals; men and women equal table A1."""
    assert one(con, "SELECT count(*) FROM p") == (14_901_286,)
    assert one(con, "SELECT count(*) FILTER (WHERE pcp6='1'), count(*) FILTER (WHERE pcp6='2') FROM p") == (
        7_223_096, 7_678_190)
    assert one(con, "SELECT count(*) FROM h") == (3_275_931,)
    assert one(con, "SELECT count(*) FROM m") == (242_203,)


def test_household_keys(con: "duckdb.DuckDBPyConnection") -> None:
    """Every private person is in a household; only PCP5 = 15 (collective, street) is not; one head each."""
    assert one(con, """SELECT count(*) FILTER (WHERE pcp5 <> '15'), count(*) FILTER (WHERE pcp5 = '15') FROM p
        WHERE NOT EXISTS (SELECT 1 FROM h WHERE h.mun=p.mun AND h.viv=p.viv AND h.hog=p.hog)""") == (0, 43_752)
    assert one(con, """SELECT count(*) FILTER (WHERE heads <> 1 OR n <> tot), count(*) FROM h JOIN
        (SELECT mun, viv, hog, count(*) n, count(*) FILTER (WHERE pcp5='1') heads FROM p WHERE pcp5 <> '15'
         GROUP BY ALL) USING (mun, viv, hog)""") == (0, 3_275_931)


def test_emigrant_counts(con: "duckdb.DuckDBPyConnection") -> None:
    """PEI2_E equals the emigrant rows of each household; unlisted emigrants as in D-09."""
    assert one(con, """SELECT count(*) FROM h LEFT JOIN (SELECT mun, viv, hog, count(*) k FROM m GROUP BY ALL)
        USING (mun, viv, hog) WHERE coalesce(pei2e, 0) <> coalesce(k, 0)""") == (0,)
    assert one(con, "SELECT count(*), sum(pei2 - coalesce(pei2e, 0)) FROM h WHERE pei2 > coalesce(pei2e, 0)") == (
        30_076, 58_866)
    assert one(con, "SELECT count(*) FROM h WHERE pei1 = '1' AND coalesce(pei2e, 0) = 0") == (27_212,)


def test_codes(con: "duckdb.DuckDBPyConnection") -> None:
    """Every code used by Parts 3 and 4 is in the official dictionary; blanks only where the question skips."""
    ok = {
        "area": {"1", "2"}, "pcp5": {str(i) for i in range(1, 16)}, "pcp6": {"1", "2"},
        "pcp12": {str(i) for i in range(1, 7)}, "pcp15": {str(i) for i in range(1, 29)} | {"98", ""},
        "pcp17a": {str(i) for i in range(1, 8)} | {""},
    }
    for col, allowed in ok.items():
        seen = {r[0] for r in con.execute(f"SELECT DISTINCT coalesce({col}, '') FROM p").fetchall()}
        assert seen <= allowed, (col, seen - allowed)
    # PCP15 and PCP17_A are asked from age 4: blank exactly for ages 0-3.
    assert one(con, """SELECT count(*) FILTER (WHERE (coalesce(pcp15,'')='') <> (age < 4)),
        count(*) FILTER (WHERE (coalesce(pcp17a,'')='') <> (age < 4)) FROM p""") == (0, 0)
    assert one(con, "SELECT min(age), max(age) FROM p") == (0, 124)
    assert {r[0] for r in con.execute("SELECT DISTINCT sex FROM m").fetchall()} == {"1", "2"}
    assert one(con, "SELECT min(age), max(age), count(*) FILTER (WHERE age >= 90) FROM m") == (0, 106, 38)
    years = {r[0] for r in con.execute("SELECT DISTINCT yr FROM m").fetchall()}
    assert years == set(range(2002, 2019)) | {9999}
