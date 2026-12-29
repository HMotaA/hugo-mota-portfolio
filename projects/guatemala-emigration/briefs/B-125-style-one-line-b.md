# Brief B-125: style findings in five command and Part 4 modules (exact-code brief, edits to 5 files)

## Goal
Edit the 5 files below exactly as the diff shows. The tests in `tests/test_style_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/target2018.py`
- `src/types_muni.py`
- `src/part4_final.py`
- `src/part4_locked.py`
- `src/part4_tables.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the style findings accepted as a baseline on 2026-12-16. The edits give a name to limits written as bare
numbers, and mark with a reason the few lines the rules allow (`# noqa: RULE - reason`). No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/part4_final.py b/src/part4_final.py
index d4b2e03..e8c4dfa 100644
--- a/src/part4_final.py
+++ b/src/part4_final.py
@@ -32,7 +32,7 @@ def resample(frame: pd.DataFrame, idx: np.ndarray) -> pd.DataFrame:
     return pd.concat(parts, ignore_index=True)
 
 
-def fit_full(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
+def fit_full(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,  # noqa: PLR0913 - one run's inputs, passed explicitly
              mlp_seed: int | None = None) -> np.ndarray:
     """Fit on tr and predict te; with mlp_seed the MLP is one network with that seed, else pf.fit_predict."""
     if name == "mlp" and mlp_seed is not None:
@@ -61,7 +61,7 @@ def final_map(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool
     return pooled_map(name, FOLDS_DIR) if recalibrate else (0.0, 1.0)
 
 
-def refit(b: int, name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str],
+def refit(b: int, name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str],  # noqa: PLR0913 - one run's inputs, passed explicitly
           ab: tuple[float, float], workdir: Path) -> Path:
     """Refit b as float32 workdir/refit_{b:03d}.npy (kept if present); temp dir workdir/tmp/{b:03d}, removed once saved.
 
@@ -82,7 +82,7 @@ def refit(b: int, name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: li
     return path
 
 
-def refits(name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str], ab: tuple[float, float],
+def refits(name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str], ab: tuple[float, float],  # noqa: PLR0913 - one run's inputs, passed explicitly
            workdir: Path, count: int = N_REFITS, workers: int = 1) -> np.ndarray:
     """Columns b < count from refit(b, ...), in order; workers > 1 runs the missing refits in a thread pool."""
     if workers < 1:
diff --git a/src/part4_locked.py b/src/part4_locked.py
index 6188d79..ef9405b 100644
--- a/src/part4_locked.py
+++ b/src/part4_locked.py
@@ -15,7 +15,7 @@ from src.dataset import DEPT_CODES
 from src.themes import load_config
 
 
-def locked_frame(cells_path: str, todos_csv: str, geo_csv: str, themes_json: str, test_json: str,
+def locked_frame(cells_path: str, todos_csv: str, geo_csv: str, themes_json: str, test_json: str,  # noqa: PLR0913 - one run's inputs, passed explicitly
                  keys: list[str]) -> pd.DataFrame:
     """Test-department cells with inputs from the development PCA and z-scores (fitted on non-test rows of todos)."""
     names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
@@ -53,7 +53,7 @@ def main(argv: list[str]) -> int:
     out.mkdir(parents=True, exist_ok=True)
     po.crossings(locked, p, None, [1])[1].to_csv(out / "bloqueados_cruce_1.csv", index=False)
     (out / "bloqueados.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
-    print(json.dumps(summary, sort_keys=True))
+    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/part4_tables.py b/src/part4_tables.py
index bc46868..d9c8a70 100644
--- a/src/part4_tables.py
+++ b/src/part4_tables.py
@@ -64,7 +64,7 @@ def shown(agg: pd.DataFrame, rows: list[str], cols: list[str]) -> np.ndarray:
     return shown
 
 
-def table(cells: pd.DataFrame, p: np.ndarray, refits: np.ndarray | None, rows: list[str], cols: list[str],
+def table(cells: pd.DataFrame, p: np.ndarray, refits: np.ndarray | None, rows: list[str], cols: list[str],  # noqa: PLR0913 - one run's inputs, passed explicitly
           show: np.ndarray | None = None) -> pd.DataFrame:
     """One crossing over cells (already in the window): counts, observed rate, model mean, refit interval.
 
diff --git a/src/target2018.py b/src/target2018.py
index aa3b9ee..cbd31f0 100644
--- a/src/target2018.py
+++ b/src/target2018.py
@@ -106,7 +106,7 @@ def main(argv: list[str]) -> int:
     codes = {DEPT_CODES[n] for n in names}
     table = aggregate(household_flags(load_households(hogar_csv), load_emigrants(migracion_csv),
                                        parent_codes(crosswalk_csv)))
-    print(json.dumps(split_and_write(table, codes, dev_out, sealed_out)))
+    print(json.dumps(split_and_write(table, codes, dev_out, sealed_out)))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/types_muni.py b/src/types_muni.py
index b269dbb..ce5239d 100644
--- a/src/types_muni.py
+++ b/src/types_muni.py
@@ -82,7 +82,7 @@ def main(argv: list[str]) -> int:
     df[["muni_2002", "departamento", "muestra", "tipo"]].to_csv(out / "asignacion.csv", index=False)
     summary = {"k": choice["k"], "estable": choice["estable"]}
     (out / "resumen.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
-    print(json.dumps(summary))
+    print(json.dumps(summary))  # noqa: T201 - one result line
     return 0
 
 
```

Reference ran: `.venv/bin/python -m pytest -q` (1362 of 1362), 2026-12-23.

## Known pitfalls
- Each `# noqa: RULE - reason` comment is copied whole, on the line the diff shows, with two spaces before the `#`.
- Never add another `# noqa` or `# type: ignore`, and never change a formula, a query or a docstring.
- Copy every line exactly; keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one file after another; never rewrite a whole file. Run commands from the
  current folder; don't `cd`.
- Never run the full test suite; the judge does. Never create a test or probe file.

## Rules
- Only edit `src/target2018.py`, `src/types_muni.py`, `src/part4_final.py`, `src/part4_locked.py`, `src/part4_tables.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_style_clean.py tests/test_target2018.py tests/test_types_muni.py tests/test_part4_final.py tests/test_part4_locked.py tests/test_part4_tables.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
