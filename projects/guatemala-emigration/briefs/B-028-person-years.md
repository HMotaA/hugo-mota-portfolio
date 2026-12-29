# Brief B-028: Part 4 person-year cells and the year-9999 imputation (exact-code brief)

## Goal
Create `src/person_years.py` exactly as written below. The tests in `tests/test_person_years.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_person_years.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses, already written, `src/rebuild.py`: `FIRST` (2008), `LAST` (2018), `load(con, raw,
  crosswalk)` (tables p, h, m), `household_traits(con)` (table ht) and `members_at(con)` (table hy, built from m).
- **Never open or print the raw census files** under `~/Documents/Datos Guatemala/`, and **do not run the module on
  real data** (`python -m src.person_years ...`); the judge runs it.

## Context
Part 4 asks how likely a person is to emigrate in a year, given their traits. This module turns the rebuilt
households into person-years: every person aged 10-59 in each year 2008-2018, with an event in the year an emigrant
left. It sums them into cells (sex, age band, year, household and municipality traits). Run (a) leaves out emigrants
whose year is not declared (9999); run (b) draws a year for them 20 times. Only cell counts are written.

## File: `src/person_years.py` (copy exactly; end the file with a newline)
```python
"""Person-year cells for Part 4 (design-part4 step 3): DuckDB over the rebuilt households; aggregates only."""

import json
import sys
from pathlib import Path

import duckdb
import numpy as np

from src import rebuild as rb

SEED = 20261209
AGE_MIN, AGE_MAX = 10, 59
N_IMP = 20
CELL = ["dep", "muni_2002", "sex", "age_b", "t", "area", "ident", "size_b", "kids_b", "school", "unlisted"]


def seed4(stream: int, index: int, count: int) -> int:
    """Integer seed: child `index` of `count` spawned from stream `stream` of SeedSequence(SEED) (Part 4 base)."""
    return int(np.random.SeedSequence(SEED).spawn(3)[stream].spawn(count)[index].generate_state(1)[0])


def cells(con: duckdb.DuckDBPyConnection) -> dict:
    """Create table c: person-years and events by CELL from p, m, ht and hy; return its totals.

    Stayers (every p row): one row per year t with age PCP7 - (2018 - t) in 10-59, event 0. Listed emigrants with year
    yr in 2008-2018: one row per t <= yr with age PEI4 - (yr - t) in 10-59, event 1 only in the row t = yr.
    Household traits come from ht and the size and children of year t from hy.
    """
    con.execute(f"""CREATE OR REPLACE TABLE c AS
    WITH yrs AS (SELECT range::INT t FROM range({rb.FIRST}, {rb.LAST + 1})),
    py AS (SELECT mun, viv, hog, sex, t, age - ({rb.LAST} - t) a, 0 ev FROM p, yrs
           WHERE age - ({rb.LAST} - t) BETWEEN {AGE_MIN} AND {AGE_MAX}
           UNION ALL
           SELECT mun, viv, hog, sex, t, age - (yr - t) a, (t = yr)::INT ev FROM m, yrs
           WHERE yr BETWEEN {rb.FIRST} AND {rb.LAST} AND t <= yr AND age - (yr - t) BETWEEN {AGE_MIN} AND {AGE_MAX})
    SELECT ht.dep, ht.muni_2002, py.sex, ({AGE_MIN} + 5 * ((py.a - {AGE_MIN}) // 5))::INT age_b, py.t, ht.area,
        ht.ident, CASE WHEN hy.size <= 2 THEN '1-2' WHEN hy.size <= 4 THEN '3-4' WHEN hy.size <= 6 THEN '5-6'
        ELSE '7+' END size_b, CASE WHEN hy.kids = 0 THEN '0' WHEN hy.kids <= 2 THEN '1-2' ELSE '3+' END kids_b,
        ht.school, ht.unlisted, count(*)::BIGINT py, sum(py.ev)::BIGINT ev
    FROM py JOIN ht USING (mun, viv, hog) JOIN hy USING (mun, viv, hog, t) GROUP BY ALL
    ORDER BY ALL""")
    py, ev, n = con.execute("SELECT sum(py), sum(ev), count(*) FROM c").fetchone()
    return {"persona_anios": int(py), "eventos": int(ev), "celdas": int(n)}


def impute(con: duckdb.DuckDBPyConnection, rng: np.random.Generator) -> dict:
    """Replace table m by m0 with a drawn year for every year-9999 emigrant; return how many fell in 2008-2018.

    The year is drawn from the emigrant's 2002 municipality's declared years (2002-2018, as counts); a municipality
    with none uses the national declared years. Draw order: rows sorted by muni_2002, mun, viv, hog, sex, age; one
    rng.random(n) call; year = the first year whose cumulative share exceeds the draw.
    """
    years = np.arange(2002, rb.LAST + 1)
    dist = con.execute("""SELECT h.muni_2002, m0.yr, count(*) n FROM m0 JOIN h USING (mun, viv, hog)
        WHERE m0.yr BETWEEN 2002 AND 2018 GROUP BY ALL""").df()
    table = dist.pivot_table(index="muni_2002", columns="yr", values="n", aggfunc="sum", fill_value=0)
    table = table.reindex(columns=years, fill_value=0)
    national = table.sum(axis=0).to_numpy(float)
    unk = con.execute("""SELECT h.muni_2002, m0.mun, m0.viv, m0.hog, m0.sex, m0.age FROM m0 JOIN h USING (mun, viv, hog)
        WHERE m0.yr = 9999 ORDER BY ALL""").df()
    u = rng.random(len(unk))
    drawn = np.empty(len(unk), dtype=int)
    fallback = 0
    for i, (muni, x) in enumerate(zip(unk["muni_2002"], u, strict=True)):
        w = table.loc[muni].to_numpy(float) if muni in table.index else national
        fallback += int(muni not in table.index)
        drawn[i] = years[np.searchsorted(np.cumsum(w) / w.sum(), x, side="right")]
    unk["yr"] = drawn
    con.register("imp", unk[["mun", "viv", "hog", "sex", "age", "yr"]])
    con.execute("""CREATE OR REPLACE TABLE m AS SELECT mun, viv, hog, sex, age, yr FROM m0 WHERE yr <> 9999
        UNION ALL SELECT mun, viv, hog, sex, age, yr::INT FROM imp""")
    con.unregister("imp")
    return {"en_ventana": int(((drawn >= rb.FIRST) & (drawn <= rb.LAST)).sum()), "sin_distribucion": fallback}


def write(con: duckdb.DuckDBPyConnection, path: Path) -> None:
    """Write table c to a parquet file."""
    con.execute(f"COPY c TO '{path}' (FORMAT parquet)")


def main(argv: list[str]) -> int:
    """CLI: raw_dir crosswalk out_dir; writes cells_a.parquet and cells_b_00..19.parquet and prints totals only."""
    raw, crosswalk, out = (Path(a) for a in argv)
    out.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    rb.load(con, raw, crosswalk)
    rb.household_traits(con)
    con.execute("CREATE OR REPLACE TABLE m0 AS SELECT * FROM m")
    rb.members_at(con)
    summary = {"a": cells(con)}
    write(con, out / "cells_a.parquet")
    for i in range(N_IMP):
        info = impute(con, np.random.default_rng(seed4(0, i, N_IMP)))
        rb.members_at(con)
        summary[f"b_{i:02d}"] = {**cells(con), **info}
        write(con, out / f"cells_b_{i:02d}.parquet")
    (out / "resumen.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary["a"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/person_years.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_person_years.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
