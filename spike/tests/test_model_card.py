"""M4 chapter 7: the judge's model card (site/src/content/model-card.json). Every number on the page names its source
file and a JSON pointer into it; this test reads each one and checks the value and how it is displayed. The card must
not show the 2010 (E8) result: that belongs to chapter 6 and its framing (M4 plan, section 2)."""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CARD = ROOT / "site" / "src" / "content" / "model-card.json"
SOURCES = json.loads((ROOT / "site" / "schemas" / "common.schema.json").read_text())["$defs"]["source"]["enum"]


@pytest.fixture(scope="module")
def card() -> dict:
    return json.loads(CARD.read_text())


def resolve(doc: object, pointer: str) -> object:
    for part in pointer.lstrip("/").split("/"):
        doc = doc[int(part)] if isinstance(doc, list) else doc[part]  # type: ignore[index]
    return doc


def shown(value: object) -> set[str]:
    """Every way the page may print this value."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return {str(value)}
    if isinstance(value, int):
        return {f"{value:,}"}
    forms = {f"{value:.2f}", f"{value:.3f}"}
    if 0 <= value <= 1:
        forms |= {f"{100 * value:.0f}%", f"{100 * value:.1f}%"}
    return forms


def test_shape(card: dict) -> None:
    assert list(card) == ["contract", "written_by", "lede", "layers", "facts", "protocol", "limits", "next"]
    assert card["contract"] == "site-data/v1" and card["written_by"] == "judge"
    assert [layer["source"] for layer in card["layers"]] == ["real", "synthetic", "ai-inferred"]
    assert [layer["mark"] for layer in card["layers"]] == ["●", "◇", "✦"]
    assert all(set(layer) == {"source", "mark", "name", "what", "used_for"} for layer in card["layers"])
    assert card["protocol"] and card["limits"]


@pytest.mark.parametrize("i", range(22))
def test_every_fact_matches_its_file(card: dict, i: int) -> None:
    fact = card["facts"][i]
    assert set(fact) == {"layer", "label", "display", "file", "pointer", "value"}
    assert fact["layer"] in SOURCES
    source = json.loads((ROOT / fact["file"]).read_text())
    assert resolve(source, fact["pointer"]) == fact["value"]
    assert any(fact["display"].startswith(form) for form in shown(fact["value"])), fact


def test_twenty_two_facts(card: dict) -> None:
    assert len(card["facts"]) == 22


def test_the_check_3_fact_counts_every_robust_call(card: dict) -> None:
    pilot = json.loads((ROOT / "reports" / "simulator_pilot.json").read_text())["check_3_labels"]["by_label"]
    fact = next(f for f in card["facts"] if f["pointer"].endswith("/Robust/right"))
    assert fact["display"] == f"{pilot['Robust']['right']} of {pilot['Robust']['calls']}"
    assert pilot["Leaning"]["calls"] == 0 and pilot["Depends on assumptions"]["calls"] == 0  # the limit the card states


def test_the_p2_limit_is_true() -> None:
    checks = json.loads((ROOT / "reports" / "generator_checks.json").read_text())["recoverability"]
    assert checks["P2"]["passed"] and not checks["P2_observable"]["passed"]


def test_no_2010_result_on_this_page(card: dict) -> None:
    text = json.dumps(card, ensure_ascii=False)
    assert "reports/e8" not in text
    for result in ("52.1", "45.3", "0.689", "0.517", "AUC 0.69"):
        assert result not in text
    assert "chapter 6" in card["next"]
