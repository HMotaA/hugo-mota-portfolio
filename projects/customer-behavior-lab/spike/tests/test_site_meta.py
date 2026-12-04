"""B-020c: meta.json, the provenance and fingerprints of the site data (M3 plan, section 5)."""

import hashlib
import json

import pytest

from spike.src.site_export import meta as M
from spike.tests.test_site_contract import SCHEMAS, validator


def _schema(name: str) -> dict:
    return json.loads((SCHEMAS / f"{name}.schema.json").read_text())


def x_sources(node: dict, common: dict, prefix: str = "") -> dict[str, str]:
    """Field path -> x-source for every annotated property, following refs into common.schema.json."""
    if "$ref" in node and node["$ref"].startswith("common.schema.json#/$defs/"):
        node = common["$defs"][node["$ref"].rsplit("/", 1)[1]]
    found: dict[str, str] = {}
    for key, sub in node.get("properties", {}).items():
        path = f"{prefix}{key}"
        if "$ref" in sub and sub["$ref"].startswith("common.schema.json#/$defs/"):
            target = common["$defs"][sub["$ref"].rsplit("/", 1)[1]]
            sub = {**target, **{k: v for k, v in sub.items() if k != "$ref"}}
        if "x-source" in sub:
            found[path] = sub["x-source"]
        if sub.get("type") == "array" and isinstance(sub.get("items"), dict):
            found.update(x_sources(sub["items"], common, f"{path}[]."))
        elif "properties" in sub:
            found.update(x_sources(sub, common, f"{path}."))
    return found


@pytest.fixture(scope="module")
def doc() -> dict:
    return M.build_meta(M.DATA)


def test_sha256_of_a_file(tmp_path) -> None:
    f = tmp_path / "x.bin"
    f.write_bytes(b"customer behavior lab")
    assert M.sha256(f) == hashlib.sha256(b"customer behavior lab").hexdigest()


def test_document_is_schema_valid(doc: dict) -> None:
    validator("meta").validate(doc)
    assert list(doc) == ["contract", "licence", "inputs", "datasets"]


def test_inputs_are_fingerprinted(doc: dict) -> None:
    assert list(doc["inputs"]) == M.INPUTS
    assert "generated/spike-v0.9/history.csv.gz" in M.INPUTS and "reports/simulator_pilot.json" in M.INPUTS
    for chapter_3 in ("reports/e8/decisions_2010_run.jsonl.gz", "reports/e8/cards_2010_run.jsonl.gz",
                      "generated/forest/oof_predictions.csv.gz", "reports/m5/hand_check.json",
                      "reports/e8/result_2010.json", "reports/e8/ai_layer_2010.json", "reports/e1/result_test_block.json"):
        assert chapter_3 in M.INPUTS
    for name, digest in doc["inputs"].items():
        assert digest == hashlib.sha256((M.REPO / name).read_bytes()).hexdigest()


def test_datasets_point_at_the_written_files(doc: dict) -> None:
    assert list(doc["datasets"]) == ["galaxy", "types", "engine", "persona", "evidence"]
    for name, entry in doc["datasets"].items():
        assert entry["file"] == f"{name}.json"
        assert entry["sha256"] == hashlib.sha256((M.DATA / entry["file"]).read_bytes()).hexdigest()


@pytest.mark.parametrize("name", ["galaxy", "types", "engine", "persona", "evidence"])
def test_provenance_repeats_the_schema(doc: dict, name: str) -> None:
    """Every annotated field, except the forest and AI lenses, which are reserved until M4-M5 and hold no data yet."""
    reserved = (".forest.", ".ai.")
    expected = {k: v for k, v in x_sources(_schema(name), _schema("common")).items()
                if not any(r in f".{k}" for r in reserved)}
    assert doc["datasets"][name]["provenance"] == expected


def test_no_timestamps_so_reruns_are_identical(doc: dict) -> None:
    assert M.build_meta(M.DATA) == doc
    assert "time" not in json.dumps(doc).lower() and "date" not in json.dumps(doc).lower()


def test_committed_file_is_fresh(doc: dict) -> None:
    assert M.OUT.read_text() == json.dumps(doc, indent=2) + "\n"


def test_main_writes_the_file(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(M, "OUT", tmp_path / "meta.json")
    assert M.main([]) == 0
    assert json.loads((tmp_path / "meta.json").read_text())["contract"] == "site-data/v1"
