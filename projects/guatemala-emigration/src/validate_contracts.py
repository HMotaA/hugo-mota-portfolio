"""Check every JSON Schema in contracts/ and validate every example against its schema (M0 T-011, judge-written).

An example `contracts/examples/<name>[.<variant>].example.json` is validated against `contracts/<name>.schema.json`.
Every schema must be valid draft 2020-12 and have at least one example; an example with no schema fails.
"""

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError


def schema_name(example: Path) -> str:
    """Return the schema an example belongs to: the file name up to its first dot."""
    return example.name.split(".", 1)[0]


def check(root: Path) -> list[str]:
    """Return one problem line per invalid schema, missing schema or example, and invalid example."""
    problems = []
    schemas = {p.name.removesuffix(".schema.json"): p for p in sorted((root / "contracts").glob("*.schema.json"))}
    validators = {}
    for name, path in schemas.items():
        schema = json.loads(path.read_text(encoding="utf-8"))
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError as err:
            problems.append(f"{path.name}: not a valid draft 2020-12 schema: {err.message}")
            continue
        validators[name] = Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)
    examples = sorted((root / "contracts/examples").glob("*.example.json"))
    for ex in examples:
        name = schema_name(ex)
        if name not in schemas:
            problems.append(f"{ex.name}: no schema contracts/{name}.schema.json")
            continue
        if name not in validators:
            continue
        for err in validators[name].iter_errors(json.loads(ex.read_text(encoding="utf-8"))):
            where = "/".join(str(p) for p in err.absolute_path) or "(root)"
            problems.append(f"{ex.name}: {where}: {err.message}")
    covered = {schema_name(ex) for ex in examples}
    problems += [f"{name}.schema.json: no example" for name in schemas if name not in covered]
    return problems


def main(argv: list[str]) -> int:
    """CLI: [project_root]; print each problem, then a one-line verdict; exit 1 on any problem."""
    root = Path(argv[0]) if argv else Path(".")
    problems = check(root)
    for line in problems:
        print(f"FAIL  {line}")
    n_schemas = len(list((root / "contracts").glob("*.schema.json")))
    n_examples = len(list((root / "contracts/examples").glob("*.example.json")))
    print(f"{'FAIL' if problems else 'PASS'}  {n_schemas} schemas, {n_examples} examples, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
