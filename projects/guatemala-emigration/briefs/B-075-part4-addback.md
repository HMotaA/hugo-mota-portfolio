# Brief B-075: Part 4 household size without the add-back (exact-code brief, one new file, one edit)

## Goal
Create `src/part4_addback.py` with exactly the code below, and make one targeted edit to `members_at` in
`src/rebuild.py`. The tests in `tests/test_part4_addback.py` must pass, and so must the existing
`tests/test_rebuild.py` and `tests/test_person_years.py`. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_addback.py`
- `src/rebuild.py`, only the function `members_at` (you edit it).
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`** or any
  other file in `src/`. The functions you call from other modules are listed under Context.
- **Never run the module's `main` on real data and never run anything in the scripts folder**; the judge does.

## Context
M7 T-710. Part 4 counts each household's size and children per year with the emigrants added back. This run counts
them without the emigrants, to see whether the size odds ratios survive. Everything else stays the same.
Functions used from other modules (already present, do not change them):
- `rebuild.load(con, raw, crosswalk)`, `rebuild.household_traits(con)`, `rebuild.members_at(con, added_back)`;
- `person_years.cells(con) -> dict` (totals) and `person_years.write(con, path)`;
- `part4_outputs.dev_frame(cells_path, dataset_csv, geo_csv, themes_json, test_json, keys, drop_unlisted)` and
  `part4_outputs.coefficients(frame, keys, workdir) -> (DataFrame, dict)`;
- `part4_tables.window(frame)` (a boolean mask of 2008-2017) and `part4_data.CORE` (the key list).

## Edit 1: `src/rebuild.py`, function `members_at`
Replace the `def members_at(...)` line and its one-line docstring with the lines below, keeping the existing
`con.execute(...)` statement that follows them exactly as it is (it becomes the `added_back=True` path):
```python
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
        FROM (SELECT {KEY}, t FROM ht, yrs) hh LEFT JOIN ppl USING (mun, viv, hog, t) GROUP BY ALL""")
        return
```

## Edit 2: the new file `src/part4_addback.py` (copy exactly)
```python
"""Part 4 household size without the emigrants added back (T-710, docs/rule-part4-addback.md); aggregates only."""

import json
import sys
from pathlib import Path

import duckdb
import pandas as pd

from src import part4_data as p4
from src import part4_tables as tb
from src import person_years as pyr
from src import rebuild as rb
from src.part4_outputs import coefficients, dev_frame

SIZE_TERMS = ["size_b3-4", "size_b5-6", "size_b7+"]
N_ARGS = 10
COLUMNS = ["termino", "or_con", "or_con_inf", "or_con_sup", "or_sin", "or_sin_inf", "or_sin_sup"]


def build_cells(raw: Path, crosswalk: Path, out: Path) -> dict[str, int]:
    """Write run (a) cells with size and children counted without the add-back to out; return their totals."""
    con = duckdb.connect()
    rb.load(con, raw, crosswalk)
    rb.household_traits(con)
    rb.members_at(con, added_back=False)
    totals = pyr.cells(con)
    pyr.write(con, out)
    con.close()
    return totals


def compare(with_coef: pd.DataFrame, without_coef: pd.DataFrame) -> pd.DataFrame:
    """Size and children odds ratios with (or_con*) and without (or_sin*) the add-back, in with_coef's order."""
    keep = with_coef[with_coef["termino"].str.startswith(("size_b", "kids_b"))]
    a = keep[["termino", "or", "or_inf", "or_sup"]].set_axis(COLUMNS[:4], axis=1)
    b = without_coef[["termino", "or", "or_inf", "or_sup"]].set_axis(["termino", *COLUMNS[4:]], axis=1)
    out = a.merge(b, on="termino", how="left", validate="one_to_one")
    if out[COLUMNS[4:]].isna().any().any():
        raise ValueError("a size or children term is missing from the run without the add-back")
    return out[COLUMNS].reset_index(drop=True)


def size_holds(comparison: pd.DataFrame) -> bool:
    """Return True when every SIZE_TERMS odds ratio without the add-back is above 1 with its lower bound above 1."""
    rows = comparison.set_index("termino")
    missing = [t for t in SIZE_TERMS if t not in rows.index]
    if missing:
        raise ValueError(f"size terms missing: {missing}")
    sel = rows.loc[SIZE_TERMS]
    return bool(((sel["or_sin"] > 1) & (sel["or_sin_inf"] > 1)).all())


def main(argv: list[str]) -> int:
    """CLI: raw crosswalk dataset geo themes test_json main_resumen main_coef workdir out_dir; aggregates only."""
    if len(argv) != N_ARGS:
        raise ValueError("expected 10 arguments")
    raw, crosswalk, dataset_csv, geo_csv, themes_json, test_json, main_resumen, main_coef, workdir, out_dir = argv
    work, out = Path(workdir), Path(out_dir)
    work.mkdir(parents=True, exist_ok=True)
    cells_path = work / "cells_sin.parquet"
    totals = build_cells(Path(raw), Path(crosswalk), cells_path)
    frame = dev_frame(str(cells_path), dataset_csv, geo_csv, themes_json, test_json, p4.CORE, False)
    w = tb.window(frame)
    py_w, ev_w = int(frame["py"][w].sum()), int(frame["ev"][w].sum())
    ref = json.loads(Path(main_resumen).read_text(encoding="utf-8"))
    if (py_w, ev_w) != (ref["persona_anios_ventana"], ref["eventos_ventana"]):
        raise ValueError(
            f"risk set differs from run (a): {(py_w, ev_w)} against "
            f"{(ref['persona_anios_ventana'], ref['eventos_ventana'])}"
        )
    coef, info = coefficients(frame, p4.CORE, work / "coef")
    comparison = compare(pd.read_csv(main_coef), coef)
    out.mkdir(parents=True, exist_ok=True)
    coef.to_csv(out / "sin_reagregar_coeficientes.csv", index=False)
    comparison.to_csv(out / "sin_reagregar_comparacion.csv", index=False)
    summary = {
        **totals,
        "celdas_desarrollo": len(frame),
        "persona_anios_ventana": py_w,
        "eventos_ventana": ev_w,
        "coef_convergio": info["convergio"],
        "tamano_se_sostiene": size_holds(comparison),
    }
    (out / "sin_reagregar_resumen.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
    sys.stdout.write(json.dumps(summary, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## Known pitfalls
- The default path of `members_at` (with the add-back) must stay byte for byte as it is; only the new parameter,
  the new docstring and the new `if not added_back:` block are added above it.
- In the new SQL keep `count(ppl.a)` (not `count(*)`): a household-year with nobody present must count 0.

## How to work
- Small, targeted edits with the edit tool for `src/rebuild.py`; never rewrite that whole file. Create the new file
  with the write tool. Run commands from the current folder; don't `cd`. Keep your reasoning short.
- Fix any formatting of the new file with exactly this command: `.venv/bin/python -m ruff format src/part4_addback.py`.
  Never run `ruff format` on `src/rebuild.py`. Never create a test or probe file anywhere, in the repo, in `/tmp` or
  elsewhere.

## Rules
- Only create `src/part4_addback.py` and edit `src/rebuild.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/part4_addback.py && .venv/bin/python -m ruff check src tests --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104 && .venv/bin/python -m mypy src/part4_addback.py --follow-imports=silent && .venv/bin/python -m pytest -q tests/test_part4_addback.py tests/test_rebuild.py tests/test_person_years.py tests/test_src_hygiene.py`
