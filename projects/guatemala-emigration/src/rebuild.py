"""Household rebuild for Parts 3 and 4 (design-part3 §3, design-part4 step 2): DuckDB over the raw 2018 CSVs."""

import csv
import sys
from pathlib import Path

import duckdb
import pandas as pd

from src.cli import arguments, need

OPTS = "all_varchar=true, header=true, quote='\"', escape='\"', delim=','"
FIRST, LAST = 2008, 2018
KEY = "mun, viv, hog"
COLUMNS = ["version", "muni_2002", "dep", "area", "ident", "size_b", "kids_b", "old_b", "school", "any08", "upper",
           "unlisted", "hogares"]


def load(con: duckdb.DuckDBPyConnection, raw: Path, crosswalk: Path) -> None:
    """Create tables p (people with PCP5 <> 15), h (households, with muni_2002 and dep) and m (listed emigrants)."""
    need(*(raw / name for name in ("PERSONA - BDP.csv", "HOGAR_BDP.csv", "MIGRACION_BDP.csv")))
    with crosswalk.open(encoding="utf-8") as f:
        parents = {int(r["cod_2018"]): int(r["cod_padre_2018"]) for r in csv.DictReader(f)}
    con.execute("CREATE OR REPLACE TABLE xw (mun INT, parent INT)")
    con.executemany("INSERT INTO xw VALUES (?, ?)", list(parents.items()))
    con.execute(f"""CREATE OR REPLACE TABLE p AS SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
        trim(NUM_HOGAR)::INT hog, trim(PCP5)::INT pcp5, trim(PCP6)::INT sex, trim(PCP7)::INT age,
        trim(PCP12)::INT pcp12, try_cast(trim(PCP15) AS INT) pcp15, try_cast(trim(PCP17_A) AS INT) pcp17a
        FROM read_csv('{raw / "PERSONA - BDP.csv"}', {OPTS}) WHERE trim(PCP5) <> '15'""")  # noqa: S608 - module constants and the raw folder's path
    con.execute(f"""CREATE OR REPLACE TABLE h AS SELECT t.mun, t.viv, t.hog, t.area, t.pei1,
        coalesce(t.pei2, 0) pei2, coalesce(t.pei2e, 0) pei2e, coalesce(xw.parent, t.mun) muni_2002,
        coalesce(xw.parent, t.mun) // 100 dep FROM (SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
        trim(NUM_HOGAR)::INT hog, trim(AREA)::INT area, try_cast(trim(PEI1) AS INT) pei1,
        try_cast(trim(PEI2) AS INT) pei2, try_cast(trim(PEI2_E) AS INT) pei2e
        FROM read_csv('{raw / "HOGAR_BDP.csv"}', {OPTS})) t LEFT JOIN xw USING (mun)""")  # noqa: S608 - module constants and the raw folder's path
    con.execute(f"""CREATE OR REPLACE TABLE m AS SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
        trim(NUM_HOGAR)::INT hog, trim(PEI3)::INT sex, trim(PEI4)::INT age, trim(PEI5)::INT yr
        FROM read_csv('{raw / "MIGRACION_BDP.csv"}', {OPTS})""")  # noqa: S608 - module constants and the raw folder's path


def household_traits(con: duckdb.DuckDBPyConnection) -> None:
    """Create table ht: one row per household with area, ident (1-4), school (1, 2, 3, 9) and the emigrant flags."""
    con.execute(f"""CREATE OR REPLACE TABLE ht AS
    WITH cat AS (SELECT {KEY}, pcp5, age,
        CASE WHEN pcp12 = 1 AND pcp15 BETWEEN 1 AND 22 THEN 1 WHEN pcp12 = 1 AND pcp15 = 25 THEN 2
             WHEN pcp12 = 5 THEN 3 ELSE 4 END c FROM p),
    cnt AS (SELECT {KEY}, c, count(*) n FROM cat WHERE age >= 10 GROUP BY ALL),
    top AS (SELECT {KEY}, max(n) mx FROM cnt GROUP BY ALL),
    win AS (SELECT {KEY}, min(c) c, count(*) k FROM cnt JOIN top USING (mun, viv, hog) WHERE n = mx GROUP BY ALL),
    head AS (SELECT {KEY}, c FROM cat WHERE pcp5 = 1),
    sch AS (SELECT {KEY}, max(pcp17a) s FROM p WHERE age >= 25 GROUP BY ALL),
    em AS (SELECT {KEY}, count(*) FILTER (WHERE yr BETWEEN {FIRST} AND {LAST}) n08,
           count(*) FILTER (WHERE yr = 9999) nunk FROM m GROUP BY ALL)
    SELECT h.mun, h.viv, h.hog, h.muni_2002, h.dep, h.area,
        CASE WHEN win.k = 1 THEN win.c ELSE head.c END ident,
        CASE WHEN sch.s IN (1, 2) THEN 1 WHEN sch.s = 3 THEN 2 WHEN sch.s BETWEEN 4 AND 7 THEN 3 ELSE 9 END school,
        (coalesce(em.n08, 0) > 0)::INT any08,
        (coalesce(em.n08, 0) > 0 OR (h.pei1 = 1 AND (coalesce(em.nunk, 0) > 0 OR h.pei2 > h.pei2e)))::INT upper,
        (h.pei2 > h.pei2e)::INT unlisted
    FROM h JOIN head USING (mun, viv, hog) LEFT JOIN win USING (mun, viv, hog) LEFT JOIN sch USING (mun, viv, hog)
    LEFT JOIN em USING (mun, viv, hog)""")  # noqa: S608 - module constants only
    households, kept = con.execute("SELECT (SELECT count(*) FROM h), (SELECT count(*) FROM ht)").fetchall()[0]
    if kept != households:
        raise ValueError(f"{households} households became {kept}: some have no head, or more than one")


def members_at(con: duckdb.DuckDBPyConnection, added_back: bool = True) -> None:
    """Create table hy: per household and year 2008-2018, size, kids (<10) and old (60+), emigrants added back.

    With added_back False, only the 2018 members count, and every household in ht gets all 11 years (0 if empty).
    """
    if not added_back:
        con.execute(f"""CREATE OR REPLACE TABLE hy AS
        WITH yrs AS (SELECT range::INT t FROM range({FIRST}, {LAST + 1})),
        ppl AS (SELECT {KEY}, t, age - ({LAST} - t) a FROM p, yrs WHERE age - ({LAST} - t) >= 0)
        SELECT {KEY}, t, count(ppl.a) size, count(ppl.a) FILTER (WHERE ppl.a < 10) kids,
            count(ppl.a) FILTER (WHERE ppl.a >= 60) old
        FROM (SELECT {KEY}, t FROM ht, yrs) hh LEFT JOIN ppl USING (mun, viv, hog, t) GROUP BY ALL""")  # noqa: S608 - module constants only
        return
    con.execute(f"""CREATE OR REPLACE TABLE hy AS
    WITH yrs AS (SELECT range::INT t FROM range({FIRST}, {LAST + 1})),
    ppl AS (SELECT {KEY}, t, age - ({LAST} - t) a FROM p, yrs WHERE age - ({LAST} - t) >= 0
            UNION ALL
            SELECT {KEY}, t, age - (yr - t) a FROM m, yrs WHERE yr BETWEEN {FIRST} AND {LAST} AND yr >= t
            AND age - (yr - t) >= 0)
    SELECT {KEY}, t, count(*) size, count(*) FILTER (WHERE a < 10) kids, count(*) FILTER (WHERE a >= 60) old
    FROM ppl GROUP BY ALL""")  # noqa: S608 - module constants only


BANDS = """CASE WHEN coalesce(size, 0) = 0 THEN '0' WHEN size <= 2 THEN '1-2' WHEN size <= 4 THEN '3-4'
    WHEN size <= 6 THEN '5-6' ELSE '7+' END size_b,
    CASE WHEN coalesce(kids, 0) = 0 THEN '0' WHEN kids <= 2 THEN '1-2' ELSE '3+' END kids_b,
    CASE WHEN coalesce(old, 0) = 0 THEN '0' ELSE '1+' END old_b"""


def pattern_counts(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Household counts by every COLUMNS key: version '2008' (rebuilt) and '2018' (members as recorded, no rebuild)."""
    con.execute(f"""CREATE OR REPLACE TABLE now AS SELECT {KEY}, count(*) size, count(*) FILTER (WHERE age < 10) kids,
        count(*) FILTER (WHERE age >= 60) old FROM p GROUP BY ALL""")  # noqa: S608 - module constants only
    keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"
    q = f"""SELECT '{{v}}' version, {keys}, count(*) hogares FROM (SELECT ht.*, {BANDS} FROM ht
        LEFT JOIN (SELECT {KEY}, size, kids, old FROM {{src}}) s USING (mun, viv, hog)) GROUP BY ALL"""  # noqa: S608 - module constants only
    old = q.replace("{v}", "2008").replace("{src}", f"hy WHERE t = {FIRST}")
    new = q.replace("{v}", "2018").replace("{src}", "now")
    df = con.execute(f"{old} UNION ALL {new}").df()
    df = df.sort_values(COLUMNS[:-1]).reset_index(drop=True)
    return df[COLUMNS].astype({c: "int64" for c in COLUMNS[1:] if c not in ("size_b", "kids_b", "old_b")})


def main(argv: list[str]) -> int:
    """CLI: rebuild households from the raw folder and crosswalk; write the pattern counts CSV; print its totals."""
    given = arguments(argv, "raw crosswalk out")
    raw, crosswalk, out = (Path(a) for a in given)
    con = duckdb.connect()
    load(con, raw, crosswalk)
    household_traits(con)
    members_at(con)
    df = pattern_counts(con)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(df.groupby("version")["hogares"].sum().to_dict())  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
