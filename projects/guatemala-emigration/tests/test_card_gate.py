"""The audit-card gate lets through only the open fails that are listed, dated and explained (scripts/card_gate.py)."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("card_gate", ROOT / "scripts/card_gate.py")
assert spec is not None
assert spec.loader is not None
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

ENTRY = {
    "date": "2026-12-25",
    "reason": "The run's warnings were never saved and cannot be recovered.",
    "not_claimed": "that the run gave no warning",
}
C1 = "FAIL  line 9: C1 is an open fail; fix it and rerun the check, or withdraw the claim"
MISSING = "FAIL  row D7 is missing from the card (templates/audit-card.md)"


def output(*lines: str) -> str:
    """Return a checker output with its closing count."""
    return "\n".join([*lines, f"{'FAIL' if lines else 'PASS'}  card.md: 31 row(s), {len(lines)} problem(s)"])


def test_a_clean_card_and_a_listed_fail_pass() -> None:
    assert gate.problems(output(), {}) == []
    assert gate.problems(output(C1), {"C1": ENTRY}) == []


@pytest.mark.parametrize(
    ("text", "listed", "says"),
    [
        (output(C1), {}, "C1 is an open fail"),
        (output(MISSING), {}, "row D7 is missing"),
        (output(C1, MISSING), {"C1": ENTRY, "D7": ENTRY}, "row D7 is missing"),
        (output(C1.replace("C1", "D3")), {"C1": ENTRY}, "D3 is an open fail"),
        (output(), {"C1": ENTRY}, "no longer has it"),
        (output(C1), {"C1": {**ENTRY, "reason": "lost"}}, "'reason' is missing or too short"),
        (output(C1), {"C1": {k: v for k, v in ENTRY.items() if k != "date"}}, "'date' is missing"),
        (output(C1).replace("1 problem", "2 problem"), {"C1": ENTRY}, "2 problem(s), 1 were read"),
        ("Traceback (most recent call last):", {}, "last line is not its count"),
        ("", {}, "last line is not its count"),
    ],
)
def test_anything_else_fails(text: str, listed: dict[str, dict[str, str]], says: str) -> None:
    assert any(says in x for x in gate.problems(text, listed))


def test_every_listed_fail_is_a_fail_on_its_card() -> None:
    """The list never softens a card: each row it names reads "fail" there, and no card has a fail it does not name."""
    listed = json.loads((ROOT / "docs/checks/open_fails.json").read_text(encoding="utf-8"))
    for name in ["extraction", "desk", "agent", "part4", "reader", "error-budget"]:
        card = (ROOT / f"docs/ds-audit-{name}.md").read_text(encoding="utf-8")
        fails = set(re.findall(r"^\| (\w+) [^|]*\| \**fail\** \|", card, flags=re.M))
        assert fails == set(listed.get(f"ds-audit-{name}.md", {})), name
