"""Tests for scripts/m1_read_rows.py (M1 T-111 runner); the model call and the page image are stubbed."""

import json
import sys
from pathlib import Path
from typing import Any

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import m1_read_rows as mr  # noqa: E402

SCHEMA = json.loads((ROOT / "contracts/cell_read.schema.json").read_text(encoding="utf-8"))


def cell(cid: str, x: float) -> dict[str, Any]:
    """One synthetic index row at left edge x."""
    return {
        "cell_id": cid,
        "cuadro": "A3",
        "page": 70,
        "departamento": "Sololá",
        "fila": 1,
        "box": [x, 0.4, x + 0.04, 0.41],
        "value": 7,
    }


CELLS = [cell("A3|Sololá|1|left", 0.1), cell("A3|Sololá|1|mid", 0.3), cell("A3|Sololá|1|right", 0.5)]


@pytest.fixture
def stub(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Replace the page crop and the model call; the reply is set per test."""
    state = {"reply": ""}
    monkeypatch.setattr(mr, "strip_png", lambda page, cells: b"png")
    monkeypatch.setattr(mr, "ask", lambda png: (state["reply"], {"prompt_tokens": 9, "completion_tokens": 3}, 0.25))
    return state


def test_records_map_by_position_and_keep_only_wanted(stub: dict[str, str]) -> None:
    """Numbers go to cells left to right; only read-list cells are written; rows pass the contract."""
    stub["reply"] = "1,234 56 7"
    reads, use = mr.records("A3|70|Sololá|1", CELLS, {"A3|Sololá|1|left", "A3|Sololá|1|right"}, "v", "r-0123456789ab")
    assert [(r["cell_id"], r["value"]) for r in reads] == [("A3|Sololá|1|left", 1234), ("A3|Sololá|1|right", 7)]
    for r in reads:
        jsonschema.validate(r, SCHEMA)
        assert r["reader"] == "row_qwen"
    assert use["numbers_in_reply"] == 3
    assert use["cells_in_row"] == 3
    assert use["tokens_in"] == 9
    assert use["latency_ms"] == 250


def test_records_count_mismatch_gives_null(stub: dict[str, str]) -> None:
    """A reply with too few numbers leaves every cell null, with the reply kept as raw."""
    stub["reply"] = "1,234 56"
    reads, use = mr.records(
        "k", CELLS, {"A3|Sololá|1|left", "A3|Sololá|1|mid", "A3|Sololá|1|right"}, "v", "r-0123456789ab"
    )
    assert [r["value"] for r in reads] == [None, None, None]
    assert reads[0]["raw"] == "1,234 56"
    assert use["numbers_in_reply"] == 2


def test_records_never_use_the_truth(stub: dict[str, str]) -> None:
    """Changing the index value changes nothing written."""
    stub["reply"] = "4 5 6"
    a, _ = mr.records("k", CELLS, {"A3|Sololá|1|left", "A3|Sololá|1|mid", "A3|Sololá|1|right"}, "v", "r-0123456789ab")
    spy = [dict(c, value=None) for c in CELLS]
    b, _ = mr.records("k", spy, {"A3|Sololá|1|left", "A3|Sololá|1|mid", "A3|Sololá|1|right"}, "v", "r-0123456789ab")
    assert a == b


def test_prompt_and_border() -> None:
    """The prompt and image settings are the ones the run plan names."""
    assert mr.ROW_PROMPT.startswith("This image shows one row of numbers")
    assert mr.BORDER == 20
    assert mr.REPEAT_SEED == 20261218
