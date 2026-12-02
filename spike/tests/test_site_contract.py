"""The site-data/v1 contract (M3 plan section 4.7): the schemas are valid, the fixtures behave, and the E8 rule
(forest and AI persona lenses never combined into one number) is enforced by the schema itself."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

SITE = Path(__file__).resolve().parents[2] / "site"
SCHEMAS = SITE / "schemas"
FIXTURES = SITE / "fixtures"
SOURCES = {"real", "synthetic", "ai-inferred", "illustrative", "user-belief"}


def _load(path: Path) -> dict:
    return json.loads(path.read_text())


def _registry() -> Registry:
    resources = []
    for path in SCHEMAS.glob("*.schema.json"):
        schema = _load(path)
        resource = Resource.from_contents(schema)
        resources += [(schema["$id"], resource), (path.name, resource)]
    return Registry().with_resources(resources)


def validator(name: str) -> Draft202012Validator:
    return Draft202012Validator(_load(SCHEMAS / f"{name}.schema.json"), registry=_registry())


@pytest.mark.parametrize("path", sorted(SCHEMAS.glob("*.schema.json")), ids=lambda p: p.name)
def test_schemas_are_valid_2020_12(path: Path) -> None:
    Draft202012Validator.check_schema(_load(path))


def test_source_list_matches_the_badges() -> None:
    assert set(_load(SCHEMAS / "common.schema.json")["$defs"]["source"]["enum"]) == SOURCES


def test_every_x_source_names_a_known_source() -> None:
    def walk(node: object) -> list[str]:
        if isinstance(node, dict):
            found = [node["x-source"]] if "x-source" in node else []
            return found + [s for value in node.values() for s in walk(value)]
        if isinstance(node, list):
            return [s for value in node for s in walk(value)]
        return []

    used = [s for path in SCHEMAS.glob("*.schema.json") for s in walk(_load(path))]
    assert used and set(used) <= SOURCES


def test_data_properties_carry_their_source() -> None:
    for name in ("galaxy", "types"):
        props = _load(SCHEMAS / f"{name}.schema.json")["properties"]
        missing = [k for k, v in props.items() if k not in ("contract", "types", "customers") and "x-source" not in v]
        assert not missing, f"{name}: {missing}"


@pytest.mark.parametrize("name", ["galaxy", "types"])
def test_valid_fixture_passes(name: str) -> None:
    validator(name).validate(_load(FIXTURES / f"{name}.valid.json"))


@pytest.mark.parametrize("fixture", ["types.combined-lens.invalid.json", "types.forest-extra.invalid.json"])
def test_a_combined_forest_and_persona_number_is_rejected(fixture: str) -> None:
    errors = list(validator("types").iter_errors(_load(FIXTURES / fixture)))
    assert any("Additional properties are not allowed" in e.message for e in errors)


def test_colour_is_not_in_the_data() -> None:
    text = "".join(p.read_text() for p in SCHEMAS.glob("*.schema.json")).lower()
    for word in ('"hue"', '"color"', '"colour"', '"hex"'):
        assert word not in text


def test_types_need_exactly_100_customers() -> None:
    data = _load(FIXTURES / "types.valid.json")
    data["types"][0]["customers"].pop()
    assert not validator("types").is_valid(data)
