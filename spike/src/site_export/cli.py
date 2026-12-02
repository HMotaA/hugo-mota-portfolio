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

from . import engine, galaxy, meta, types

REPO = Path(__file__).resolve().parents[3]
SCHEMAS = REPO / "site" / "schemas"
SEALED_2010 = REPO / "reports" / "e8" / "predictions_2010.csv"
DATASETS = ("galaxy", "types", "engine", "meta")


def schema_errors(name: str, doc: dict[str, Any]) -> list[str]:
    """Messages for every way doc breaks site/schemas/<name>.schema.json (empty when valid)."""
    resources = []
    for path in sorted(SCHEMAS.glob("*.schema.json")):
        schema = json.loads(path.read_text())
        resource = Resource.from_contents(schema)
        resources += [(schema["$id"], resource), (path.name, resource)]
    schema = json.loads((SCHEMAS / f"{name}.schema.json").read_text())
    validator = Draft202012Validator(schema, registry=Registry().with_resources(resources))
    return [f"{name}: {error.message}" for error in validator.iter_errors(doc)]


def leaked_2010_ids(types_doc: dict[str, Any], sealed_ids: set[int]) -> list[int]:
    """Customer ids shown on the site that belong to 2010, sorted."""
    shown = {c["customer_id"] for t in types_doc["types"] for c in t["customers"]}
    return sorted(shown & sealed_ids)


def main(argv: list[str]) -> int:
    """Export, validate, guard. Prints one line per problem; returns 0 only when there is none."""
    galaxy.main([])
    types.main([])
    engine.main([])
    meta.main([])
    data = galaxy.OUT.parent
    docs = {name: json.loads((data / f"{name}.json").read_text()) for name in DATASETS}
    problems = [message for name in DATASETS for message in schema_errors(name, docs[name])]
    sealed = set(pd.read_csv(SEALED_2010, usecols=["customer_id"])["customer_id"])
    problems += [f"types: customer {i} is from 2010" for i in leaked_2010_ids(docs["types"], sealed)]
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
