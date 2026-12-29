# Brief B-120: style findings in the Part 2 and spatial modules (exact-code brief, edits to 6 files)

## Goal
Edit the 6 files below exactly as the diff shows. The tests in `tests/test_style_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/part2.py`
- `src/spatial.py`
- `src/spatial_refits.py`
- `src/spatial_stability.py`
- `src/residual_checks.py`
- `src/rlog.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the style findings accepted as a baseline on 2026-12-16. The edits give a name to limits written as bare
numbers, and mark with a reason the few lines the rules allow (`# noqa: RULE - reason`). No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/part2.py b/src/part2.py
index 51403bf..e773eb5 100644
--- a/src/part2.py
+++ b/src/part2.py
@@ -17,6 +17,7 @@ from src.themes import build_indices, load_config
 SEED = 20261208
 N_SUB = 200
 DROP = 3
+MIN_SIGN = 0.8
 WORKERS = 8
 EARLIER = "emig_previa_1992_2002_pct"
 NODES = {
@@ -101,7 +102,7 @@ def summarise(main: pd.DataFrame, subs: list[pd.DataFrame], specs: list[tuple[st
                  for s in subs]
         agree.append(float(np.mean(np.array(signs) == np.sign(r["estimado"]))))
     m["signo_estable"] = agree
-    m["estable"] = ((m["ic_inf"] > 0) | (m["ic_sup"] < 0)) & (m["signo_estable"] >= 0.8)
+    m["estable"] = ((m["ic_inf"] > 0) | (m["ic_sup"] < 0)) & (m["signo_estable"] >= MIN_SIGN)
     return m.reset_index(drop=True)
 
 
@@ -117,7 +118,7 @@ def main(argv: list[str]) -> int:
         subs = list(pool.map(lambda dr: fit(frame[~frame["departamento"].isin(dr)], specs, r_script, "bam"), drops))
     out = summarise(main_fit, subs, specs)
     out.to_csv(out_csv, index=False)
-    print(json.dumps({"filas": len(out), "estables": int(out["estable"].sum())}))
+    print(json.dumps({"filas": len(out), "estables": int(out["estable"].sum())}))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/residual_checks.py b/src/residual_checks.py
index 2958101..2336add 100644
--- a/src/residual_checks.py
+++ b/src/residual_checks.py
@@ -16,6 +16,7 @@ from src.themes import load_config
 
 WORKERS = 6
 N_BINS = 10
+ALPHA = 0.05
 
 
 def re_table(frame: pd.DataFrame, specs: list[tuple[str, list[str]]], r_script: Path, neighbours: Path) -> pd.DataFrame:
@@ -45,8 +46,7 @@ def checks(table: pd.DataFrame, frame: pd.DataFrame, w: np.ndarray) -> tuple[pd.
     """Curvature rows (Holm across all), decile rows and one Moran row per model; frame and w in muni order."""
     curv, dec, mor = [], [], []
     for model, g in table.groupby("modelo", sort=False):
-        g = g.set_index("muni_2002").loc[frame["muni_2002"]]
-        re = g["re"].to_numpy()
+        re = g.set_index("muni_2002").loc[frame["muni_2002"], "re"].to_numpy()
         i, p = spatial.moran_test(re, w, spatial.N_PERM, spatial.SEED)
         mor.append({"modelo": model, "moran_i": i, "p_permutacion": p})
         for c in part2.NODES[model.removesuffix("_directo")]:
@@ -55,7 +55,7 @@ def checks(table: pd.DataFrame, frame: pd.DataFrame, w: np.ndarray) -> tuple[pd.
             dec.append(deciles(re, z).assign(modelo=model, termino=c))
     cv = pd.DataFrame(curv)
     cv["p_holm"] = multipletests(cv["p_cuadrado"], method="holm")[1]
-    cv["curvatura"] = cv["p_holm"] < 0.05
+    cv["curvatura"] = cv["p_holm"] < ALPHA
     return cv, pd.concat(dec, ignore_index=True), pd.DataFrame(mor)
 
 
@@ -72,8 +72,8 @@ def main(argv: list[str]) -> int:
     cv.to_csv(out / "curvatura.csv", index=False)
     dec.to_csv(out / "deciles.csv", index=False)
     mor.to_csv(out / "moran.csv", index=False)
-    print(json.dumps({"modelos": len(mor), "curvatura": int(cv["curvatura"].sum()),
-                      "moran_p05": int((mor["p_permutacion"] < 0.05).sum())}))
+    print(json.dumps({"modelos": len(mor), "curvatura": int(cv["curvatura"].sum()),  # noqa: T201 - one result line
+                      "moran_p05": int((mor["p_permutacion"] < ALPHA).sum())}))
     return 0
 
 
diff --git a/src/rlog.py b/src/rlog.py
index 04f3925..5e8b80b 100644
--- a/src/rlog.py
+++ b/src/rlog.py
@@ -11,7 +11,8 @@ RError = subprocess.CalledProcessError
 
 def run_rscript(cmd: list[str]) -> subprocess.CompletedProcess[str]:
     """Run cmd with LANGUAGE=en; append stderr to $R_STDERR_LOG if set, else warn with it; raise on failure."""
-    r = subprocess.run(cmd, capture_output=True, text=True, env=os.environ | {"LANGUAGE": "en"})
+    env = os.environ | {"LANGUAGE": "en"}
+    r = subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)  # noqa: S603 - our own R scripts
     log = os.environ.get(LOG_VAR)
     if log:
         with Path(log).open("a", encoding="utf-8") as f:
diff --git a/src/spatial.py b/src/spatial.py
index 9674c08..19765ce 100644
--- a/src/spatial.py
+++ b/src/spatial.py
@@ -17,6 +17,7 @@ from src.themes import load_config
 
 SEED = 20261208
 N_PERM = 999
+ALPHA = 0.05
 CAP_KM = 100.0
 WORKERS = 6
 
@@ -48,7 +49,7 @@ def moran_test(z: np.ndarray, w: np.ndarray, n_perm: int, seed: int) -> tuple[fl
     return i, float((1 + (perm >= i).sum()) / (n_perm + 1))
 
 
-def run_r(r_script: Path, mode: str, frame: pd.DataFrame, neighbours: Path, terms: list[str],
+def run_r(r_script: Path, mode: str, frame: pd.DataFrame, neighbours: Path, terms: list[str],  # noqa: PLR0913 - one run's inputs, passed explicitly
           name: str = "") -> pd.DataFrame:
     """Run the R script in one mode on a temporary copy of the frame; return its table."""
     with tempfile.TemporaryDirectory() as tmp:
@@ -74,10 +75,10 @@ def main(argv: list[str]) -> int:
     out = Path(out_dir)
     out.mkdir(parents=True, exist_ok=True)
     summary = {"moran_i": round(i, 6), "p_permutacion": p, "enlaces": int((w > 0).sum() // 2), "municipios": len(w),
-               "dispara": bool(p < 0.05)}
+               "dispara": bool(p < ALPHA)}
     (out / "moran.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n", encoding="utf-8")
     pd.concat(sens, ignore_index=True).to_csv(out / "sensibilidad_espacial.csv", index=False)
-    print(json.dumps(summary, sort_keys=True))
+    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/spatial_refits.py b/src/spatial_refits.py
index 4e86797..473d2df 100644
--- a/src/spatial_refits.py
+++ b/src/spatial_refits.py
@@ -14,6 +14,7 @@ from src.rlog import RError
 from src.themes import load_config
 
 N_MODELS = 10
+MIN_ARGS = 7
 
 
 def job_path(work: Path, grafo: str, modelo: str, k: int) -> Path:
@@ -21,7 +22,7 @@ def job_path(work: Path, grafo: str, modelo: str, k: int) -> Path:
     return work / grafo / modelo / f"{k:03d}.csv"
 
 
-def run_job(frame: pd.DataFrame, drop: tuple[int, ...], grafo: str, nb_csv: Path, modelo: str, terms: list[str],
+def run_job(frame: pd.DataFrame, drop: tuple[int, ...], grafo: str, nb_csv: Path, modelo: str, terms: list[str],  # noqa: PLR0913 - one run's inputs, passed explicitly
             k: int, r_script: Path, work: Path) -> Path:
     """Fit one refit without the drop departments unless its .csv or .fail exists; write a part file, then rename."""
     out = job_path(work, grafo, modelo, k)
@@ -44,7 +45,7 @@ def run_job(frame: pd.DataFrame, drop: tuple[int, ...], grafo: str, nb_csv: Path
     return out
 
 
-def run_all(frame: pd.DataFrame, drops: list[tuple[int, ...]], graphs: dict[str, Path],
+def run_all(frame: pd.DataFrame, drops: list[tuple[int, ...]], graphs: dict[str, Path],  # noqa: PLR0913 - one run's inputs, passed explicitly
             specs: list[tuple[str, list[str]]], r_script: Path, work: Path, workers: int) -> list[Path]:
     """Every (graph, model, subset) refit, in that order; workers > 1 runs them in a thread pool of that size."""
     if workers < 1:
@@ -59,7 +60,7 @@ def run_all(frame: pd.DataFrame, drops: list[tuple[int, ...]], graphs: dict[str,
 
 def main(argv: list[str]) -> int:
     """CLI: dataset_csv geo_csv themes_json r_script work_dir workers grafo=neighbours_csv [more grafo=...]."""
-    if len(argv) < 7:
+    if len(argv) < MIN_ARGS:
         raise ValueError("need at least 7 arguments")
     data_csv, geo_csv, themes_json, r_script, work_dir, workers = argv[:6]
     graphs: dict[str, Path] = {}
@@ -75,7 +76,7 @@ def main(argv: list[str]) -> int:
     os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"], "1"))
     paths = run_all(frame, drops, graphs, p2.model_specs()[:N_MODELS], Path(r_script), Path(work_dir),
                     int(workers))
-    print(json.dumps({"ajustes": len(paths), "fallidos": sum(p.suffix == ".fail" for p in paths)}))
+    print(json.dumps({"ajustes": len(paths), "fallidos": sum(p.suffix == ".fail" for p in paths)}))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/spatial_stability.py b/src/spatial_stability.py
index 7d148b0..7d5a832 100644
--- a/src/spatial_stability.py
+++ b/src/spatial_stability.py
@@ -12,6 +12,7 @@ from src import part2 as p2
 
 Z95 = 1.959963984540054
 MAX_FAIL = 0.1
+MIN_ARGS = 4
 COLUMNS = ["modelo", "termino", "estimado", "ee", "ic_inf", "ic_sup", "signo_estable", "ajustes_ok",
            "ajustes_fallidos", "estable_espacial", "estable_parte2", "lectura"]
 
@@ -52,10 +53,10 @@ def stability(full: pd.DataFrame, refits: pd.DataFrame, fails: dict[str, int], p
             spatial: object = pd.NA
             reading = "no evaluable"
         else:
-            spatial = bool((lo > 0 or hi < 0) and share >= 0.8)
+            spatial = bool((lo > 0 or hi < 0) and share >= p2.MIN_SIGN)
             reading = ("se mantiene" if spatial else "cambia") if part2_stable else ""
         rows.append({"modelo": r.modelo, "termino": r.termino, "estimado": r.estimado, "ee": r.ee,
-                     "ic_inf": lo, "ic_sup": hi, "signo_estable": share, "ajustes_ok": int(len(s)),
+                     "ic_inf": lo, "ic_sup": hi, "signo_estable": share, "ajustes_ok": len(s),
                      "ajustes_fallidos": fails[r.modelo], "estable_espacial": spatial,
                      "estable_parte2": part2_stable, "lectura": reading})
     out = pd.DataFrame(rows, columns=COLUMNS)
@@ -66,7 +67,7 @@ def stability(full: pd.DataFrame, refits: pd.DataFrame, fails: dict[str, int], p
 def summary(t: pd.DataFrame) -> dict[str, Any]:
     """Count for one graph: terms, Part 2 stable, spatially stable, held, changed, not assessable, failed refits."""
     per_model = t.drop_duplicates("modelo")["ajustes_fallidos"]
-    return {"terminos": int(len(t)), "estables_parte2": int(t["estable_parte2"].sum()),
+    return {"terminos": len(t), "estables_parte2": int(t["estable_parte2"].sum()),
             "estables_espaciales": int(t["estable_espacial"].fillna(False).sum()),
             "se_mantiene": int((t["lectura"] == "se mantiene").sum()), "cambia": int((t["lectura"] == "cambia").sum()),
             "no_evaluable": int((t["lectura"] == "no evaluable").sum()), "ajustes_fallidos": int(per_model.sum())}
@@ -74,7 +75,7 @@ def summary(t: pd.DataFrame) -> dict[str, Any]:
 
 def main(argv: list[str]) -> int:
     """CLI: work_dir part2_csv out_dir grafo=full_csv ...; writes estabilidad_{grafo}.csv and resumen.json."""
-    if len(argv) < 4:
+    if len(argv) < MIN_ARGS:
         raise ValueError("expected at least 4 arguments")
     work, part2_csv, out_dir = Path(argv[0]), Path(argv[1]), Path(argv[2])
     modelos = [name for name, _ in p2.model_specs()[:10]]
@@ -88,7 +89,7 @@ def main(argv: list[str]) -> int:
         t.to_csv(out_dir / f"estabilidad_{grafo}.csv", index=False)
         res[grafo] = summary(t)
     (out_dir / "resumen.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
-    print(json.dumps(res))
+    print(json.dumps(res))  # noqa: T201 - one result line
     return 0
 
 
```

Reference ran: `.venv/bin/python -m pytest -q` (1362 of 1362), 2026-12-23.

## Known pitfalls
- Each `# noqa: RULE - reason` comment is copied whole, on the line the diff shows, with two spaces before the `#`.
- Never add another `# noqa` or `# type: ignore`, and never change a formula, a query or a docstring.
- `src/spatial_stability.py` uses `p2.MIN_SIGN`, the constant added to `src/part2.py`.
- Copy every line exactly; keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one file after another; never rewrite a whole file. Run commands from the
  current folder; don't `cd`.
- Never run the full test suite; the judge does. Never create a test or probe file.

## Rules
- Only edit `src/part2.py`, `src/spatial.py`, `src/spatial_refits.py`, `src/spatial_stability.py`, `src/residual_checks.py`, `src/rlog.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_style_clean.py tests/test_part2.py tests/test_spatial.py tests/test_spatial_refits.py tests/test_spatial_stability.py tests/test_residual_checks.py tests/test_rlog.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
