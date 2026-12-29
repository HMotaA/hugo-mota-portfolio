# Brief B-124: style findings in six command modules (exact-code brief, edits to 6 files)

## Goal
Edit the 6 files below exactly as the diff shows. The tests in `tests/test_style_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/dataset.py`
- `src/geo2018.py`
- `src/mde.py`
- `src/predict_ml_posthoc.py`
- `src/step9.py`
- `src/summaries.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the style findings accepted as a baseline on 2026-12-16. The edits give a name to limits written as bare
numbers, and mark with a reason the few lines the rules allow (`# noqa: RULE - reason`). No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/dataset.py b/src/dataset.py
index a29fd29..adff106 100644
--- a/src/dataset.py
+++ b/src/dataset.py
@@ -66,7 +66,7 @@ def main(argv: list[str]) -> int:
     out_path = Path(out_csv)
     out_path.parent.mkdir(parents=True, exist_ok=True)
     data.to_csv(out_path, index=False)
-    print(json.dumps({"rows": len(data), "columns": len(data.columns)}))
+    print(json.dumps({"rows": len(data), "columns": len(data.columns)}))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/geo2018.py b/src/geo2018.py
index 446eb2e..9f938d4 100644
--- a/src/geo2018.py
+++ b/src/geo2018.py
@@ -137,7 +137,7 @@ def main(argv: list[str]) -> int:
     cent[GEO_COLUMNS].to_csv(geo_out, index=False)
     nb.to_csv(neighbours_out, index=False)
     summary = {"municipios": len(cent), "aristas": len(nb), "hogares_sin_coord": int(cent["hogares_sin_coord"].sum())}
-    print(json.dumps(summary))
+    print(json.dumps(summary))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/mde.py b/src/mde.py
index 331b791..5f537ac 100644
--- a/src/mde.py
+++ b/src/mde.py
@@ -68,7 +68,7 @@ def main(argv: list[str]) -> int:
     pred_csv, out_json = argv
     res = summary(pd.read_csv(pred_csv), SEED, N_SIM)
     Path(out_json).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
-    print(json.dumps({m: v["mde"] for m, v in res["modelos"].items()}))
+    print(json.dumps({m: v["mde"] for m, v in res["modelos"].items()}))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/predict_ml_posthoc.py b/src/predict_ml_posthoc.py
index 3ec2501..e90d356 100644
--- a/src/predict_ml_posthoc.py
+++ b/src/predict_ml_posthoc.py
@@ -95,7 +95,7 @@ def main(argv: list[str]) -> int:
     table.to_csv(out / "posthoc_d_mae.csv", index=False)
     (out / "posthoc_d_mae_ajustes.json").write_text(json.dumps(notes, indent=1, sort_keys=True) + "\n",
                                                      encoding="utf-8")
-    print(json.dumps({"supera_b": bool(table.loc[1, "supera_b"])}))
+    print(json.dumps({"supera_b": bool(table.loc[1, "supera_b"])}))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/step9.py b/src/step9.py
index 0aace79..0e9ddf0 100644
--- a/src/step9.py
+++ b/src/step9.py
@@ -107,7 +107,7 @@ def main(argv: list[str]) -> int:
     sc.to_csv(out / "puntajes.csv", index=False)
     per_department(pred).to_csv(out / "errores_departamento.csv", index=False)
     (out / "sanidad.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
-    print(json.dumps({"conclusion": report["conclusion"]}))
+    print(json.dumps({"conclusion": report["conclusion"]}))  # noqa: T201 - one result line
     return 0
 
 
diff --git a/src/summaries.py b/src/summaries.py
index 5dbeda0..2a4bf50 100644
--- a/src/summaries.py
+++ b/src/summaries.py
@@ -43,7 +43,7 @@ def main(argv: list[str]) -> int:
     rule = length_scale_rule(notes, "e", TOP, SHARE)
     rule.to_csv(d / "escalas_gp.csv", index=False)
     per_department(pd.read_csv(d / "predicciones.csv")).to_csv(d / "errores_departamento.csv", index=False)
-    print(json.dumps({"se_leen": rule.loc[rule["se_lee"], "entrada"].tolist()}))
+    print(json.dumps({"se_leen": rule.loc[rule["se_lee"], "entrada"].tolist()}))  # noqa: T201 - one result line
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
- Only edit `src/dataset.py`, `src/geo2018.py`, `src/mde.py`, `src/predict_ml_posthoc.py`, `src/step9.py`, `src/summaries.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_style_clean.py tests/test_dataset.py tests/test_geo2018.py tests/test_mde.py tests/test_predict_ml_posthoc.py tests/test_step9.py tests/test_summaries.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
