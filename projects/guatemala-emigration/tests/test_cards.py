"""The data and model cards (M5 T-501, T-502) cite only files that exist, and give every model a role."""

import re
from pathlib import Path

import pytest

CARDS = [Path("docs/data-card.md"), Path("docs/model-card.md")]
PATH = re.compile(r"`((?:docs|data|reports|config|src|results)/[^`\s]+)`")
ROLES = ("pre-registered", "sensitivity", "post hoc")


@pytest.mark.parametrize("card", CARDS, ids=str)
def test_cited_files_exist(card: Path) -> None:
    cited = set(PATH.findall(card.read_text(encoding="utf-8")))
    assert cited
    missing = sorted(p for p in cited if not Path(p).exists())
    assert missing == []


def test_every_model_row_has_a_role() -> None:
    text = Path("docs/model-card.md").read_text(encoding="utf-8")
    rows = [
        line for line in text.splitlines() if line.startswith("| ") and not line.startswith(("| Model", "| Component"))
    ]
    model_rows = [r for r in rows if r.count("|") == 5 and "---" not in r and "Milestone" not in r]
    assert len(model_rows) >= 14
    for row in model_rows:
        role = row.split("|")[2]
        assert any(w in role for w in ROLES) or "M6" in row or "M7" in row, row
