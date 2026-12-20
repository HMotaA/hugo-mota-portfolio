# Brief B-096: site data for the manifest and the information desk (exact-code brief, edits to one file)

## Goal
Apply exactly the edits below to `src/site_export.py`. The tests in `tests/test_site_export.py` must pass. Do not
edit any test.

## Files to read (only these; everything else you need is in this brief)
- `src/site_export.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `scripts/`, `tests/`** or any other
  file. Never install anything, and never run `src.site_export` itself or `make`: the judge runs the export on the
  real tables.

## Context
M8. The site's manifest shows emigrants by sex and age at leaving, by period, with the household-size odds ratios
under it (with and without the add-back), and the information desk shows the 12 recorded answers of the one sealed
agent run. The export writes two more files, `manifiesto.json` and `mesa.json`, from published tables only.

## The edits (the lines after each `+` replace the lines after each `-`)
```diff
diff --git a/src/site_export.py b/src/site_export.py
index 3a575fb..59b1d65 100644
--- a/src/site_export.py
+++ b/src/site_export.py
@@ -1,4 +1,4 @@
-"""Site data for the departures board and the department map (M8 T-804): published municipalities only."""
+"""Site data for the board, the map, the manifest and the desk (M8 T-804, B-096): published tables only."""
 
 import json
 import sys
@@ -18,6 +18,13 @@ GAP_MAP = "reports/gap_map.csv"
 YEAR_TABLE = "reports/emigrantes/emigrantes_departamento_anio.csv"
 GAP_LEVEL = 90
 CLASSES = {"mas": "more", "menos": "less", "ninguno": "none"}
+MANIFEST_TABLE = "reports/emigrantes/emigrantes_sexo_edad.csv"
+SIZE_TABLE = "reports/robustez/sin_reagregar_comparacion.csv"
+DESK_INDEX = "agent/recorded/index.json"
+PERIODS = ["2008-2012", "2013-2018", "no_declarado"]
+DEV_DEPARTMENTS = 18
+SIGNIFICANT = 3
+DESK_KEYS = ("refused", "refusal_reason", "closest_honest_answer", "answer_short", "claims", "citations")
 
 
 def status(share: float, national: float) -> str:
@@ -98,6 +105,54 @@ def gap(g: pd.DataFrame) -> dict[str, Any]:
     return {"nivel": GAP_LEVEL, "municipios": rows, "conteos": conteos}
 
 
+def significant(x: float) -> float:
+    """Return x rounded to SIGNIFICANT significant digits: 7.34295 gives 7.34, 0.150707 gives 0.151."""
+    return float(f"{x:.{SIGNIFICANT}g}")
+
+
+def manifest(t: pd.DataFrame, size: pd.DataFrame) -> dict[str, Any]:
+    """Return the emigrant groups by sex and age with their PERIODS counts, and the household-size odds ratios.
+
+    grupos keeps the table's row order, a hidden count as None. tamano has one row per distinct "size_b..." term in
+    file order: banda is the term without "size_b"; con and sin are [odds ratio, lower, upper] with and without the
+    add-back, each rounded by significant().
+    """
+    grupos = [
+        {
+            "sexo": str(r["sexo"]),
+            "edad": str(r["edad"]),
+            "conteos": [None if pd.isna(r[p]) else int(r[p]) for p in PERIODS],
+        }
+        for _, r in t.iterrows()
+    ]
+    terms = size[size["termino"].astype(str).str.startswith("size_b")].drop_duplicates("termino")
+    tamano = [
+        {
+            "banda": str(r["termino"]).removeprefix("size_b"),
+            "con": [significant(r[c]) for c in ("or_con", "or_con_inf", "or_con_sup")],
+            "sin": [significant(r[c]) for c in ("or_sin", "or_sin_inf", "or_sin_sup")],
+        }
+        for _, r in terms.iterrows()
+    ]
+    return {"departamentos": DEV_DEPARTMENTS, "periodos": PERIODS, "grupos": grupos, "tamano": tamano}
+
+
+def desk(root: Path) -> dict[str, Any]:
+    """Return the recorded run's note and its answers in index order.
+
+    Each answer is the index's qid, kind, question and run, then the answer file's DESK_KEYS. Raises ValueError when
+    an answer file's qid differs from its index entry.
+    """
+    index = json.loads((root / DESK_INDEX).read_text(encoding="utf-8"))
+    answers = []
+    for entry in index["answers"]:
+        record = json.loads((root / entry["file"]).read_text(encoding="utf-8"))
+        if record["qid"] != entry["qid"]:
+            raise ValueError(f"answer file {entry['file']} has qid {record['qid']}, index says {entry['qid']}")
+        answers.append({k: entry[k] for k in ("qid", "kind", "question", "run")} | {k: record[k] for k in DESK_KEYS})
+    return {"nota": index["note"], "respuestas": answers}
+
+
 def write_json(obj: dict[str, Any], path: Path) -> None:
     """Write obj as UTF-8 JSON, one space indent, no NaN, ending with a newline."""
     path.parent.mkdir(parents=True, exist_ok=True)
@@ -105,7 +160,10 @@ def write_json(obj: dict[str, Any], path: Path) -> None:
 
 
 def main(argv: list[str]) -> int:
-    """CLI: project_root out_dir; writes tablero.json, anios.json and brecha.json and prints a summary line."""
+    """CLI: project_root out_dir; writes the five site files and prints a summary line.
+
+    The files are tablero.json, anios.json, brecha.json, manifiesto.json and mesa.json.
+    """
     if len(argv) != N_ARGS:
         raise ValueError(f"usage: site_export <project_root> <out_dir>; got {len(argv)} arguments")
     root, out = Path(argv[0]), Path(argv[1])
@@ -116,6 +174,8 @@ def main(argv: list[str]) -> int:
     write_json(tab, out / "tablero.json")
     write_json(yrs, out / "anios.json")
     write_json(gap(gap_map), out / "brecha.json")
+    write_json(manifest(pd.read_csv(root / MANIFEST_TABLE), pd.read_csv(root / SIZE_TABLE)), out / "manifiesto.json")
+    write_json(desk(root), out / "mesa.json")
     counts = {s: sum(1 for r in tab["departamentos"] if r["estado"] == s) for s in ("above", "near", "below")}
     sys.stdout.write(json.dumps({"departamentos": len(tab["departamentos"]), **counts}) + "\n")
     return 0
```

Reference ran: `.venv/bin/python -m pytest -q` (1,216 passed) and the export on the real tables, checked by
`scripts/check_site_data.py` (PASS), 2026-12-20.

## Known pitfalls
- `significant` returns a float: `float(f"{x:.3g}")`, not `round`.
- The size table repeats some terms; `drop_duplicates("termino")` keeps the first of each.
- Both new docstrings have a summary line, a blank line, then the description.

## How to work
- Small, targeted edits with the edit tool; never rewrite the file. Run commands from the current folder; don't `cd`.
- Never create a test or probe file anywhere.

## Rules
- Only edit `src/site_export.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_site_export.py && .venv/bin/python -m ruff check src/site_export.py --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104 && .venv/bin/python -m ruff format --check src/site_export.py`
