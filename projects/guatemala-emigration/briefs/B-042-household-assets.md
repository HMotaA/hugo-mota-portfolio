# Brief B-042: housing and appliances per household type (exact-code brief)

## Goal
Create `src/household_assets.py` exactly as written below. The tests in `tests/test_household_assets.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_household_assets.py`, `tests/test_src_hygiene.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`;
  this module only uses, already written: `src/rebuild.py` (`OPTS`, `KEY`, `FIRST`, `BANDS`, `load`,
  `household_traits`, `members_at`) and `src/dataset.py` (`DEPT_CODES`).
- **Never open, print or run anything on the raw census files**; the judge runs the module.

## Context
Part 3 found three household types. Housing and appliances are described per type, never clustered, because
remittances buy them. Each household gets its pattern's type; every share states its base.

## File: `src/household_assets.py` (copy exactly; end the file with a newline)
```python
"""Housing and appliances per household type (design-part3 §3, D-32): described per type, never clustered."""

import json
import sys
from pathlib import Path

import duckdb
import pandas as pd

from src import rebuild as rb
from src.dataset import DEPT_CODES

ITEMS = {"radio": "PCH9_A", "estufa": "PCH9_B", "televisor": "PCH9_C", "cable": "PCH9_D", "refrigeradora": "PCH9_E",
         "tanque_agua": "PCH9_F", "lavadora": "PCH9_G", "computadora": "PCH9_H", "internet": "PCH9_I",
         "temazcal": "PCH9_J", "agua_caliente": "PCH9_K", "moto": "PCH9_L", "carro": "PCH9_M", "remesas": "PCH15"}
CODED = {"electricidad_red": ("PCH8", 1, 5), "agua_dentro": ("PCH4", 1, 10), "cocina_lena": ("PCH14", 2, 7)}
FLOOR = ("piso_tierra", "PCV5", 7, 8)
INDICATORS = [*ITEMS, *CODED, FLOOR[0]]
PATTERN = ["area", "ident", "size_b", "kids_b", "old_b"]


def _coded(col: str, yes: int, hi: int, name: str) -> str:
    """Return SQL: 1 if col = yes, 0 for another code in 1..hi, NULL otherwise."""
    v = f"try_cast(trim({col}) AS INT)"
    return f"CASE WHEN {v} BETWEEN 1 AND {hi} THEN ({v} = {yes})::INT END {name}"


def assets(con: duckdb.DuckDBPyConnection, raw: Path) -> None:
    """Create table a: one row per household (mun, viv, hog); each indicator 1 (yes), 0 (no) or NULL (outside base).

    Items: 1 -> 1, 2 -> 0, anything else NULL. The floor comes from VIVIENDA_BDP.csv, joined on (mun, viv).
    """
    items = ", ".join(f"CASE try_cast(trim({c}) AS INT) WHEN 1 THEN 1 WHEN 2 THEN 0 END {n}" for n, c in ITEMS.items())
    coded = ", ".join(_coded(c, yes, hi, n) for n, (c, yes, hi) in CODED.items())
    name, col, yes, hi = FLOOR
    con.execute(f"""CREATE OR REPLACE TABLE a AS SELECT h.*, v.{name} FROM
        (SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv, trim(NUM_HOGAR)::INT hog, {items}, {coded}
         FROM read_csv('{raw / "HOGAR_BDP.csv"}', {rb.OPTS})) h LEFT JOIN
        (SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv, {_coded(col, yes, hi, name)}
         FROM read_csv('{raw / "VIVIENDA_BDP.csv"}', {rb.OPTS})) v USING (mun, viv)""")


def asset_counts(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Per dep and 2008 rebuilt pattern (tables ht, hy, a): households, and per indicator `_si` and `_base` counts."""
    sums = ", ".join(f"coalesce(sum({n}), 0)::BIGINT {n}_si, count({n}) {n}_base" for n in INDICATORS)
    return con.execute(f"""SELECT dep, area, ident, size_b, kids_b, old_b, count(*) hogares, {sums}
        FROM (SELECT ht.dep, ht.area, ht.ident, {rb.BANDS}, a.* EXCLUDE (mun, viv, hog) FROM ht
              LEFT JOIN (SELECT {rb.KEY}, size, kids, old FROM hy WHERE t = {rb.FIRST}) s USING (mun, viv, hog)
              JOIN a USING (mun, viv, hog)) GROUP BY ALL ORDER BY ALL""").df()


def by_type(counts: pd.DataFrame, patterns: pd.DataFrame, dev: set[int]) -> pd.DataFrame:
    """Per type ('1', '2', ...) and 'todos': households, and per indicator yes, base and share (yes / base).

    Development departments and size_b != '0' only; patterns are matched as text; a pattern without a type stops.
    """
    g = counts[counts["dep"].isin(dev) & (counts["size_b"].astype(str) != "0")].astype({k: str for k in PATTERN})
    t = patterns[[*PATTERN, "tipo"]].astype({k: str for k in PATTERN})
    g = g.merge(t, on=PATTERN, how="left", validate="many_to_one")
    if g["tipo"].isna().any():
        raise ValueError("a pattern has no type")
    cols = ["hogares", *[f"{n}_{x}" for n in INDICATORS for x in ("si", "base")]]
    s = g.groupby(g["tipo"].astype(int).astype(str))[cols].sum()
    s.loc["todos"] = s.sum()
    rows = [{"tipo": tp, "hogares": int(r["hogares"]), "indicador": n, "si": int(r[f"{n}_si"]),
             "base": int(r[f"{n}_base"]), "cuota": r[f"{n}_si"] / r[f"{n}_base"]}
            for tp, r in s.iterrows() for n in INDICATORS]
    return pd.DataFrame(rows)


def main(argv: list[str]) -> int:
    """CLI: raw crosswalk patterns_csv test_json out_csv; development aggregates per type only; prints totals."""
    raw, crosswalk, patterns_csv, test_json, out_csv = (Path(a) for a in argv)
    names = json.loads(test_json.read_text(encoding="utf-8"))["test_departments"]
    dev = set(DEPT_CODES.values()) - {DEPT_CODES[n] for n in names}
    con = duckdb.connect()
    rb.load(con, raw, crosswalk)
    rb.household_traits(con)
    rb.members_at(con)
    assets(con, raw)
    n_a, n_h = con.execute("SELECT (SELECT count(*) FROM a), (SELECT count(*) FROM h)").fetchone()
    if n_a != n_h:
        raise ValueError(f"{n_a} asset rows for {n_h} households")
    out = by_type(asset_counts(con), pd.read_csv(patterns_csv), dev)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_csv, index=False)
    print(json.dumps({"hogares": n_h, "desarrollo": int(out.loc[out["tipo"] == "todos", "hogares"].iloc[0])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/household_assets.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_household_assets.py tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
