"""The numbers of the result pages outside the three verdicts are the ones in their committed tables.

The list is tests/published_numbers_more.py. The first test fills each sentence from its table and looks for it on the
page. The third counts the numbers that the list does not reach (step numbers, the levels in table headings, and tables
that other tests check): the count may fall but not grow.
"""

import re

import pytest
from published_numbers import ROOT
from published_numbers_more import (
    ASKED,
    BUDGET,
    DESK,
    ENTRIES,
    EXCEPTIONS,
    FOURTH,
    HOMES,
    MUNIS,
    NETWORK,
    PREDICT,
    SCANNED,
    TWO,
)
from test_published_numbers import every, filled

# A number with decimals, with a thousands comma or with a percent sign; not part of a name, a date or an address.
NUMBER = re.compile(r"(?<![\w.,/#-])(?:\d{1,3}(?:,\d{3})+|\d+\.\d+|\d+(?=%))(?![\w/-]|\.\d)")
# Numbers of each page that the list does not reach. Never raise one.
UNLISTED = {
    MUNIS: 20,
    HOMES: 14,
    SCANNED: 2,
    NETWORK: 7,
    DESK: 9,
    ASKED: 21,
    BUDGET: 2,
    PREDICT: 69,
    TWO: 313,
    FOURTH: 371,
}


def page(name: str) -> str:
    """Return the text of a page on one line."""
    return " ".join((ROOT / name).read_text(encoding="utf-8").split())


def unlisted(name: str, text: str) -> list[str]:
    """Return the numbers of a page that no blank and no exception of the list reaches, with their words."""
    seen = [(at, at + len(words)) for where, words, _ in EXCEPTIONS if where == name for at in every(text, words)]
    for where, sentence, cells in ENTRIES:
        if where == name:
            line, places = filled(sentence, [c() for c in cells])
            seen += [(at + a, at + b) for at in every(text, line) for a, b in places]
    return [
        text[max(0, m.start() - 40) : m.end() + 40]
        for m in NUMBER.finditer(text)
        if not any(a <= m.start() and m.end() <= b for a, b in seen)
    ]


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda e: e[1][:60])
def test_each_sentence_carries_the_numbers_of_its_tables(entry) -> None:
    name, sentence, cells = entry
    line, _ = filled(sentence, [c() for c in cells])
    assert line in page(name), f"{name} does not say what its table gives: {line}"


@pytest.mark.parametrize(("name", "words", "reason"), EXCEPTIONS)
def test_an_exception_is_still_on_its_page(name: str, words: str, reason: str) -> None:
    """An exception whose sentence is gone must leave the list."""
    assert reason
    assert words in page(name), f"{name} no longer says: {words}"


@pytest.mark.parametrize("name", UNLISTED)
def test_a_new_number_needs_a_sentence_in_the_list(name: str) -> None:
    """A number added to a page needs a sentence in the list, or an exception with its reason."""
    left = unlisted(name, page(name))
    assert len(left) <= UNLISTED[name], left


def test_a_changed_number_is_noticed() -> None:
    """The check itself can fail: one digit changed on a page, and a number that nobody listed."""
    text = page(FOURTH)
    assert "Calibration slope | 1.04 |" in text
    before = len(unlisted(FOURTH, text))
    assert len(unlisted(FOURTH, text.replace("Calibration slope | 1.04 |", "Calibration slope | 1.05 |"))) == before + 1
    assert len(unlisted(FOURTH, text + " It holds in 71% of places.")) == before + 1
