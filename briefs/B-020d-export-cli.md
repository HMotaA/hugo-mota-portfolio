# Brief B-020d: one command for all site data, with validation and the 2010 guard (spec brief)

## Goal
Create `spike/src/site_export/cli.py` with the constants and three functions below. The tests in
`spike/tests/test_site_cli.py` must pass. **Do not edit any test.** Running the command must leave the committed data
files unchanged (it rewrites them with the same bytes).

## Files to read (only these)
- `spike/tests/test_site_cli.py`
- **Do not open any other file.** The three export modules it calls (`galaxy`, `types`, `meta` in
  `spike/src/site_export/`) each have `main(argv: list[str]) -> int` and a module-level `OUT` path; `galaxy.OUT` is
  `site/public/data/v1/galaxy.json`. Don't `cd`.

## Context
The site's data is written by three exports. This command runs them in order, then checks every file against its JSON
Schema in `site/schemas/` and makes sure no customer from 2010 (the year sealed for the E8 test, listed in
`reports/e8/predictions_2010.csv`, column `customer_id`) appears on the site. CI runs it on every push.

## Constants and docstring (copy exactly)
```python
"""One command for all site data: runs the galaxy, types and meta exports, then validates and guards the result.

Fails (exit 1) if a file breaks its schema or if any 2010 customer (the sealed E8 test year) reaches the site.
Run from the repo root:  .venv/bin/python -m spike.src.site_export.cli
"""

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from . import galaxy, meta, types

REPO = Path(__file__).resolve().parents[3]
SCHEMAS = REPO / "site" / "schemas"
SEALED_2010 = REPO / "reports" / "e8" / "predictions_2010.csv"
DATASETS = ("galaxy", "types", "meta")
```

## Functions (exact signatures; write exactly these steps, with no extra conditions)
```python
def schema_errors(name: str, doc: dict[str, Any]) -> list[str]:
    """Messages for every way doc breaks site/schemas/<name>.schema.json (empty when valid)."""
    # The schemas refer to each other ("common.schema.json#/$defs/..."), so build a registry of all of them:
    #   resources = []
    #   for path in sorted(SCHEMAS.glob("*.schema.json")):
    #       schema = json.loads(path.read_text()); resource = Resource.from_contents(schema)
    #       resources += [(schema["$id"], resource), (path.name, resource)]
    #   schema = json.loads((SCHEMAS / f"{name}.schema.json").read_text())
    #   validator = Draft202012Validator(schema, registry=Registry().with_resources(resources))
    #   return [f"{name}: {error.message}" for error in validator.iter_errors(doc)]

def leaked_2010_ids(types_doc: dict[str, Any], sealed_ids: set[int]) -> list[int]:
    """Customer ids shown on the site that belong to 2010, sorted."""
    # shown = {c["customer_id"] for t in types_doc["types"] for c in t["customers"]}
    # return sorted(shown & sealed_ids)

def main(argv: list[str]) -> int:
    """Export, validate, guard. Prints one line per problem; returns 0 only when there is none."""
    # galaxy.main([]); types.main([]); meta.main([])          <- in this order (meta fingerprints the other two)
    # data = galaxy.OUT.parent      <- read the module attribute at call time (tests point it at a temp folder)
    # docs = {name: json.loads((data / f"{name}.json").read_text()) for name in DATASETS}
    # problems = [message for name in DATASETS for message in schema_errors(name, docs[name])]
    # sealed = set(pd.read_csv(SEALED_2010, usecols=["customer_id"])["customer_id"])
    # problems += [f"types: customer {i} is from 2010" for i in leaked_2010_ids(docs["types"], sealed)]
    # print each problem to sys.stderr, one per line; return 1 if problems else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```
Use the module attributes (`galaxy.OUT`, `SEALED_2010`) inside the functions, not copies taken at import time: the tests
replace them.

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a test fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `spike/src/site_export/cli.py`. Then run `.venv/bin/python -m spike.src.site_export.cli` once and check
  with `git status --short` that no data file changed.
- Allowed libraries: the standard library, pandas, jsonschema, referencing. Type hints and the given docstrings.
- These must pass: `.venv/bin/python -m pytest spike/tests/test_site_cli.py -q`, `.venv/bin/ruff check spike`,
  `.venv/bin/python -m mypy spike/src`.
- Do not run the full Python test suite; the judge will.
