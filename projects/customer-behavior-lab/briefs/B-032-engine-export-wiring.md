# Brief B-032: wire engine.json into the export command and the provenance record (exact-code brief)

## Goal
Apply the diff below to `spike/src/site_export/cli.py` and `spike/src/site_export/meta.py`, exactly. Then run
`.venv/bin/python -m spike.src.site_export.cli` once: it rewrites `site/public/data/v1/meta.json` (only that file
changes). The tests in `spike/tests/test_site_cli.py` and `spike/tests/test_site_meta.py` must pass. **Do not edit any
test.**

## Files to read
- `spike/src/site_export/cli.py` and `spike/src/site_export/meta.py`.
- **Do not open any other file.** Don't `cd`.

## The change
Apply each hunk with a small targeted edit (the edit tool), one at a time. Lines starting with `-` are removed, `+`
added, the rest are context.
```diff
diff --git a/spike/src/site_export/cli.py b/spike/src/site_export/cli.py
index 0d7dbd2..b6744a6 100644
--- a/spike/src/site_export/cli.py
+++ b/spike/src/site_export/cli.py
@@ -13,12 +13,12 @@ import pandas as pd
 from jsonschema import Draft202012Validator
 from referencing import Registry, Resource
 
-from . import galaxy, meta, types
+from . import engine, galaxy, meta, types
 
 REPO = Path(__file__).resolve().parents[3]
 SCHEMAS = REPO / "site" / "schemas"
 SEALED_2010 = REPO / "reports" / "e8" / "predictions_2010.csv"
-DATASETS = ("galaxy", "types", "meta")
+DATASETS = ("galaxy", "types", "engine", "meta")
 
 
 def schema_errors(name: str, doc: dict[str, Any]) -> list[str]:
@@ -43,6 +43,7 @@ def main(argv: list[str]) -> int:
     """Export, validate, guard. Prints one line per problem; returns 0 only when there is none."""
     galaxy.main([])
     types.main([])
+    engine.main([])
     meta.main([])
     data = galaxy.OUT.parent
     docs = {name: json.loads((data / f"{name}.json").read_text()) for name in DATASETS}
diff --git a/spike/src/site_export/meta.py b/spike/src/site_export/meta.py
index 2d64a77..754fa3a 100644
--- a/spike/src/site_export/meta.py
+++ b/spike/src/site_export/meta.py
@@ -16,13 +16,15 @@ OUT = DATA / "meta.json"
 CONTRACT = "site-data/v1"
 LICENCE = "UCI Bank Marketing (Moro, Cortez and Rita, 2014), CC BY 4.0"
 INPUTS = ["data/raw/bank-additional-full.csv", "design/story/galaxy.json", "generated/simulator/memberships.csv.gz",
-          "reports/persona_types.json"]
+          "reports/persona_types.json", "generated/spike-v0.9/history.csv.gz", "reports/simulator_pilot.json"]
 PROVENANCE: dict[str, dict[str, str]] = {
     "galaxy": {"n": "real", "scale": "illustrative", "layout": "illustrative", "positions": "illustrative",
                "type_id": "real", "said_yes": "real"},
     "types": {"sampling": "illustrative", "types[].name": "real", "types[].size": "real", "types[].yes_rate": "real",
               "types[].customers[].customer_id": "real", "types[].customers[].galaxy_index": "real",
               "types[].customers[].real.said_yes": "real"},
+    "engine": {"n_types": "real", "levels": "synthetic", "cells": "synthetic", "constants": "illustrative",
+               "example_offer": "illustrative"},
 }
 
 
@@ -40,7 +42,7 @@ def build_meta(data_dir: Path) -> dict[str, Any]:
         "datasets": {name: {"file": f"{name}.json",
                              "sha256": sha256(data_dir / f"{name}.json"),
                              "provenance": PROVENANCE[name]}
-                     for name in ("galaxy", "types")},
+                     for name in ("galaxy", "types", "engine")},
     }
```

## Rules
- Only these two files (and the regenerated `meta.json`).
- **After your last edit, run all of these again and stop only when that final run passes:**
  `.venv/bin/python -m pytest spike/tests/test_site_cli.py spike/tests/test_site_meta.py -q`,
  `.venv/bin/ruff check spike`, `.venv/bin/python -m mypy spike/src`.
