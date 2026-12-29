# Brief B-088: site data for the gap map (exact-code brief, edits to one file)

## Goal
Apply exactly the edits below to `src/site_export.py`. The tests in `tests/test_site_export.py` must pass. Do not
edit any test.

## Files to read (only these; everything else you need is in this brief)
- `src/site_export.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`,
  `config/`, `site/`, `tests/`** or any other file in `src/`.
- **Never run the module's `main` on real data and never run anything in the scripts folder**; the judge does.

## Context
M8, the gap map, the scroll map's last step. A new function writes each municipality's gap class at the 90% level
(more, less or none), with no class for a municipality whose emigrant count is suppressed, a flag for the four test
departments, and counts; `main` writes it as `brecha.json`.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/src/site_export.py b/src/site_export.py
index 3db9e15..3a575fb 100644
--- a/src/site_export.py
+++ b/src/site_export.py
@@ -16,6 +16,8 @@ DECIMALS = 2
 N_ARGS = 2
 GAP_MAP = "reports/gap_map.csv"
 YEAR_TABLE = "reports/emigrantes/emigrantes_departamento_anio.csv"
+GAP_LEVEL = 90
+CLASSES = {"mas": "more", "menos": "less", "ninguno": "none"}
 
 
 def status(share: float, national: float) -> str:
@@ -77,6 +79,25 @@ def years(t: pd.DataFrame) -> dict[str, Any]:
     return {"anios": labels, "departamentos": deps, "nacional": nacional}
 
 
+def gap(g: pd.DataFrame) -> dict[str, Any]:
+    """Return each municipality's gap class at GAP_LEVEL (None when its y is suppressed), its test flag and counts.
+
+    Rows sorted by muni_2002; clase is CLASSES[marca] for published rows only, so a suppressed municipality shows no
+    class; prueba is True for the test-department set; conteos counts more, less, none and hidden (None) rows.
+    """
+    rows = [
+        {
+            "id": int(r.muni_2002),
+            "clase": None if pd.isna(r.y) else CLASSES[str(r.marca)],
+            "prueba": r.conjunto == "prueba",
+        }
+        for r in g.sort_values("muni_2002").itertuples()
+    ]
+    conteos = {c: sum(1 for x in rows if x["clase"] == c) for c in ("more", "less", "none")}
+    conteos["hidden"] = sum(1 for x in rows if x["clase"] is None)
+    return {"nivel": GAP_LEVEL, "municipios": rows, "conteos": conteos}
+
+
 def write_json(obj: dict[str, Any], path: Path) -> None:
     """Write obj as UTF-8 JSON, one space indent, no NaN, ending with a newline."""
     path.parent.mkdir(parents=True, exist_ok=True)
@@ -84,15 +105,17 @@ def write_json(obj: dict[str, Any], path: Path) -> None:
 
 
 def main(argv: list[str]) -> int:
-    """CLI: project_root out_dir; writes tablero.json and anios.json and prints a summary line."""
+    """CLI: project_root out_dir; writes tablero.json, anios.json and brecha.json and prints a summary line."""
     if len(argv) != N_ARGS:
         raise ValueError(f"usage: site_export <project_root> <out_dir>; got {len(argv)} arguments")
     root, out = Path(argv[0]), Path(argv[1])
     names = {code: name for name, code in DEPT_CODES.items()}
-    tab = board(pd.read_csv(root / GAP_MAP), names)
+    gap_map = pd.read_csv(root / GAP_MAP)
+    tab = board(gap_map, names)
     yrs = years(pd.read_csv(root / YEAR_TABLE, dtype={"anio": str}))
     write_json(tab, out / "tablero.json")
     write_json(yrs, out / "anios.json")
+    write_json(gap(gap_map), out / "brecha.json")
     counts = {s: sum(1 for r in tab["departamentos"] if r["estado"] == s) for s in ("above", "near", "below")}
     sys.stdout.write(json.dumps({"departamentos": len(tab["departamentos"]), **counts}) + "\n")
     return 0
```

Reference ran: `.venv/bin/python -m pytest -q` 1194 of 1194 (with the reference in `src/`, 2026-12-19).

## Known pitfalls
- `CLASSES[str(r.marca)]` must raise on an unknown class (a test checks it); never `.get`.
- The class is `None` whenever `y` is missing, whatever `marca` says.

## How to work
- Small, targeted edits with the edit tool; never rewrite the whole file. Run commands from the current folder;
  don't `cd`. Keep your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/site_export.py`. Never create a
  test or probe file anywhere.

## Rules
- Only edit `src/site_export.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/site_export.py && .venv/bin/python -m ruff check src tests --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104 && .venv/bin/python -m mypy src/site_export.py --follow-imports=silent && .venv/bin/python -m pytest -q tests/test_site_export.py tests/test_src_hygiene.py`
