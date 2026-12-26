# Brief B-126: the numbers the corrected site sentences need (exact-code brief, edits to 2 files)

## Goal
Edit `src/site_findings.py`, `src/site_export.py` exactly as below. The tests named at the end must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `src/site_findings.py`
- `src/site_export.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `results/`, `tests/`, `site/`** or any other file. Never install anything.

## Context
The final review found sentences on the site that lack a number a reader needs. This brief exports those numbers from
report files that already exist: the ratio between the two municipal types with its interval, the spatial check on the
second neighbour graph, the smallest and largest gain the prediction rule could detect, Part 4's adjusted p for the urban
share, the names of the bars the assistant missed, and an optional editor's note on a recorded answer.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/src/site_export.py b/src/site_export.py
index 59b1d65..116cfe7 100644
--- a/src/site_export.py
+++ b/src/site_export.py
@@ -21,6 +21,7 @@ CLASSES = {"mas": "more", "menos": "less", "ninguno": "none"}
 MANIFEST_TABLE = "reports/emigrantes/emigrantes_sexo_edad.csv"
 SIZE_TABLE = "reports/robustez/sin_reagregar_comparacion.csv"
 DESK_INDEX = "agent/recorded/index.json"
+DESK_SCORES = "results/agent/sealed.json"
 PERIODS = ["2008-2012", "2013-2018", "no_declarado"]
 DEV_DEPARTMENTS = 18
 SIGNIFICANT = 3
@@ -138,9 +139,10 @@ def manifest(t: pd.DataFrame, size: pd.DataFrame) -> dict[str, Any]:
 
 
 def desk(root: Path) -> dict[str, Any]:
-    """Return the recorded run's note and its answers in index order.
+    """Return the recorded run's note, the bars it missed and its answers in index order.
 
-    Each answer is the index's qid, kind, question and run, then the answer file's DESK_KEYS. Raises ValueError when
+    barras_fallidas names the metrics of DESK_SCORES whose "pass" is false, in file order. Each answer is the index's
+    qid, kind, question and run, its editor's note or None, then the answer file's DESK_KEYS. Raises ValueError when
     an answer file's qid differs from its index entry.
     """
     index = json.loads((root / DESK_INDEX).read_text(encoding="utf-8"))
@@ -149,8 +151,11 @@ def desk(root: Path) -> dict[str, Any]:
         record = json.loads((root / entry["file"]).read_text(encoding="utf-8"))
         if record["qid"] != entry["qid"]:
             raise ValueError(f"answer file {entry['file']} has qid {record['qid']}, index says {entry['qid']}")
-        answers.append({k: entry[k] for k in ("qid", "kind", "question", "run")} | {k: record[k] for k in DESK_KEYS})
-    return {"nota": index["note"], "respuestas": answers}
+        head = {k: entry[k] for k in ("qid", "kind", "question", "run")} | {"nota_editor": entry.get("editor_note")}
+        answers.append(head | {k: record[k] for k in DESK_KEYS})
+    metrics = json.loads((root / DESK_SCORES).read_text(encoding="utf-8"))["metrics"]
+    missed = [name for name, m in metrics.items() if not m["pass"]]
+    return {"nota": index["note"], "barras_fallidas": missed, "respuestas": answers}
 
 
 def write_json(obj: dict[str, Any], path: Path) -> None:
diff --git a/src/site_findings.py b/src/site_findings.py
index 6dbe8a1..f0cfec3 100644
--- a/src/site_findings.py
+++ b/src/site_findings.py
@@ -12,14 +12,20 @@ from src.site_export import significant, write_json
 
 PART2 = "reports/part2_models.csv"
 SPATIAL = "reports/espacial/sensibilidad_espacial.csv"
+SPATIAL_KNN5 = "reports/espacial_knn5/sensibilidad_espacial.csv"
 BUDGET = "reports/budget/claims.csv"
 TYPE_SHARES = "reports/tipos_municipios/cuotas.csv"
 TYPE_PROFILES = "reports/tipos_municipios/perfiles.csv"
 TYPE_SUMMARY = "reports/tipos_municipios/resumen.json"
+TYPE_RATIO = "reports/tipos_municipios/razon.json"
 PREDICTION = "reports/prediccion/comparacion.csv"
+DETECTABLE = "reports/prediccion/mde.json"
 PART4 = "reports/probabilidades/resumen.json"
+PART4_COEFFICIENTS = "reports/probabilidades/coeficientes.csv"
+MUNICIPAL_INPUTS = 12
 REMITTANCES = "reports/remesas/resumen.json"
 READERS = "reports/extraction/scores.csv"
+DOCUMENTS = (TYPE_SUMMARY, TYPE_RATIO, DETECTABLE, PART4, REMITTANCES)
 CLAIMS = {
     "dist_frontera_mx_km": "border",
     "Urban__urbana": "urban",
@@ -42,13 +48,21 @@ def holm(p: list[float]) -> list[float]:
     return adjusted
 
 
-def holding(models: pd.DataFrame, spatial: pd.DataFrame, budget: pd.DataFrame) -> list[dict[str, Any]]:
+def spatial_z(spatial: pd.DataFrame, row: dict[Any, Any]) -> float:
+    """Return estimado / ee of the row's term in the row's model with a spatial term, rounded by significant()."""
+    sp = spatial[(spatial["modelo"] == row["modelo"]) & (spatial["termino"] == row["termino"])].iloc[0]
+    return significant(sp["estimado"] / sp["ee"])
+
+
+def holding(
+    models: pd.DataFrame, spatial: pd.DataFrame, knn5: pd.DataFrame, budget: pd.DataFrame
+) -> list[dict[str, Any]]:
     """Return the stable rows of the theme models (not "_directo"), ordered by Holm-adjusted p, smallest first.
 
     p is the two-sided normal p of estimado / ee, over every theme-model row; holm() adjusts them together.
     razon_odds_ic is the interval on the odds-ratio scale, from the unrounded log-odds bounds.
-    z_espacial is estimado / ee of the same term in the same model with the spatial term. lecturas is [holds, of]
-    of the budget claim CLAIMS names. Every float is rounded by significant().
+    z_espacial and z_espacial_knn5 are spatial_z() on the Delaunay and the k = 5 neighbour graph. lecturas is
+    [holds, of] of the budget claim CLAIMS names. Every float is rounded by significant().
     """
     rows = models[~models["modelo"].astype(str).str.endswith("_directo")].to_dict("records")
     adjusted = holm([math.erfc(abs(r["estimado"] / r["ee"]) / math.sqrt(2)) for r in rows])
@@ -56,7 +70,6 @@ def holding(models: pd.DataFrame, spatial: pd.DataFrame, budget: pd.DataFrame) -
     for r, h in zip(rows, adjusted, strict=True):
         if not bool(r["estable"]):
             continue
-        sp = spatial[(spatial["modelo"] == r["modelo"]) & (spatial["termino"] == r["termino"])].iloc[0]
         claim = budget[budget["claim"] == CLAIMS[str(r["termino"])]].iloc[0]
         out.append(
             (
@@ -68,7 +81,8 @@ def holding(models: pd.DataFrame, spatial: pd.DataFrame, budget: pd.DataFrame) -
                     "razon_odds": significant(math.exp(r["estimado"])),
                     "razon_odds_ic": [significant(math.exp(r["ic_inf"])), significant(math.exp(r["ic_sup"]))],
                     "holm": significant(h),
-                    "z_espacial": significant(sp["estimado"] / sp["ee"]),
+                    "z_espacial": spatial_z(spatial, r),
+                    "z_espacial_knn5": spatial_z(knn5, r),
                     "lecturas": [int(claim["holds"]), int(claim["of"])],
                 },
             )
@@ -76,11 +90,14 @@ def holding(models: pd.DataFrame, spatial: pd.DataFrame, budget: pd.DataFrame) -
     return [row for _, row in sorted(out, key=lambda x: x[0])]
 
 
-def types(shares: pd.DataFrame, profiles: pd.DataFrame, summary: dict[str, Any]) -> dict[str, Any]:
+def types(
+    shares: pd.DataFrame, profiles: pd.DataFrame, summary: dict[str, Any], ratio: dict[str, Any]
+) -> dict[str, Any]:
     """Return the municipal types: k, stable, the development shares per type and the TOP_INPUTS inputs that differ.
 
     grupos has one row per type in type order (development rows only); diferencias holds the inputs with the largest
-    absolute gap between type 2 and type 1 profiles, largest first (ties in file order).
+    absolute gap between type 2 and type 1 profiles, largest first (ties in file order). razon is type 2's share over
+    type 1's, with its interval over resampled departments and [type 2 higher, departments with both types].
     """
     dev = shares[shares["muestra"] == "desarrollo"].sort_values("tipo")
     prof = profiles.set_index("tipo")
@@ -102,30 +119,47 @@ def types(shares: pd.DataFrame, profiles: pd.DataFrame, summary: dict[str, Any])
             {"entrada": str(k), "tipo_1": significant(prof.loc[1, k]), "tipo_2": significant(prof.loc[2, k])}
             for k in gap.index[:TOP_INPUTS]
         ],
+        "razon": {
+            "valor": float(ratio["razon"]),
+            "ic": [float(x) for x in ratio["ic"]],
+            "departamentos": [int(ratio["tipo_2_mayor"]), int(ratio["departamentos_con_ambos"])],
+        },
     }
 
 
+def urban_holm(coefficients: pd.DataFrame) -> float:
+    """Return the urban share's Holm-adjusted p among Part 4's municipal inputs, the last MUNICIPAL_INPUTS rows."""
+    rows = coefficients.tail(MUNICIPAL_INPUTS).to_dict("records")
+    adjusted = holm([math.erfc(abs(r["estimado"] / r["ee"]) / math.sqrt(2)) for r in rows])
+    return significant(adjusted[[r["termino"] for r in rows].index("Urban__urbana")])
+
+
 def findings(root: Path) -> dict[str, Any]:
     """Return the six short findings: tipos, se_sostiene, prediccion, parte4, remesas and lectores."""
-    doc = {n: json.loads((root / n).read_text(encoding="utf-8")) for n in (TYPE_SUMMARY, PART4, REMITTANCES)}
+    doc = {n: json.loads((root / n).read_text(encoding="utf-8")) for n in DOCUMENTS}
     pred = pd.read_csv(root / PREDICTION)
     best = pred.loc[pred["mejora_vs_b"].idxmax()]
     p4, rem = doc[PART4], doc[REMITTANCES]
+    detectable = [float(m["mde"]) for m in doc[DETECTABLE]["modelos"].values()]
     scores = pd.read_csv(root / READERS, comment="#").set_index("reader")
     return {
-        "tipos": types(pd.read_csv(root / TYPE_SHARES), pd.read_csv(root / TYPE_PROFILES), doc[TYPE_SUMMARY]),
-        "se_sostiene": holding(pd.read_csv(root / PART2), pd.read_csv(root / SPATIAL), pd.read_csv(root / BUDGET)),
+        "tipos": types(
+            pd.read_csv(root / TYPE_SHARES), pd.read_csv(root / TYPE_PROFILES), doc[TYPE_SUMMARY], doc[TYPE_RATIO]
+        ),
+        "se_sostiene": holding(*(pd.read_csv(root / n) for n in (PART2, SPATIAL, SPATIAL_KNN5, BUDGET))),
         "prediccion": {
             "modelos": len(pred),
             "mejor": str(best["modelo"]),
             "mejora": significant(best["mejora_vs_b"]),
             "ic": [significant(best["ic_inf"]), significant(best["ic_sup"])],
             "supera": bool(pred["supera_b"].any()),
+            "detecta": [round(min(detectable), 2), round(max(detectable), 2)],
         },
         "parte4": {
             "eventos": int(p4["eventos_ventana"]),
             "persona_anios": int(p4["persona_anios_ventana"]),
             "ganador": str(p4["ganador"]),
+            "urbana_holm": urban_holm(pd.read_csv(root / PART4_COEFFICIENTS)),
         },
         "remesas": {k: int(rem[k]) for k in ("hogares_si", "hogares_no", "municipios", "municipios_mostrados")},
         "lectores": [
```

## How to work
- Small, targeted edits with the edit tool; never rewrite a whole file. Copy the lines exactly, spaces included.
- Run commands from the current folder; don't `cd`.
- In the diff, a leading `+`, `-` or space is the diff's own mark, not part of the line.

## Rules
- Only edit `src/site_findings.py`, `src/site_export.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_site_findings.py tests/test_site_export.py && .venv/bin/python -m mypy src && .venv/bin/python -m ruff check src && .venv/bin/python -m ruff format --check src/site_findings.py src/site_export.py`

Reference ran: `.venv/bin/python -m pytest -q` (1498 of 1498) and `npm --prefix site run check` (202 of 202), 2026-12-24.
One test, `test_run_coder_refuses_before_starting_the_coder`, was run again on its own: ReelSaver's job had been running.
