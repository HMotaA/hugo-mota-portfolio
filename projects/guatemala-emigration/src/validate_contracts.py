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


def load_validators(schemas: dict[str, Path], problems: list[str]) -> dict[str, Draft202012Validator]:
    """Return a validator per valid schema; add one problem line per schema that is not valid draft 2020-12."""
    validators = {}
    for name, path in schemas.items():
        schema = json.loads(path.read_text(encoding="utf-8"))
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError as err:
            problems.append(f"{path.name}: not a valid draft 2020-12 schema: {err.message}")
            continue
        validators[name] = Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)
    return validators


def example_problems(example: Path, validator: Draft202012Validator) -> list[str]:
    """Return one line per place an example breaks its schema."""
    lines = []
    for error in validator.iter_errors(json.loads(example.read_text(encoding="utf-8"))):
        where = "/".join(str(p) for p in error.absolute_path) or "(root)"
        lines.append(f"{example.name}: {where}: {error.message}")
    return lines


def check(root: Path) -> list[str]:
    """Return one problem line per invalid schema, missing schema or example, and invalid example."""
    problems: list[str] = []
    schemas = {p.name.removesuffix(".schema.json"): p for p in sorted((root / "contracts").glob("*.schema.json"))}
    validators = load_validators(schemas, problems)
    examples = sorted((root / "contracts/examples").glob("*.example.json"))
    for ex in examples:
        name = schema_name(ex)
        if name not in schemas:
            problems.append(f"{ex.name}: no schema contracts/{name}.schema.json")
        elif name in validators:
            problems += example_problems(ex, validators[name])
    covered = {schema_name(ex) for ex in examples}
    if not schemas:
        problems.append(f"{root / 'contracts'}: no schema found")
    problems += [f"{name}.schema.json: no example" for name in schemas if name not in covered]
    return problems


def main(argv: list[str]) -> int:
    """CLI: [project_root]; print each problem, then a one-line verdict; exit 1 on any problem."""
    root = Path(argv[0]) if argv else Path(".")
    problems = check(root)
    for line in problems:
        print(f"FAIL  {line}")  # noqa: T201 - the command line prints its findings
    n_schemas = len(list((root / "contracts").glob("*.schema.json")))
    n_examples = len(list((root / "contracts/examples").glob("*.example.json")))
    print(f"{'FAIL' if problems else 'PASS'}  {n_schemas} schemas, {n_examples} examples, {len(problems)} problem(s)")  # noqa: T201 - one result line
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
