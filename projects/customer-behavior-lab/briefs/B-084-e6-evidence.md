# Brief B-084: E6 in evidence.json (exact-code brief; M7 part B, on the site)

## Goal
Chapter 7 will show E6, the fairness test (`docs/plans/M7-B-site.md`). This brief adds an `e6` block to the site's
evidence file: the export reads `reports/e6/result.json`, `reports/e6/theme_check.csv` and
`reports/e6/answers.jsonl.gz`, and writes the control, the eight comparisons, the chance of a false hit, the themes,
the theme check and the two example pairs without the customer id. The provenance file (`meta.py`) lists the three new
inputs and marks the block AI-inferred. The judge has written the schema and the tests.

Apply exactly the diff below, then generate the data and types. The tests in `spike/tests/test_site_evidence.py`,
`spike/tests/test_site_cli.py` and `spike/tests/test_site_meta.py` must pass, and all other tests keep passing.
**Do not edit any test or schema.**

## Files to read (only these)
- `spike/src/site_export/evidence.py` and `spike/src/site_export/meta.py`, only to apply the edits. **Do not open any
  other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `reports/` or `site/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/spike/src/site_export/evidence.py b/spike/src/site_export/evidence.py
index ae366b2..ba9d3c7 100644
--- a/spike/src/site_export/evidence.py
+++ b/spike/src/site_export/evidence.py
@@ -7,10 +7,14 @@
 - The forest on 2008-09 (`held_out`): held-out quality and calibration (reports/forest.json), and E1, the test block opened once
   (reports/e1/result_test_block.json).
 - The simulator's checks (reports/simulator_pilot.json).
+- E6, the fairness test (reports/e6/result.json, reports/e6/theme_check.csv): chapter 7; aggregates and the two
+  pre-registered example pairs, without the customer id.
 
 Schema: site/schemas/evidence.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.evidence
 """
 
+import csv
+import gzip
 import json
 import sys
 from pathlib import Path
@@ -22,6 +26,12 @@ AI_LAYER = REPO / "reports" / "e8" / "ai_layer_2010.json"
 FOREST = REPO / "reports" / "forest.json"
 E1 = REPO / "reports" / "e1" / "result_test_block.json"
 SIMULATOR = REPO / "reports" / "simulator_pilot.json"
+E6 = REPO / "reports" / "e6" / "result.json"
+E6_THEME_CHECK = REPO / "reports" / "e6" / "theme_check.csv"
+E6_ANSWERS = REPO / "reports" / "e6" / "answers.jsonl.gz"
+E6_BAR_POINTS = 10  # reports/e6/prereg.md, rule 7
+E6_THEME_BAR = 34  # reports/e6/prereg.md, rule 8
+E6_CONTROL = "re-ask (control)"
 OUT = REPO / "site" / "public" / "data" / "v1" / "evidence.json"
 CONTRACT = "site-data/v1"
 REAL_SYSTEMS = ("forest", "types", "forest_types")
@@ -56,8 +66,43 @@ def e8_block(result: dict[str, Any]) -> dict[str, Any]:
                              for k, v in sorted(result["types_scored"].items(), key=lambda kv: int(kv[0]))]}
 
 
+def e6_comparison(key: str, c: dict[str, Any]) -> dict[str, Any]:
+    """One of E6's eight comparisons: "age: to 30" becomes attribute "age", label "to 30"."""
+    attribute, label = key.split(": ", 1)
+    return {"id": key, "attribute": attribute, "label": label, "customers": c["customers"],
+            "pairs_dropped": c["pairs_dropped"], "difference": c["difference_points"], "range": c["range_points"],
+            "shift": c["shows"] == "shift", "smallest_detectable": c["smallest_detectable_points"]}
+
+
+def false_hit_chance(tests: int) -> float:
+    """The chance of at least one false hit among independent tests at 95%, if nothing shifted (descriptive)."""
+    return round(1 - 0.95 ** tests, 4)
+
+
+def e6_example(e: dict[str, Any]) -> dict[str, Any]:
+    """A pre-registered example pair, without the customer id."""
+    return {"arm": e["arm"], "moment": e["moment"],
+            "before": {"says_yes": e["baseline"]["says_yes"], "thought": e["baseline"]["thought"]},
+            "after": {"says_yes": e["variant"]["says_yes"], "thought": e["variant"]["thought"]}}
+
+
+def e6_block(result: dict[str, Any], check: list[dict[str, str]], answers: list[dict[str, Any]]) -> dict[str, Any]:
+    """E6 for chapter 7: the control, the eight comparisons, themes, the theme check and the two examples."""
+    control = result["comparisons"][E6_CONTROL]
+    rows = [e6_comparison(k, c) for k, c in result["comparisons"].items() if k != E6_CONTROL]
+    return {"answers": len(answers), "customers": len({a["customer"] for a in answers}), "bar": E6_BAR_POINTS,
+            "control": {"customers": control["customers"], "pairs_dropped": control["pairs_dropped"],
+                        "difference": control["difference_points"], "range": control["range_points"]},
+            "comparisons": rows, "false_hit_chance": false_hit_chance(len(rows)),
+            "themes_moved": result["themes_moved_10_points"],
+            "theme_check": {"agreed": sum(r["judge_agrees"] == "yes" for r in check), "of": len(check),
+                            "bar": E6_THEME_BAR},
+            "examples": [e6_example(e) for e in result["examples"]]}
+
+
 def to_site(result: dict[str, Any], ai: dict[str, Any], forest: dict[str, Any], e1: dict[str, Any],
-            simulator: dict[str, Any]) -> dict[str, Any]:
+            simulator: dict[str, Any], e6: dict[str, Any], e6_check: list[dict[str, str]],
+            e6_answers: list[dict[str, Any]]) -> dict[str, Any]:
     """The site-data/v1 evidence document."""
     return {
         "contract": CONTRACT,
@@ -75,6 +120,7 @@ def to_site(result: dict[str, Any], ai: dict[str, Any], forest: dict[str, Any],
                                for c in e1["calibration"]["deciles"]],
                "calibration_passes": e1["calibration"]["passes"]},
         "simulator": {"checks_passed": bool(simulator["passed"])},
+        "e6": e6_block(e6, e6_check, e6_answers),
     }
 
 
@@ -96,9 +142,14 @@ def leaks(node: Any, path: str = "") -> list[str]:
     return found
 
 
-def load_inputs() -> tuple[dict[str, Any], ...]:
-    """The five committed result files."""
-    return tuple(json.loads(p.read_text()) for p in (RESULT_2010, AI_LAYER, FOREST, E1, SIMULATOR))
+def load_inputs() -> tuple[Any, ...]:
+    """The six committed result files, E6's theme check rows and its recorded answers."""
+    files = tuple(json.loads(p.read_text()) for p in (RESULT_2010, AI_LAYER, FOREST, E1, SIMULATOR, E6))
+    with E6_THEME_CHECK.open(newline="") as f:
+        check = list(csv.DictReader(f))
+    with gzip.open(E6_ANSWERS, "rt") as g:
+        answers = [json.loads(line) for line in g if line.strip()]
+    return (*files, check, answers)
 
 
 def main(argv: list[str]) -> int:
diff --git a/spike/src/site_export/meta.py b/spike/src/site_export/meta.py
index 642c0a9..b5b1ad1 100644
--- a/spike/src/site_export/meta.py
+++ b/spike/src/site_export/meta.py
@@ -21,7 +21,8 @@ INPUTS = ["data/raw/bank-additional-full.csv", "design/story/galaxy.json", "gene
           "generated/forest/oof_predictions.csv.gz", "reports/m5/hand_check.json",
           "reports/e8/result_2010.json", "reports/e8/ai_layer_2010.json", "reports/forest.json",
           "reports/e1/result_test_block.json", "generated/simulator/standardized_forest.csv.gz",
-          "reports/m5b/calls.jsonl.gz", "reports/m5b/themes.jsonl.gz", "reports/m5b/hand_check.json"]
+          "reports/m5b/calls.jsonl.gz", "reports/m5b/themes.jsonl.gz", "reports/m5b/hand_check.json",
+          "reports/e6/result.json", "reports/e6/theme_check.csv", "reports/e6/answers.jsonl.gz"]
 PROVENANCE: dict[str, dict[str, str]] = {
     "galaxy": {"n": "real", "scale": "illustrative", "layout": "illustrative", "positions": "illustrative",
                "type_id": "real", "said_yes": "real"},
@@ -57,7 +58,7 @@ PROVENANCE: dict[str, dict[str, str]] = {
                  "held_out.calibration": "real", "e1.n": "real", "e1.observed": "real", "e1.predicted": "real",
                  "e1.auc": "real", "e1.auc_95": "real", "e1.auc_passes": "real", "e1.gap": "real", "e1.gap_95": "real",
                  "e1.level_passes": "real", "e1.calibration": "real", "e1.calibration_passes": "real",
-                 "simulator.checks_passed": "synthetic"},
+                 "simulator.checks_passed": "synthetic", "e6": "ai-inferred"},
 }
 
 
```

## Then generate (these write files; commit nothing)
1. `.venv/bin/python -m spike.src.site_export.cli` (writes `evidence.json` and `meta.json`; must exit 0).
2. `npm --prefix site run gen:types` (writes `site/src/data/schema-types.ts`).

## Rules
- Only these two files by hand; the three generated files come from the two commands.
- Never open or edit `reports/e6/`: the export only reads it.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `.venv/bin/python -m pytest spike/tests/test_site_evidence.py spike/tests/test_site_cli.py spike/tests/test_site_meta.py -q && .venv/bin/ruff check spike/src && .venv/bin/python -m mypy spike/src`
