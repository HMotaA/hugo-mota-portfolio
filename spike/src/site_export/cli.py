"""One command for all site data: runs the galaxy, types, engine, persona, evidence and meta exports, then validates and
guards the result.

Fails (exit 1) if a file breaks its schema, if any 2010 customer (the sealed E8 test year) reaches the site, or if
persona.json names a hidden trait, the answer key or a raw model field, or if evidence.json holds anything that could
be customer data (a customer_id key, or an array or object of more than 50 items).
Run from the repo root:  .venv/bin/python -m spike.src.site_export.cli
"""

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from . import engine, evidence, galaxy, meta, persona, types

REPO = Path(__file__).resolve().parents[3]
SCHEMAS = REPO / "site" / "schemas"
SEALED_2010 = REPO / "reports" / "e8" / "predictions_2010.csv"
DATASETS = ("galaxy", "types", "engine", "persona", "evidence", "meta")
SHOWS_CUSTOMERS = ("types", "persona")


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


def leaked_2010_ids(doc: dict[str, Any], sealed_ids: set[int]) -> list[int]:
    """Customer ids a types or persona document shows that belong to 2010, sorted."""
    shown = {c["customer_id"] for t in doc["types"] for c in t["customers"]}
    return sorted(shown & sealed_ids)


def main(argv: list[str]) -> int:
    """Export, validate, guard. Prints one line per problem; returns 0 only when there is none."""
    galaxy.main([])
    types.main([])
    engine.main([])
    persona.main([])
    evidence.main([])
    meta.main([])
    data = galaxy.OUT.parent
    docs = {name: json.loads((data / f"{name}.json").read_text()) for name in DATASETS}
    problems = [message for name in DATASETS for message in schema_errors(name, docs[name])]
    sealed = set(pd.read_csv(SEALED_2010, usecols=["customer_id"])["customer_id"])
    for name in SHOWS_CUSTOMERS:
        problems += [f"{name}: customer {i} is from 2010" for i in leaked_2010_ids(docs[name], sealed)]
    problems += [f"persona: forbidden key {path}" for path in persona.forbidden_keys(docs["persona"])]
    problems += [f"evidence: {path}" for path in evidence.leaks(docs["evidence"])]
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
