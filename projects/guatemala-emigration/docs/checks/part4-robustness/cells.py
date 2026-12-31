"""Cells of Part 4's side runs, from the raw 2018 microdata of the 18 development departments only (RULE.md).

Run from the project root: .venv/bin/python docs/checks/part4-robustness/cells.py RAW_DIR TRAIN_CSV SCRATCH
Writes one parquet file per run in SCRATCH (outside the repository), skipping those already there. Prints totals only.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import csv
import json
import os

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, ".")

from src import part4_data as p4
from src import part4_tables as tb
from src import person_years as pyr
from src import rebuild as rb
from src.dataset import locked_codes

CROSSWALK = Path("data/crosswalk/crosswalk_2018_to_2002.csv")
TEST_JSON = "config/test_departments.json"
PUBLISHED = (78047224, 126202)
N_DEV = 18


def load_open(con: duckdb.DuckDBPyConnection, raw: Path, closed: set[int]) -> None:
    """Create the tables of rb.load (p, h, m); the closed departments are dropped in the queries that read the files."""
    with CROSSWALK.open(encoding="utf-8") as f:
        parents = {int(r["cod_2018"]): int(r["cod_padre_2018"]) for r in csv.DictReader(f)}
    if any(k // 100 != v // 100 for k, v in parents.items()):
        raise ValueError("a new municipality has its parent in another department")
    con.execute("CREATE TABLE xw (mun INT, parent INT)")
    con.executemany("INSERT INTO xw VALUES (?, ?)", list(parents.items()))
    is_open = f"trim(MUNICIPIO)::INT // 100 NOT IN ({', '.join(map(str, sorted(closed)))})"
    ids = "trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv, trim(NUM_HOGAR)::INT hog"

    def read(name: str) -> str:
        return f"read_csv('{raw / name}', {rb.OPTS}) WHERE {is_open}"

    con.execute(f"""CREATE TABLE p AS SELECT {ids}, trim(PCP5)::INT pcp5, trim(PCP6)::INT sex, trim(PCP7)::INT age,
        trim(PCP12)::INT pcp12, try_cast(trim(PCP15) AS INT) pcp15, try_cast(trim(PCP17_A) AS INT) pcp17a
        FROM {read("PERSONA - BDP.csv")} AND trim(PCP5) <> '15'""")  # noqa: S608 - constants and the raw folder's path
    con.execute(f"""CREATE TABLE h AS SELECT t.mun, t.viv, t.hog, t.area, t.pei1, coalesce(t.pei2, 0) pei2,
        coalesce(t.pei2e, 0) pei2e, coalesce(xw.parent, t.mun) muni_2002, coalesce(xw.parent, t.mun) // 100 dep
        FROM (SELECT {ids}, trim(AREA)::INT area, try_cast(trim(PEI1) AS INT) pei1, try_cast(trim(PEI2) AS INT) pei2,
        try_cast(trim(PEI2_E) AS INT) pei2e FROM {read("HOGAR_BDP.csv")}) t LEFT JOIN xw USING (mun)""")  # noqa: S608 - as above
    con.execute(f"""CREATE TABLE m AS SELECT {ids}, trim(PEI3)::INT sex, trim(PEI4)::INT age, trim(PEI5)::INT yr
        FROM {read("MIGRACION_BDP.csv")}""")  # noqa: S608 - constants and the raw folder's path
    for table in ("p", "h", "m"):
        found = {r[0] for r in con.execute(f"SELECT DISTINCT mun // 100 FROM {table}").fetchall()}  # noqa: S608 - constants
        if found & closed or len(found) != N_DEV:
            raise ValueError(f"table {table}: a closed department is present, or one is missing")


def take(con: duckdb.DuckDBPyConnection, closed: set[int]) -> pd.DataFrame:
    """Build the person-year cells and return them, checked for closed departments."""
    pyr.cells(con)
    c = con.execute("SELECT * FROM c").df()
    if set(c["dep"]) & closed or c["dep"].nunique() != N_DEV:
        raise ValueError("cells: a closed department is present, or one is missing")
    return c


def save(d: pd.DataFrame, path: Path) -> dict[str, int]:
    """Write one run's cells through a part file; return its totals."""
    part = path.with_suffix(".part")
    d.to_parquet(part, index=False)
    os.replace(part, path)
    w = tb.window(d)
    return {"celdas": len(d), "persona_anios": int(d["py"].sum()), "eventos": int(d["ev"].sum()),
            "persona_anios_ventana": int(d["py"][w].sum()), "eventos_ventana": int(d["ev"][w].sum())}


def main(argv: list[str]) -> None:
    """Write main, sin, sens, ext and b_00 to b_19."""
    raw, train_csv, out = (Path(a) for a in argv)
    closed = locked_codes(TEST_JSON)
    names = ["main", "sens", "ext", "sin", *(f"b_{i:02d}" for i in range(pyr.N_IMP))]
    missing = [n for n in names if not (out / f"{n}.parquet").exists()]
    if not missing:
        return
    con = duckdb.connect(config={"threads": 3, "memory_limit": "14GB", "temp_directory": str(out / "duck")})
    load_open(con, raw, closed)
    rb.household_traits(con)
    con.execute("CREATE TABLE m0 AS SELECT * FROM m")
    totals = {}

    def done(name: str, d: pd.DataFrame, extra: dict[str, int] | None = None) -> None:
        totals[name] = save(d, out / f"{name}.parquet") | (extra or {})
        (out / f"{name}.json").write_text(json.dumps(totals[name]) + "\n", encoding="utf-8")
        sys.stdout.write(f"{name} {totals[name]}\n")
        sys.stdout.flush()

    if {"main", "sens", "ext"} & set(missing):
        rb.members_at(con)
        c = take(con, closed)
        core = p4.collapse(c, p4.CORE, False)
        by = ["dep", "muni_2002", *p4.CORE]
        train = pd.read_csv(train_csv, usecols=[*by, "py", "ev"], dtype={"size_b": str, "kids_b": str})
        train = train.sort_values(by, ignore_index=True)[[*by, "py", "ev"]]
        if len(core) != len(train) or not (core[train.columns].astype(str) == train.astype(str)).all().all():
            raise ValueError("the rebuilt main cells differ from the main run's")
        sys.stdout.write("main: equal to the main run's cells, row by row\n")
        done("main", core)
        done("sens", p4.collapse(c, p4.CORE, True))
        done("ext", p4.collapse(c, p4.EXTENDED, False))
    if "sin" in missing:
        rb.members_at(con, added_back=False)
        d = p4.collapse(take(con, closed), p4.CORE, False)
        w = tb.window(d)
        if (int(d["py"][w].sum()), int(d["ev"][w].sum())) != PUBLISHED:
            raise ValueError("the run without the add-back has other totals than the published ones")
        done("sin", d)
    for i in range(pyr.N_IMP):
        if f"b_{i:02d}" in missing:
            info = pyr.impute(con, np.random.default_rng(pyr.seed4(0, i, pyr.N_IMP)))
            rb.members_at(con)
            done(f"b_{i:02d}", p4.collapse(take(con, closed), p4.CORE, False), info)


if __name__ == "__main__":
    main(sys.argv[1:])
