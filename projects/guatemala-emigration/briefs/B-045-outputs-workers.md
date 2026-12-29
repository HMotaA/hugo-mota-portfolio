# Brief B-045: pass the refit worker count through the Part 4 output runner (exact-code brief)

## Goal
Change `src/part4_outputs.py` exactly as the diff below shows. The tests in `tests/test_part4_outputs.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `src/part4_outputs.py`, `tests/test_part4_outputs.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`** or any other file in `src/`.
- **Never open, print or run anything on `sealed/` or the raw census files**; the judge runs the module.

## Context
`fn.refits` now takes `workers` (refits run at once). The runner gets an optional 9th CLI argument for it
(default 1) and refuses any other argument count.

## The change (apply with small targeted edits using the edit tool; do not rewrite the whole file)
```diff
--- a/src/part4_outputs.py
+++ b/src/part4_outputs.py
@@ -56,12 +56,16 @@
 
 
 def main(argv: list[str]) -> int:
-    """CLI: cells dataset_dev geo themes test_json bakeoff_json workdir out_dir; aggregates only in out_dir.
+    """CLI: cells dataset_dev geo themes test_json bakeoff_json workdir out_dir [workers]; aggregates only in out_dir.
 
     Writes cruce_1.csv .. cruce_8.csv, coeficientes.csv and resumen.json. The final predictions are kept in
-    workdir/final_p.npy and read back if present (resume), like the refits.
+    workdir/final_p.npy and read back if present (resume), like the refits. workers (default 1) is the number of
+    refits run at once; the output does not depend on it.
     """
-    cells_path, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, workdir, out_dir = argv
+    if len(argv) not in (8, 9):
+        raise ValueError("expected 8 or 9 arguments")
+    cells_path, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, workdir, out_dir = argv[:8]
+    workers = int(argv[8]) if len(argv) == 9 else 1
     win = json.loads(Path(bakeoff_json).read_text(encoding="utf-8"))
     name = win["ganador"]
     frame = dev_frame(cells_path, dataset_csv, geo_csv, themes_json, test_json, p4.CORE, False)
@@ -73,7 +77,7 @@
         p = fn.fit_full(name, frame, frame, p4.CORE, work / "final")
         np.save(path, p if ab == (0.0, 1.0) else pf.apply_map(p, ab))
     p = np.load(path)
-    refits = fn.refits(name, frame, frame, p4.CORE, ab, work / "refits")
+    refits = fn.refits(name, frame, frame, p4.CORE, ab, work / "refits", workers=workers)
     tables = crossings(frame, p, refits, list(range(1, 9)))
     coef, info = coefficients(frame, p4.CORE, work / "coef")
     out = Path(out_dir)
```

## How to work
- Make the edits with the edit tool, one hunk at a time; then run the checks. Fix only what a check reports.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only edit `src/part4_outputs.py`. No other file. The file ends with exactly one newline.
- After your last edit, run **both** of these again, pytest **and** ruff, and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_outputs.py tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
