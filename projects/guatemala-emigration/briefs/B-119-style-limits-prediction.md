# Brief B-119: style findings in the prediction, diagram and municipal check modules (exact-code brief, edits to 6 files)

## Goal
Edit the 6 files below exactly as the diff shows. The tests in `tests/test_style_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/compare.py`
- `src/seed_check.py`
- `src/dagchecks.py`
- `src/gap_map.py`
- `src/gmm_full_check.py`
- `src/knn_graph.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the style findings accepted as a baseline on 2026-12-16. The edits give a name to limits written as bare
numbers, and mark with a reason the few lines the rules allow (`# noqa: RULE - reason`). No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/compare.py b/src/compare.py
index ebcba05..041246b 100644
--- a/src/compare.py
+++ b/src/compare.py
@@ -19,6 +19,8 @@ from src.themes import load_config
 THRESHOLD = 0.5
 N_BOOT = 2000
 MODELS = ["a", "b", "c", "d", "e", "e_lineal"]
+SLOPE_MIN, SLOPE_MAX = 0.8, 1.2
+COVER_MIN, COVER_MAX = 0.80, 0.97
 WORKERS = 9
 THREAD_VARS = ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"]
 
@@ -53,7 +55,7 @@ def scores(pred: pd.DataFrame) -> pd.DataFrame:
         rows.append({"modelo": m, "mae_municipio": float(err.mean()),
                      "mae_hogar": float(np.average(err, weights=p["n"])),
                      "pendiente": slope, "cobertura_90": cover,
-                     "calibrado": bool(0.8 <= slope <= 1.2 and 0.80 <= cover <= 0.97)})
+                     "calibrado": bool(SLOPE_MIN <= slope <= SLOPE_MAX and COVER_MIN <= cover <= COVER_MAX)})
     return pd.DataFrame(rows)
 
 
@@ -94,7 +96,7 @@ def main(argv: list[str]) -> int:
     sc.to_csv(out / "puntajes.csv", index=False)
     cp.to_csv(out / "comparacion.csv", index=False)
     (out / "ajustes.json").write_text(json.dumps(notes, indent=1, sort_keys=True) + "\n", encoding="utf-8")
-    print(json.dumps({"supera_b": cp.loc[cp["supera_b"], "modelo"].tolist()}))
+    print(json.dumps({"supera_b": cp.loc[cp["supera_b"], "modelo"].tolist()}))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/dagchecks.py b/src/dagchecks.py
index bf7b1e1..eab9eb6 100644
--- a/src/dagchecks.py
+++ b/src/dagchecks.py
@@ -16,6 +16,7 @@ SEED = 20261208
 N_BOOT = 2000
 RHO = 0.3
 ALPHA = 0.05
+MIN_POWER = 0.8
 
 
 def residual(y: np.ndarray, z: np.ndarray) -> np.ndarray:
@@ -82,7 +83,8 @@ def run_checks(
     out = pd.DataFrame(rows)
     out["falla_holm"] = multipletests(out["p_boot"], alpha=ALPHA, method="holm")[0]
     out["falla_sin_ajuste"] = out["p_boot"] < ALPHA
-    out["estado"] = np.where(out["falla_holm"], "falla", np.where(out["potencia"] >= 0.8, "pasa", "no informativa"))
+    informative = np.where(out["potencia"] >= MIN_POWER, "pasa", "no informativa")
+    out["estado"] = np.where(out["falla_holm"], "falla", informative)
     return out
 
 
@@ -106,7 +108,7 @@ def main(argv: list[str]) -> int:
     out_csv.parent.mkdir(parents=True, exist_ok=True)
     out.to_csv(out_csv, index=False)
     summary = {f"ronda_{k}": out[out["ronda"] == k]["estado"].value_counts().to_dict() for k in (1, 2)}
-    print(json.dumps(summary, sort_keys=True))
+    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/gap_map.py b/src/gap_map.py
index 814bd71..1f015c2 100644
--- a/src/gap_map.py
+++ b/src/gap_map.py
@@ -9,6 +9,7 @@ import numpy as np
 import pandas as pd
 from scipy.special import expit, logit
 
+N_ARGS = 4
 Z90 = 1.6448536269514722
 Z95 = 1.959963984540054
 COLUMNS = ["muni_2002", "departamento", "conjunto", "y", "n", "observado", "predicho", "brecha", "brecha_lo",
@@ -62,13 +63,13 @@ def summary(t: pd.DataFrame) -> dict[str, Any]:
     def counts(x: pd.DataFrame) -> dict[str, Any]:
         return {col: {k: int((x[col] == k).sum()) for k in keys} for col in ("marca", "marca_95")}
 
-    return {"municipios": int(len(t)), "total": counts(t),
+    return {"municipios": len(t), "total": counts(t),
             "por_conjunto": {c: counts(t[t["conjunto"] == c]) for c in ("desarrollo", "prueba")}}
 
 
 def main(argv: list[str]) -> int:
     """CLI: dev_predictions_csv test_predictions_csv out_csv out_json."""
-    if len(argv) != 4:
+    if len(argv) != N_ARGS:
         raise ValueError("usage: dev_predictions_csv test_predictions_csv out_csv out_json")
     dev_csv, test_csv, out_csv, out_json = argv
     t = gap_table(load_predictions(dev_csv, test_csv))
diff --git a/src/gmm_full_check.py b/src/gmm_full_check.py
index d6163c1..007db8b 100644
--- a/src/gmm_full_check.py
+++ b/src/gmm_full_check.py
@@ -17,6 +17,9 @@ from src.dataset import DEPT_CODES
 from src.step9 import test_frames
 from src.themes import load_config
 
+HIGH_TYPE = 2
+N_ARGS = 6
+
 
 def fit_full(x: np.ndarray, k: int, seed: int, n_init: int) -> GaussianMixture:
     """Full-covariance mixture with k components, k-means starts, fixed seed (otherwise as gmm_types.fit_gmm)."""
@@ -51,7 +54,7 @@ def verdict(diag_types: np.ndarray, full_labels: np.ndarray, frame: pd.DataFrame
     sh = tm.shares(frame.assign(muestra="desarrollo", tipo=full_labels))
     rates = {int(row["tipo"]): float(row["cuota_2018"]) for _, row in sh.iterrows()}
     higher = max(rates, key=lambda t: rates[t])
-    held = ari >= gt.ARI_MIN and m[higher] == 2
+    held = ari >= gt.ARI_MIN and m[higher] == HIGH_TYPE
     return {"ari_k2": ari, "emparejamiento": {str(f): d for f, d in m.items()},
             "cuotas": sh.drop(columns=["muestra"]).to_dict("records"),
             "tipo_mayor_cuota": int(higher), "lectura": "se mantiene" if held else "cambia"}
@@ -59,7 +62,7 @@ def verdict(diag_types: np.ndarray, full_labels: np.ndarray, frame: pd.DataFrame
 
 def main(argv: list[str]) -> int:
     """CLI: dataset_all geo themes test_json assignment_csv out_dir; writes full_cov.csv and full_cov_resumen.json."""
-    if len(argv) != 6:
+    if len(argv) != N_ARGS:
         raise ValueError("usage: dataset_all geo themes test_json assignment_csv out_dir")
     data_csv, geo_csv, themes_json, test_json, assign_csv, out_dir = argv
     names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
@@ -79,7 +82,7 @@ def main(argv: list[str]) -> int:
     pd.DataFrame(out["cuotas"]).to_csv(out_path / "full_cov_cuotas.csv", index=False)
     (out_path / "full_cov_resumen.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n",
                                                     encoding="utf-8")
-    print(json.dumps({"ari_k2": round(out["ari_k2"], 4), "k_mejor_full": out["k_mejor_full"],
+    print(json.dumps({"ari_k2": round(out["ari_k2"], 4), "k_mejor_full": out["k_mejor_full"],  # noqa: T201 - one result line
                       "lectura": out["lectura"]}))
     return 0
 
diff --git a/src/knn_graph.py b/src/knn_graph.py
index bee175b..7e28bd5 100644
--- a/src/knn_graph.py
+++ b/src/knn_graph.py
@@ -10,6 +10,7 @@ import pandas as pd
 from src.geo2018 import haversine_km
 
 K = 5
+FAR_KM = 100
 
 
 def knn_edges(geo: pd.DataFrame, ids: list[int], k: int) -> pd.DataFrame:
@@ -37,7 +38,8 @@ def main(argv: list[str]) -> int:
     ids = pd.read_csv(data_csv)["muni_2002"].tolist()
     e = knn_edges(pd.read_csv(geo_csv), ids, K)
     e.to_csv(out_csv, index=False, lineterminator="\n")
-    print(json.dumps({"k": K, "municipios": len(ids), "aristas": len(e), "sobre_100_km": int((e["km"] > 100).sum())}))
+    far = int((e["km"] > FAR_KM).sum())
+    print(json.dumps({"k": K, "municipios": len(ids), "aristas": len(e), "sobre_100_km": far}))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/seed_check.py b/src/seed_check.py
index e54728d..67d4186 100644
--- a/src/seed_check.py
+++ b/src/seed_check.py
@@ -14,7 +14,7 @@ from sklearn.metrics import adjusted_rand_score
 
 from src import gmm_types as gt
 from src import predict_base as pb
-from src.compare import THREAD_VARS
+from src.compare import COVER_MAX, COVER_MIN, SLOPE_MAX, SLOPE_MIN, THREAD_VARS
 from src.dataset import DEPT_CODES
 from src.predict_ml import model_e
 from src.step9 import test_frames
@@ -59,7 +59,8 @@ def score(p: pd.DataFrame) -> dict[str, Any]:
     slope = float(np.polyfit(logit(p["pred"]), pb.emp_logit(p["y"], p["n"]), 1)[0])
     cover = float(((obs >= p["lo"]) & (obs <= p["hi"])).mean())
     return {"mae_municipio": float(err.mean()), "mae_hogar": float(np.average(err, weights=p["n"])),
-            "pendiente": slope, "cobertura_90": cover, "calibrado": bool(0.8 <= slope <= 1.2 and 0.80 <= cover <= 0.97)}
+            "pendiente": slope, "cobertura_90": cover,
+            "calibrado": bool(SLOPE_MIN <= slope <= SLOPE_MAX and COVER_MIN <= cover <= COVER_MAX)}
 
 
 def stability_stream(x: np.ndarray, k: int, labels: np.ndarray, stream: int) -> float:
@@ -93,7 +94,7 @@ def main(argv: list[str]) -> int:
         pred.to_csv(out / "gp_predicciones.csv", index=False)
         rows = [{"replica": r, "modelo": m} | score(g) for (r, m), g in pred.groupby(["replica", "modelo"])]
         pd.DataFrame(rows).to_csv(out / "gp_puntajes.csv", index=False)
-        print(json.dumps({"filas": len(rows)}))
+        print(json.dumps({"filas": len(rows)}))  # noqa: T201 - one result line
         return 0
     data_csv, geo_csv, themes_json, test_json, _ = rest
     names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
@@ -106,7 +107,7 @@ def main(argv: list[str]) -> int:
         for s in ARI_STREAMS:
             rows.append({"k": k, "stream": s, "ari_mediana": stability_stream(xtr, k, labels, s)})
     pd.DataFrame(rows).to_csv(out / "ari.csv", index=False)
-    print(json.dumps({"filas": len(rows)}))
+    print(json.dumps({"filas": len(rows)}))  # noqa: T201 - one result line
     return 0
 
 
```

Reference ran: `.venv/bin/python -m pytest -q` (1362 of 1362), 2026-12-23.

## Known pitfalls
- Each `# noqa: RULE - reason` comment is copied whole, on the line the diff shows, with two spaces before the `#`.
- Never add another `# noqa` or `# type: ignore`, and never change a formula, a query or a docstring.
- `src/seed_check.py` imports the four limits from `src.compare`; it does not define them again.
- Copy every line exactly; keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one file after another; never rewrite a whole file. Run commands from the
  current folder; don't `cd`.
- Never run the full test suite; the judge does. Never create a test or probe file.

## Rules
- Only edit `src/compare.py`, `src/seed_check.py`, `src/dagchecks.py`, `src/gap_map.py`, `src/gmm_full_check.py`, `src/knn_graph.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_style_clean.py tests/test_compare.py tests/test_seed_check.py tests/test_dagchecks.py tests/test_gap_map.py tests/test_gmm_full_check.py tests/test_knn_graph.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
