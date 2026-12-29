"""Tests for src/validate_contracts.py (M0 T-011): schemas valid, every example valid, nothing unpaired."""

import json
import shutil
from pathlib import Path

import pytest

from src import validate_contracts as vc

ROOT = Path(__file__).resolve().parents[1]


def _copy(tmp_path: Path) -> Path:
    """Copy contracts/ into a scratch project root."""
    shutil.copytree(ROOT / "contracts", tmp_path / "contracts")
    return tmp_path


def test_real_contracts_pass(capsys: pytest.CaptureFixture[str]) -> None:
    """Every schema in the repo is valid and every example validates."""
    assert vc.main([str(ROOT)]) == 0
    assert capsys.readouterr().out.startswith("PASS  7 schemas, 8 examples, 0 problem(s)")


def test_schema_name() -> None:
    """A variant example belongs to the schema named before its first dot."""
    assert vc.schema_name(Path("answer.refusal.example.json")) == "answer"
    assert vc.schema_name(Path("cell.example.json")) == "cell"


def _edit(path: Path, fn) -> None:
    """Load a JSON file, change it with fn, write it back."""
    data = json.loads(path.read_text(encoding="utf-8"))
    fn(data)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_planted_failures(tmp_path: Path) -> None:
    """A missing required field, a wrong type, an extra field, a bad schema, an orphan and an unexampled schema fail."""
    root = _copy(tmp_path)
    ex = root / "contracts/examples"
    _edit(ex / "answer.example.json", lambda d: d.pop("qid"))
    _edit(ex / "answer.refusal.example.json", lambda d: d.update(refused="yes"))
    _edit(ex / "cell.example.json", lambda d: d.update(unexpected_field=1))
    _edit(root / "contracts/replay.schema.json", lambda d: d.update(type="no-such-type"))
    (ex / "ghost.example.json").write_text("{}", encoding="utf-8")
    (ex / "site_table.example.json").unlink()
    problems = vc.check(root)
    text = "\n".join(problems)
    assert "answer.example.json: (root): 'qid' is a required property" in text
    assert "answer.refusal.example.json: refused:" in text
    assert "cell.example.json: (root): Additional properties are not allowed" in text
    assert "replay.schema.json: not a valid draft 2020-12 schema" in text
    assert "ghost.example.json: no schema contracts/ghost.schema.json" in text
    assert "site_table.schema.json: no example" in text
    assert vc.main([str(root)]) == 1


def test_format_is_checked(tmp_path: Path) -> None:
    """A date-time field with a non-date value fails when the schema declares a format."""
    root = _copy(tmp_path)
    schema = json.loads((root / "contracts/answer.schema.json").read_text(encoding="utf-8"))
    fmt = schema["properties"]["as_of"].get("format")
    if fmt is None:
        pytest.skip("answer.as_of declares no format")
    _edit(root / "contracts/examples/answer.example.json", lambda d: d.update(as_of="not a date"))
    assert any(p.startswith("answer.example.json: as_of:") for p in vc.check(root))


def test_a_folder_without_schemas_fails(tmp_path: Path) -> None:
    """A mistyped root checked nothing and printed PASS."""
    assert any("no schema found" in p for p in vc.check(tmp_path))
    assert vc.main([str(tmp_path)]) == 1
