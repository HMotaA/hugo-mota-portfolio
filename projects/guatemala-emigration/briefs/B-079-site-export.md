# Brief B-079: site data for the departures board and the year rail (exact-code brief, one new file)

## Goal
Create `src/site_export.py` with exactly the code below. The tests in `tests/test_site_export.py` must pass. Do not
edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_site_export.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`,
  `config/`, `site/`** or any other file in `src/`. The module imports one name from the project, `DEPT_CODES` from
  `src.dataset` (a dict of department name to code 1 to 22); do not open that file.
- **Never run the module's `main` on real data and never run anything in the scripts folder**; the judge does.

## Context
M8 T-804. The site's departures board shows, per department, the share of households with someone abroad in 2018,
summed over published municipalities only, with a status against the national share (within 1 point is "near") and
a colour band. The year rail shows emigrants by year of leaving per department. This module turns two published
tables into `tablero.json` and `anios.json`.

## The new file `src/site_export.py` (copy exactly; the lines after each `+`)
```diff
diff --git a/src/site_export.py b/src/site_export.py
new file mode 100644
index 0000000..3db9e15
--- /dev/null
+++ b/src/site_export.py
@@ -0,0 +1,102 @@
+"""Site data for the departures board and the department map (M8 T-804): published municipalities only."""
+
+import json
+import sys
+from bisect import bisect_right
+from pathlib import Path
+from typing import Any
+
+import pandas as pd
+
+from src.dataset import DEPT_CODES
+
+BREAKS = [2.0, 3.0, 5.0, 7.0]
+NEAR_POINTS = 1.0
+DECIMALS = 2
+N_ARGS = 2
+GAP_MAP = "reports/gap_map.csv"
+YEAR_TABLE = "reports/emigrantes/emigrantes_departamento_anio.csv"
+
+
+def status(share: float, national: float) -> str:
+    """Return "above", "near" or "below": within NEAR_POINTS percentage points of the national share is near."""
+    if share > national + NEAR_POINTS:
+        return "above"
+    if share < national - NEAR_POINTS:
+        return "below"
+    return "near"
+
+
+def board(gap: pd.DataFrame, names: dict[int, str]) -> dict[str, Any]:
+    """Return the national line, the band breaks and one row per department, highest share first.
+
+    Only municipalities with a published y count; a department's households and emigrant households are sums over
+    them, its share is 100 * y / n, and its band is 1 plus the number of BREAKS at or below the share.
+    """
+    pub = gap[gap["y"].notna()]
+    nat_y, nat_n = int(pub["y"].sum()), int(pub["n"].sum())
+    national = 100 * nat_y / nat_n
+    sums = pub.groupby("departamento")[["y", "n"]].sum()
+    rows: list[tuple[float, int, dict[str, Any]]] = []
+    for dept, r in sums.iterrows():
+        share = 100 * float(r["y"]) / float(r["n"])
+        rows.append(
+            (
+                share,
+                int(dept),
+                {
+                    "id": int(dept),
+                    "nombre": names[int(dept)],
+                    "hogares": int(r["n"]),
+                    "hogares_emigrante": int(r["y"]),
+                    "porcentaje": round(share, DECIMALS),
+                    "estado": status(share, national),
+                    "banda": 1 + bisect_right(BREAKS, share),
+                },
+            )
+        )
+    rows.sort(key=lambda x: (-x[0], x[1]))
+    nacional = {"hogares": nat_n, "hogares_emigrante": nat_y, "porcentaje": round(national, DECIMALS)}
+    return {
+        "nacional": nacional,
+        "cortes": BREAKS,
+        "cerca_puntos": NEAR_POINTS,
+        "departamentos": [r for _, _, r in rows],
+    }
+
+
+def years(t: pd.DataFrame) -> dict[str, Any]:
+    """Return the year labels, each department's counts in that order (None when hidden) and the national sums.
+
+    A national year is None when any department's count for that year is hidden.
+    """
+    labels = list(dict.fromkeys(t["anio"].astype(str)))
+    wide = t.pivot(index="departamento", columns="anio", values="emigrantes")[labels]
+    deps = [{"id": int(d), "conteos": [None if pd.isna(v) else int(v) for v in row]} for d, row in wide.iterrows()]
+    nacional = [None if wide[a].isna().any() else int(wide[a].sum()) for a in labels]
+    return {"anios": labels, "departamentos": deps, "nacional": nacional}
+
+
+def write_json(obj: dict[str, Any], path: Path) -> None:
+    """Write obj as UTF-8 JSON, one space indent, no NaN, ending with a newline."""
+    path.parent.mkdir(parents=True, exist_ok=True)
+    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, allow_nan=False) + "\n", encoding="utf-8")
+
+
+def main(argv: list[str]) -> int:
+    """CLI: project_root out_dir; writes tablero.json and anios.json and prints a summary line."""
+    if len(argv) != N_ARGS:
+        raise ValueError(f"usage: site_export <project_root> <out_dir>; got {len(argv)} arguments")
+    root, out = Path(argv[0]), Path(argv[1])
+    names = {code: name for name, code in DEPT_CODES.items()}
+    tab = board(pd.read_csv(root / GAP_MAP), names)
+    yrs = years(pd.read_csv(root / YEAR_TABLE, dtype={"anio": str}))
+    write_json(tab, out / "tablero.json")
+    write_json(yrs, out / "anios.json")
+    counts = {s: sum(1 for r in tab["departamentos"] if r["estado"] == s) for s in ("above", "near", "below")}
+    sys.stdout.write(json.dumps({"departamentos": len(tab["departamentos"]), **counts}) + "\n")
+    return 0
+
+
+if __name__ == "__main__":
+    sys.exit(main(sys.argv[1:]))
```

Reference ran: `.venv/bin/python -m pytest -q` 1183 of 1183 (with the reference in `src/`, 2026-12-19).

## Known pitfalls
- Status and order use the unrounded shares; only the written `porcentaje` is rounded.
- `allow_nan=False` and `ensure_ascii=False` stay as written.
- The summary goes through `sys.stdout.write`, not `print`.

## How to work
- Create the new file with the write tool. Run commands from the current folder; don't `cd`. Keep your reasoning
  short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/site_export.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/site_export.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/site_export.py && .venv/bin/python -m ruff check src tests --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104 && .venv/bin/python -m mypy src/site_export.py --follow-imports=silent && .venv/bin/python -m pytest -q tests/test_site_export.py tests/test_src_hygiene.py`
