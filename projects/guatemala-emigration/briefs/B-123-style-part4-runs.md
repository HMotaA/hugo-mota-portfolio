# Brief B-123: style findings in the Part 4 run modules (exact-code brief, edits to 3 files)

## Goal
Edit the 3 files below exactly as the diff shows. The tests in `tests/test_style_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/part4_bakeoff.py`
- `src/part4_outputs.py`
- `src/part4_robust.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the style findings accepted as a baseline on 2026-12-16. The edits give a name to limits written as bare
numbers, and mark with a reason the few lines the rules allow (`# noqa: RULE - reason`). No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/part4_bakeoff.py b/src/part4_bakeoff.py
index e197dac..a618913 100644
--- a/src/part4_bakeoff.py
+++ b/src/part4_bakeoff.py
@@ -83,11 +83,11 @@ def main(argv: list[str]) -> int:
     pd.DataFrame(steps).to_csv(out / "pasos.csv", index=False)
     pd.concat(rel, ignore_index=True).to_csv(out / "fiabilidad.csv", index=False)
     pd.DataFrame(members).to_csv(out / "mlp_miembros.csv", index=False)
-    summary = {"ganador": win, "calificados": qualified, "recalibrados": [m for m in sc.ORDER if len(
-        [r for r in rows if r["modelo"] == m]) == 2], "departamentos": len(dept["logistica"]),
+    summary = {"ganador": win, "calificados": qualified, "recalibrados": [
+        r["modelo"] for r in rows if r["version"] == "recalibrado"], "departamentos": len(dept["logistica"]),
         "celdas": len(pred), "persona_anios": int(py.sum()), "eventos": int(ev.sum())}
     (out / "ganador.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
-    print(json.dumps(summary, sort_keys=True))
+    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/part4_outputs.py b/src/part4_outputs.py
index b4a8472..0f67fea 100644
--- a/src/part4_outputs.py
+++ b/src/part4_outputs.py
@@ -16,10 +16,11 @@ from src.dataset import DEPT_CODES
 from src.rlog import run_rscript
 from src.themes import load_config
 
+N_ARGS = 8
 COEF_SCRIPT = Path(__file__).with_name("part4_coef.R")
 
 
-def dev_frame(cells_path: str, dataset_csv: str, geo_csv: str, themes_json: str, test_json: str, keys: list[str],
+def dev_frame(cells_path: str, dataset_csv: str, geo_csv: str, themes_json: str, test_json: str, keys: list[str],  # noqa: PLR0913 - one run's inputs, passed explicitly
               drop_unlisted: bool) -> pd.DataFrame:
     """Development cells collapsed on keys with the municipal inputs (test departments removed first)."""
     names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
@@ -63,10 +64,10 @@ def main(argv: list[str]) -> int:
     workdir/final_p.npy and read back if present (resume), like the refits. workers (default 1) is the number of
     refits run at once; the output does not depend on it.
     """
-    if len(argv) not in (8, 9):
+    if len(argv) not in (N_ARGS, N_ARGS + 1):
         raise ValueError("expected 8 or 9 arguments")
-    cells_path, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, workdir, out_dir = argv[:8]
-    workers = int(argv[8]) if len(argv) == 9 else 1
+    cells_path, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, workdir, out_dir = argv[:N_ARGS]
+    workers = int(argv[N_ARGS]) if len(argv) > N_ARGS else 1
     win = json.loads(Path(bakeoff_json).read_text(encoding="utf-8"))
     name = win["ganador"]
     frame = dev_frame(cells_path, dataset_csv, geo_csv, themes_json, test_json, p4.CORE, False)
@@ -91,7 +92,7 @@ def main(argv: list[str]) -> int:
                "refits": int(refits.shape[1]), "celdas": len(frame), "persona_anios_ventana": int(frame["py"][w].sum()),
                "eventos_ventana": int(frame["ev"][w].sum()), "coef_convergio": info["convergio"]}
     (out / "resumen.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
-    print(json.dumps(summary, sort_keys=True))
+    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/part4_robust.py b/src/part4_robust.py
index 622ed96..290d9fb 100644
--- a/src/part4_robust.py
+++ b/src/part4_robust.py
@@ -17,6 +17,7 @@ from src import part4_outputs as po
 from src import part4_tables as tb
 
 N_IMP = 20
+N_ARGS = 10
 
 
 def predict(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool, workdir: Path) -> np.ndarray:
@@ -27,7 +28,7 @@ def predict(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool,
     return p if ab == (0.0, 1.0) else pf.apply_map(p, ab)
 
 
-def b_prediction(
+def b_prediction(  # noqa: PLR0913 - one run's inputs, passed explicitly
     i: int, cells_dir: str, data: tuple[str, str, str, str], name: str, recalibrate: bool, work: Path
 ) -> Path:
     """Imputation i's predictions as work/b/p_{i:02d}.npy; kept if present; written to a part file, then renamed."""
@@ -42,7 +43,7 @@ def b_prediction(
     return path
 
 
-def b_predictions(
+def b_predictions(  # noqa: PLR0913 - one run's inputs, passed explicitly
     cells_dir: str, data: tuple[str, str, str, str], name: str, recalibrate: bool, work: Path, workers: int
 ) -> list[Path]:
     """All N_IMP prediction files, in order; workers > 1 runs the missing fits in a thread pool of that size."""
@@ -72,6 +73,19 @@ def combine(tables: list[pd.DataFrame], keys: list[str]) -> pd.DataFrame:
                          "p_modelo_min": g["p_modelo"].min(), "p_modelo_max": g["p_modelo"].max()}).reset_index()
 
 
+def write_b(paths: list[Path], cells_dir: str, data: tuple[str, str, str, str], a_dir: Path, out: Path) -> None:
+    """Crossings 1-8 of run (b), combined over the imputations in paths, with run (a)'s mask -> b_cruce_{n}.csv."""
+    per: dict[int, list[pd.DataFrame]] = {n: [] for n in range(1, 9)}
+    for i, path in enumerate(paths):
+        frame = po.dev_frame(str(Path(cells_dir) / f"cells_b_{i:02d}.parquet"), *data, p4.CORE, False)
+        for n, t in po.crossings(frame, np.load(path), None, list(range(1, 9))).items():
+            per[n].append(t)
+    for n, ts in per.items():
+        keys = [k for part in tb.CROSSINGS[n] for k in part]
+        base = pd.read_csv(a_dir / f"cruce_{n}.csv")
+        masked(combine(ts, keys).assign(mostrado=True), base, keys).to_csv(out / f"b_cruce_{n}.csv", index=False)
+
+
 def main(argv: list[str]) -> int:
     """CLI: mode cells_dir dataset_dev geo themes test_json bakeoff_json a_dir workdir out_dir [workers].
 
@@ -83,10 +97,10 @@ def main(argv: list[str]) -> int:
     crossings 1-8, combined over imputations, run (a)'s mask from a_dir/cruce_{n}.csv -> b_cruce_{n}.csv.
     sensibilidad: the winner without unlisted households, crossings 1, 2 -> sensibilidad_cruce_{n}.csv.
     """
-    if len(argv) not in (10, 11):
+    if len(argv) not in (N_ARGS, N_ARGS + 1):
         raise ValueError("expected 10 or 11 arguments")
-    mode, cells_dir, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, a_dir, workdir, out_dir = argv[:10]
-    workers = int(argv[10]) if len(argv) == 11 else 1
+    mode, cells_dir, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, a_dir, workdir, out_dir = argv[:N_ARGS]
+    workers = int(argv[N_ARGS]) if len(argv) > N_ARGS else 1
     win = json.loads(Path(bakeoff_json).read_text(encoding="utf-8"))
     name, recal = win["ganador"], set(win["recalibrados"])
     data = (dataset_csv, geo_csv, themes_json, test_json)
@@ -101,15 +115,7 @@ def main(argv: list[str]) -> int:
                 t.to_csv(out / f"extendido_{m}_cruce_{n}.csv", index=False)
     elif mode == "b":
         paths = b_predictions(cells_dir, data, name, name in recal, work, workers)
-        per: dict[int, list[pd.DataFrame]] = {n: [] for n in range(1, 9)}
-        for i, path in enumerate(paths):
-            frame = po.dev_frame(str(Path(cells_dir) / f"cells_b_{i:02d}.parquet"), *data, p4.CORE, False)
-            for n, t in po.crossings(frame, np.load(path), None, list(range(1, 9))).items():
-                per[n].append(t)
-        for n, ts in per.items():
-            keys = sum(tb.CROSSINGS[n], [])
-            base = pd.read_csv(Path(a_dir) / f"cruce_{n}.csv")
-            masked(combine(ts, keys).assign(mostrado=True), base, keys).to_csv(out / f"b_cruce_{n}.csv", index=False)
+        write_b(paths, cells_dir, data, Path(a_dir), out)
     elif mode == "sensibilidad":
         frame = po.dev_frame(cells_a, *data, p4.CORE, True)
         p = predict(name, frame, p4.CORE, name in recal, work / "sensibilidad")
```

Reference ran: `.venv/bin/python -m pytest -q` (1362 of 1362), 2026-12-23.

## Known pitfalls
- Each `# noqa: RULE - reason` comment is copied whole, on the line the diff shows, with two spaces before the `#`.
- Never add another `# noqa` or `# type: ignore`, and never change a formula, a query or a docstring.
- In `src/part4_robust.py`, the loops leave `main` and become the new function `write_b`, placed just above `main`; `main`
  calls it with `Path(a_dir)`.
- Copy every line exactly; keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one file after another; never rewrite a whole file. Run commands from the
  current folder; don't `cd`.
- Never run the full test suite; the judge does. Never create a test or probe file.

## Rules
- Only edit `src/part4_bakeoff.py`, `src/part4_outputs.py`, `src/part4_robust.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_style_clean.py tests/test_part4_bakeoff.py tests/test_part4_outputs.py tests/test_part4_robust.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
