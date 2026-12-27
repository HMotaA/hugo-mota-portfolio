"""Tests for scripts/m1_join_claude.py on synthetic sheets (no real key or answer)."""

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("jc", Path(__file__).parents[1] / "scripts" / "m1_join_claude.py")
assert SPEC
assert SPEC.loader
jc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(jc)


@pytest.mark.parametrize(
    ("raw", "value"),
    [
        ("12,345", 12345),
        ("1.234", 1234),
        ("1 234", 1234),
        ("0", 0),
        ("?", None),
        ("", None),
        ("1,2O3", None),
        ("-", None),
    ],
)
def test_to_value(raw, value):
    assert jc.to_value(raw) == value


def test_parse_answer_keeps_first_line_per_number():
    assert jc.parse_answer("1\t5\n2\t?\nnoise\n1\t9\n3\t 7 \n") == {1: "5", 2: "?", 3: "7"}


def _sheet(tmp_path: Path, text: str, sha: str | None = None) -> Path:
    ans = tmp_path / "s-001.tsv"
    ans.write_text(text, encoding="utf-8")
    ans.with_suffix(".sha256").write_text((sha or hashlib.sha256(text.encode()).hexdigest()) + "  s-001.tsv\n", "utf-8")
    return ans


KEY = {
    "1": {"cell_id": "A3|Zacapa|2|jefe_hogar", "decoy": False},
    "2": {"cell_id": "B1|Petén|0|total", "decoy": True},
    "3": {"cell_id": "C2|Jalapa|4|otro", "decoy": False},
}
M = {"sheet": "s-001", "set": "hard", "n": 3, "decoys": 1}


def test_join_buckets_values_and_status(tmp_path):
    rows, st = jc.join_sheet(M, KEY, _sheet(tmp_path, "1\t1,204\n2\t?\n"), True, 6.0)
    assert [(b, r["cell_id"], r["value"], r["raw"]) for b, r in rows] == [
        ("reads", "A3|Zacapa|2|jefe_hogar", 1204, "1,204"),
        ("decoys", "B1|Petén|0|total", None, "?"),
        ("reads", "C2|Jalapa|4|otro", None, ""),
    ]
    assert all(r["seconds"] == 2.0 and r["reader"] == "claude_blind" and r["confidence"] is None for _, r in rows)
    assert (st["missing_lines"], st["unreadable"], st["blind"]) == (1, 1, True)


def test_not_blind_sheet_goes_to_its_own_bucket(tmp_path):
    rows, _ = jc.join_sheet(M, KEY, _sheet(tmp_path, "1\t5\n2\t6\n3\t7\n"), False, None)
    assert [b for b, _ in rows] == ["reads_not_blind", "decoys", "reads_not_blind"]
    assert rows[0][1]["seconds"] == 0.0


def test_hash_mismatch_fails(tmp_path):
    with pytest.raises(ValueError, match="does not match"):
        jc.join_sheet(M, KEY, _sheet(tmp_path, "1\t5\n", sha="0" * 64), True, 1.0)


def test_key_numbers_must_cover_sheet(tmp_path):
    with pytest.raises(ValueError, match="key numbers"):
        jc.join_sheet(M | {"n": 4}, KEY, _sheet(tmp_path, "1\t5\n"), True, 1.0)


def test_rows_match_cell_read_contract(tmp_path):
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads((Path(__file__).parents[1] / "contracts/cell_read.schema.json").read_text(encoding="utf-8"))
    rows, _ = jc.join_sheet(M, KEY, _sheet(tmp_path, "1\t" + "9" * 80 + "\n2\t3\n3\t4\n"), True, 3.0)
    for _, r in rows:
        jsonschema.validate(r, schema)


def test_wall_seconds(tmp_path):
    log = tmp_path / "a.output"
    log.write_text(
        '{"timestamp": "2026-12-18T01:00:00.000Z"}\nnot json\n{"x": 1}\n{"timestamp": "2026-12-18T01:00:07.500Z"}\n',
        encoding="utf-8",
    )
    assert jc.wall_seconds(log) == 7.5
    one = tmp_path / "b.output"
    one.write_text('{"timestamp": "2026-12-18T01:00:00Z"}\n', encoding="utf-8")
    assert jc.wall_seconds(one) is None


def test_only_ascii_digits_are_numbers():
    """`isdigit` also accepts a superscript two, which int() refuses: one such answer stopped the whole join."""
    assert jc.to_value("1\u00b2") is None
    assert jc.parse_answer("\u00b2\t5\n1\t7\n") == {1: "7"}


def test_wrong_arguments_print_the_usage(capsys):
    assert jc.main([]) == 2
    assert "usage: " in capsys.readouterr().err
