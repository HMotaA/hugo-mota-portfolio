# Brief B-066: decision B's labels fixed, and its rates exported for the browser (exact-code brief; M5b plan, section 3)

## Goal
Whom to contact (decision B) labels each type by how many of the 20 forests agree. With the Leaning threshold at 0.5,
the label could never be "Depends on assumptions" (the majority's share is always at least half); it becomes 0.6. The
browser also needs the forests' rates per type: `engine.json` gains a `decision_b` block, exported from
`generated/simulator/standardized_forest.csv.gz` through `decision_b.type_rates`, with its provenance in `meta.py`.
The judge has written the schema change and the tests.

Apply exactly the diff below, then generate the data and types. The tests in
`spike/tests/test_simulator_decision_b.py` and `spike/tests/test_site_engine.py` must pass, and all other tests keep
passing. **Do not edit any test or schema.**

## Files to read (only these)
- `spike/src/simulator/decision_b.py`, `spike/src/site_export/engine.py`, `spike/src/site_export/meta.py`, only to
  apply the edits. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/spike/src/simulator/decision_b.py b/spike/src/simulator/decision_b.py
index 107705d..0e84182 100644
--- a/spike/src/simulator/decision_b.py
+++ b/spike/src/simulator/decision_b.py
@@ -11,8 +11,8 @@ from typing import Any
 import numpy as np
 import pandas as pd
 
-ROBUST = 0.8   # same labels as decision A: share of forests that agree
-LEANING = 0.5
+ROBUST = 0.8   # share of forests that agree on contact-or-not
+LEANING = 0.6  # was 0.5, which made "Depends on assumptions" impossible: the majority's share is always at least half
 
 
 def type_rates(memberships: pd.DataFrame, forest: pd.DataFrame) -> np.ndarray:
diff --git a/spike/src/site_export/engine.py b/spike/src/site_export/engine.py
index 0d82c1a..03e985a 100644
--- a/spike/src/site_export/engine.py
+++ b/spike/src/site_export/engine.py
@@ -1,8 +1,9 @@
-"""Decision-A engine data for the site (chapters 4 and 5): the cell posteriors and the engine's constants.
+"""Engine data for the site (chapters 4 and 5): decision A's cell posteriors and constants, and decision B's type rates.
 
 The browser engine (site/src/engine) draws the same futures as spike/src/simulator/engine.py from these Beta
 posteriors. Cells come from the synthetic history (generated/spike-v0.9) through the engine's own functions, never
-re-derived. Schema: site/schemas/engine.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.engine
+re-derived. Decision B (whom to contact, real data) is the 20 bootstrap forests' standardized rate per type, through
+spike/src/simulator/decision_b.type_rates. Schema: site/schemas/engine.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.engine
 """
 
 import hashlib
@@ -13,12 +14,14 @@ from typing import Any
 
 import pandas as pd
 
+from spike.src.simulator import decision_b as D
 from spike.src.simulator import engine as E
 from spike.src.simulator.cells import ACCEPT_KEYS, CALLBACK_KEYS, OPEN_KEYS, cell_tables
 
 REPO = Path(__file__).resolve().parents[3]
 HISTORY = REPO / "generated" / "spike-v0.9" / "history.csv.gz"
 MEMBERSHIPS = REPO / "generated" / "simulator" / "memberships.csv.gz"
+STANDARDIZED = REPO / "generated" / "simulator" / "standardized_forest.csv.gz"
 PILOT = REPO / "reports" / "simulator_pilot.json"
 OUT = REPO / "site" / "public" / "data" / "v1" / "engine.json"
 CONTRACT = "site-data/v1"
@@ -58,7 +61,15 @@ def constants_doc(pilot: dict[str, Any], pilot_sha256: str) -> dict[str, Any]:
     }
 
 
-def to_site(history: pd.DataFrame, memberships: pd.DataFrame, pilot_text: str) -> dict[str, Any]:
+def decision_b_doc(memberships: pd.DataFrame, standardized: pd.DataFrame) -> dict[str, Any]:
+    """Decision B's inputs: rates[forest][type] (20 x 10, type 1 first), and the labels' thresholds."""
+    rates = D.type_rates(memberships, standardized)
+    return {"rates": [[round(float(v), 6) for v in row] for row in rates], "robust": D.ROBUST, "leaning": D.LEANING,
+            "source": "generated/simulator/standardized_forest.csv.gz"}
+
+
+def to_site(history: pd.DataFrame, memberships: pd.DataFrame, pilot_text: str,
+            standardized: pd.DataFrame) -> dict[str, Any]:
     """The site-data/v1 engine document."""
     post = E.posterior_arrays(cell_tables(history, memberships))
     levels = {k: [v.item() if hasattr(v, "item") else v for v in post["levels"][k]] for k in ACCEPT_KEYS}
@@ -69,12 +80,13 @@ def to_site(history: pd.DataFrame, memberships: pd.DataFrame, pilot_text: str) -
         "cells": cells_doc(post),
         "constants": constants_doc(json.loads(pilot_text), hashlib.sha256(pilot_text.encode()).hexdigest()),
         "example_offer": EXAMPLE_OFFER,
+        "decision_b": decision_b_doc(memberships, standardized),
     }
 
 
 def main(argv: list[str]) -> int:
     """Write site/public/data/v1/engine.json (compact JSON, one trailing newline)."""
-    doc = to_site(pd.read_csv(HISTORY), pd.read_csv(MEMBERSHIPS), PILOT.read_text())
+    doc = to_site(pd.read_csv(HISTORY), pd.read_csv(MEMBERSHIPS), PILOT.read_text(), pd.read_csv(STANDARDIZED))
     OUT.parent.mkdir(parents=True, exist_ok=True)
     OUT.write_text(json.dumps(doc, separators=(",", ":")) + "\n")
     return 0
diff --git a/spike/src/site_export/meta.py b/spike/src/site_export/meta.py
index 33495a5..8c36116 100644
--- a/spike/src/site_export/meta.py
+++ b/spike/src/site_export/meta.py
@@ -20,7 +20,7 @@ INPUTS = ["data/raw/bank-additional-full.csv", "design/story/galaxy.json", "gene
           "reports/e8/decisions_2010_run.jsonl.gz", "reports/e8/cards_2010_run.jsonl.gz",
           "generated/forest/oof_predictions.csv.gz", "reports/m5/hand_check.json",
           "reports/e8/result_2010.json", "reports/e8/ai_layer_2010.json", "reports/forest.json",
-          "reports/e1/result_test_block.json"]
+          "reports/e1/result_test_block.json", "generated/simulator/standardized_forest.csv.gz"]
 PROVENANCE: dict[str, dict[str, str]] = {
     "galaxy": {"n": "real", "scale": "illustrative", "layout": "illustrative", "positions": "illustrative",
                "type_id": "real", "said_yes": "real"},
@@ -28,7 +28,8 @@ PROVENANCE: dict[str, dict[str, str]] = {
               "types[].customers[].customer_id": "real", "types[].customers[].galaxy_index": "real",
               "types[].customers[].real.said_yes": "real"},
     "engine": {"n_types": "real", "levels": "synthetic", "cells": "synthetic", "constants": "illustrative",
-               "example_offer": "illustrative"},
+               "example_offer": "illustrative", "decision_b.rates": "real", "decision_b.robust": "illustrative",
+               "decision_b.leaning": "illustrative", "decision_b.source": "illustrative"},
     "persona": {"recording.model": "illustrative", "recording.card": "illustrative", "recording.recorded": "illustrative",
                 "recording.file": "illustrative", "recording.rule": "illustrative", "script": "illustrative",
                 "checks.answers": "ai-inferred", "checks.passed": "ai-inferred", "checks.left_out": "ai-inferred",
```

## Then generate (these write files; commit nothing)
1. `.venv/bin/python -m spike.src.site_export.cli` (writes `engine.json` and `meta.json`; must exit 0).
2. `npm --prefix site run gen:types` (writes `site/src/data/schema-types.ts`).

## Rules
- Only these three files by hand; the generated files come from the two commands.
- **After your edits, run all of these again and stop only when that final run passes:**
  `.venv/bin/ruff check spike`, `.venv/bin/python -m mypy spike/src`,
  `.venv/bin/python -m pytest spike/tests/test_simulator_decision_b.py spike/tests/test_site_engine.py spike/tests/test_site_meta.py spike/tests/test_site_cli.py -q`.
