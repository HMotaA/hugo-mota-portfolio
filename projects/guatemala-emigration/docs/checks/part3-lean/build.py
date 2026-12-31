"""Counts by department for the part3-lean check, from the raw 2018 files of the 18 development departments only.

Run from the project root: .venv/bin/python docs/checks/part3-lean/build.py RAW_DIR SCRATCH
Writes homes.parquet and emigrants.parquet in SCRATCH, outside the repository, and prints totals only.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import os

import duckdb
import pandas as pd

sys.path[:0] = [".", "docs/checks/fit-audit"]
from mixtures import OnlyDevelopment

from src import household_assets as ha
from src import rebuild as rb

N_DEV = 18
HOUSEHOLDS, WITH_EMIGRANT, EMIGRANTS = 2_835_795, 108_601, 150_278
GOODS = ["piso_tierra", "cocina_lena", "refrigeradora", "internet", "remesas"]


def development() -> list[int]:
    """Return the codes of the 18 development departments, read from the development table itself."""
    codes = sorted(int(d) for d in pd.read_csv("data/derived/dataset_dev.csv")["departamento"].unique())
    if len(codes) != N_DEV:
        raise ValueError("not 18 departments")
    return codes


def homes(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Return households by place, pattern and answers, with emigrants put back ("reb") and not ("stay")."""
    goods = ", ".join(f"sum(a.{g})::BIGINT {g}, count(a.{g}) {g}_base" for g in GOODS)
    parts = []
    for version, back in (("reb", True), ("stay", False)):
        rb.members_at(con, back)
        parts.append(
            con.execute(f"""SELECT '{version}' version, dep, muni_2002, area, ident, {rb.BANDS}, school, any08, upper,
            count(*) n, sum(size)::BIGINT people, sum(coalesce(em.n08, 0))::BIGINT emigrants, {goods}
            FROM ht LEFT JOIN (SELECT {rb.KEY}, size, kids, old FROM hy WHERE t = {rb.FIRST}) s USING (mun, viv, hog)
            LEFT JOIN (SELECT {rb.KEY}, count(*) n08 FROM m WHERE yr BETWEEN {rb.FIRST} AND {rb.LAST} GROUP BY ALL) em
                USING (mun, viv, hog)
            JOIN a USING (mun, viv, hog) GROUP BY ALL ORDER BY ALL""").df()  # noqa: S608 - module constants only
        )
    return pd.concat(parts, ignore_index=True)


def emigrants(con: OnlyDevelopment, raw: Path) -> pd.DataFrame:
    """Return listed emigrants of 2008-2018 by department, area, sex, age band and period."""
    return con.execute(f"""SELECT dep, area, sex, band, period, count(*) n FROM (
        SELECT trim(MUNICIPIO)::INT // 100 dep, trim(AREA)::INT area, trim(PEI3)::INT sex,
        CASE WHEN trim(PEI4)::INT < 15 THEN '<15' WHEN trim(PEI4)::INT < 18 THEN '15-17'
             WHEN trim(PEI4)::INT < 30 THEN '18-29' WHEN trim(PEI4)::INT < 45 THEN '30-44' ELSE '45+' END band,
        CASE WHEN trim(PEI5)::INT <= 2012 THEN 1 ELSE 2 END period, trim(PEI5)::INT yr
        FROM read_csv('{raw / "MIGRACION_BDP.csv"}', {rb.OPTS})) WHERE yr BETWEEN 2008 AND 2018
        GROUP BY ALL ORDER BY ALL""").df()  # noqa: S608 - module constants and the raw folder's path


def main() -> None:
    """Build both tables, check their totals against the published ones, and save them."""
    raw, scratch = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser()
    scratch.mkdir(parents=True, exist_ok=True)
    codes = development()
    con = duckdb.connect(str(scratch / "work.duckdb"))
    con.execute("SET threads = 4")
    con.execute("SET memory_limit = '12GB'")
    only = OnlyDevelopment(con, ", ".join(map(str, codes)))
    rb.load(only, raw, Path("data/crosswalk/crosswalk_2018_to_2002.csv"))
    for table in ("p", "h", "m"):
        found = {r[0] for r in con.execute(f"SELECT DISTINCT mun // 100 FROM {table}").fetchall()}  # noqa: S608
        if found != set(codes):
            raise ValueError(f"table {table}: not exactly the development departments")
    rb.household_traits(con)
    ha.assets(only, raw)
    h, e = homes(con), emigrants(only, raw)
    con.close()
    (scratch / "work.duckdb").unlink()
    for version, g in h.groupby("version"):
        got = (int(g["n"].sum()), int((g["n"] * g["any08"]).sum()))
        if got != (HOUSEHOLDS, WITH_EMIGRANT) or (g["size_b"] == "0").any():
            raise ValueError(f"{version}: totals {got} are not the published ones")
    if int(e["n"].sum()) != EMIGRANTS or set(e["dep"]) != set(codes):
        raise ValueError("emigrants: the published total does not come back")
    for name, d in (("homes", h), ("emigrants", e)):
        d.to_parquet(scratch / f"{name}.part", index=False)
        os.replace(scratch / f"{name}.part", scratch / f"{name}.parquet")
    sys.stdout.write(f"rows {len(h)}, households {HOUSEHOLDS}, emigrants {EMIGRANTS}\n")


if __name__ == "__main__":
    main()
