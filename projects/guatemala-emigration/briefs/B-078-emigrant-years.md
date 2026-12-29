# Brief B-078: count emigrants by department and year of leaving (exact-code brief, one new file)

## Goal
Create `src/emigrant_years.py` with exactly the code below. The tests in `tests/test_emigrant_years.py` must pass. Do
not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_emigrant_years.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`,
  `config/`** or any other file in `src/`. The module imports one name from the project, `DEPT_CODES` from
  `src.dataset` (a dict of department name to code 1 to 22); do not open that file.
- **Never run the module's `main` on real data, never open or list any census file, and never run anything in the
  scripts folder**; the judge does.

## Context
M8 T-804a. The site's map draws lines from each department to the year its emigrants left. This module counts the
emigrants listed in the 2018 census who left in 2008 to 2018 (or whose year is not declared, code 9999) by
department and single year, for all 22 departments, in long form with each year's published period. A count under
10 is hidden, and so is a partner cell wherever a department's period or a year column would otherwise have exactly
one hidden cell, repeated until stable.

## The new file `src/emigrant_years.py` (copy exactly; the lines after each `+`)
```diff
diff --git a/src/emigrant_years.py b/src/emigrant_years.py
new file mode 100644
index 0000000..e322206
--- /dev/null
+++ b/src/emigrant_years.py
@@ -0,0 +1,84 @@
+"""Emigrants by department and year of leaving (M8 T-804a): emigrants still abroad in 2018; small cells hidden."""
+
+import json
+import sys
+from pathlib import Path
+
+import numpy as np
+import pandas as pd
+
+from src.dataset import DEPT_CODES
+
+MIN_CELL = 10
+NOT_DECLARED = 9999
+FIRST_YEAR = 2008
+LAST_YEAR = 2018
+SPLIT_YEAR = 2012
+YEARS = [str(y) for y in range(FIRST_YEAR, LAST_YEAR + 1)] + ["no_declarado"]
+LINES = [["departamento", "periodo"], ["anio"]]
+COLUMNS = ["departamento", "anio", "periodo", "emigrantes"]
+N_ARGS = 2
+
+
+def period_of(anio: str) -> str:
+    """Return the published period of a year label: 2008-2012, 2013-2018 or no_declarado."""
+    if anio == "no_declarado":
+        return "no_declarado"
+    return "2008-2012" if int(anio) <= SPLIT_YEAR else "2013-2018"
+
+
+def load_years(path: Path) -> pd.DataFrame:
+    """Return departamento (int) and anio (a YEARS label) for emigrants who left 2008-2018 or in year 9999."""
+    m = pd.read_csv(path, usecols=["DEPARTAMENTO", "PEI5"], dtype="int64", encoding="utf-8-sig")
+    m = m[m["PEI5"].between(FIRST_YEAR, LAST_YEAR) | (m["PEI5"] == NOT_DECLARED)]
+    anio = np.where(m["PEI5"] == NOT_DECLARED, "no_declarado", m["PEI5"].astype(str))
+    return pd.DataFrame({"departamento": m["DEPARTAMENTO"].to_numpy(), "anio": anio})
+
+
+def count_long(df: pd.DataFrame, depts: list[int]) -> pd.DataFrame:
+    """Return COLUMNS for every department in `depts` x YEARS, zeros kept, sorted by department then YEARS order."""
+    counts = df.groupby(["departamento", "anio"]).size()
+    idx = pd.MultiIndex.from_product([sorted(depts), YEARS], names=["departamento", "anio"])
+    t = counts.reindex(idx, fill_value=0).rename("emigrantes").reset_index()
+    t["periodo"] = t["anio"].map(period_of)
+    return t[COLUMNS].astype({"departamento": "int64", "emigrantes": "int64"})
+
+
+def hide(t: pd.DataFrame) -> pd.DataFrame:
+    """Hide counts under MIN_CELL, then complementary cells; emigrantes becomes Int64 with <NA> when hidden.
+
+    Complementary rule: a group of rows equal on one LINES key set with exactly one hidden cell and at least one
+    shown cell also hides its smallest shown cell (first in row order on a tie); repeat until no group changes.
+    """
+    out = t.copy()
+    shown = out["emigrantes"] >= MIN_CELL
+    changed = True
+    while changed:
+        changed = False
+        for keys in LINES:
+            for _, group in out.groupby(keys, sort=False):
+                idx = group.index
+                s = shown.loc[idx]
+                if (~s).sum() == 1 and s.any():
+                    shown.loc[out.loc[idx][s.to_numpy()]["emigrantes"].idxmin()] = False
+                    changed = True
+    out["emigrantes"] = out["emigrantes"].astype("Int64").where(shown)
+    return out
+
+
+def main(argv: list[str]) -> int:
+    """CLI: migracion_csv out_csv; writes the long table for all 22 departments and prints a summary line."""
+    if len(argv) != N_ARGS:
+        raise ValueError(f"usage: emigrant_years <migracion_csv> <out_csv>; got {len(argv)} arguments")
+    path, out_csv = argv
+    df = load_years(Path(path))
+    t = hide(count_long(df, sorted(DEPT_CODES.values())))
+    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
+    t.to_csv(out_csv, index=False)
+    summary = {"emigrantes": len(df), "celdas": len(t), "celdas_ocultas": int(t["emigrantes"].isna().sum())}
+    sys.stdout.write(json.dumps(summary) + "\n")
+    return 0
+
+
+if __name__ == "__main__":
+    sys.exit(main(sys.argv[1:]))
```

Reference ran: `.venv/bin/python -m pytest -q` 1171 of 1171 (with the reference in `src/`, 2026-12-19).

## Known pitfalls
- `out = t.copy()` stays: a test checks that `hide` leaves its input unchanged.
- `emigrantes` must end as the nullable `Int64` dtype (hidden cells are `<NA>`).
- The summary goes through `sys.stdout.write`, not `print`.

## How to work
- Create the new file with the write tool. Run commands from the current folder; don't `cd`. Keep your reasoning
  short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/emigrant_years.py`. Never create
  a test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/emigrant_years.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/emigrant_years.py && .venv/bin/python -m ruff check src tests --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104 && .venv/bin/python -m mypy src/emigrant_years.py --follow-imports=silent && .venv/bin/python -m pytest -q tests/test_emigrant_years.py tests/test_src_hygiene.py`
