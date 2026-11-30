"""Acceptance tests for brief B-012b (one named constant for the 'never contacted' sentinel).
Written before implementation; the coder may not edit them."""

import re
from pathlib import Path

from spike.src.clean import INTEGER_RANGES
from spike.src.profile import NEVER_CONTACTED_PDAYS

SRC = Path(__file__).resolve().parents[2] / "spike" / "src"
LITERAL_USE = re.compile(r"[=!]=\s*999\b|\b999\s*[=!]=|\"value\":\s*999\b|,\s*999\)")


def test_constant():
    assert NEVER_CONTACTED_PDAYS == 999
    assert INTEGER_RANGES["pdays"] == (0, NEVER_CONTACTED_PDAYS)


def test_no_literal_999_left_in_code():
    hits = []
    for path in sorted(SRC.rglob("*.py")):
        for n, line in enumerate(path.read_text().splitlines(), 1):
            code = line.split("#", 1)[0]
            if LITERAL_USE.search(code):
                hits.append(f"{path.relative_to(SRC)}:{n}: {line.strip()}")
    assert hits == [], "\n".join(hits)
