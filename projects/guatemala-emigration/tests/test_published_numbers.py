"""Every number of the README, the model card and the three verdicts is the one in its committed table.

The list is tests/published_numbers.py. The first test fills each sentence from its table and looks for it on the page.
The second asks that no number on those pages stands outside the list.
"""

import re

import pytest
from published_numbers import ANSWER1, ANSWER2, ANSWER4, CARD, ENTRIES, EXCEPTIONS, README, ROOT

PAGES = (README, CARD, ANSWER1, ANSWER2, ANSWER4)
NUMBER = re.compile(r"(?<![\w.])[\u2212+]?\d+(?:,\d{3})*(?:\.\d+)?%?")
YEAR = r"(?:19|20)\d\d"
MONTH = r"(?:July|August|December)"
# Digits that are not results: addresses, code, dates, the numbering of the study's parts, and names.
NOT_RESULTS = re.compile(
    "|".join(
        [
            r"\]\([^)]*\)",
            r"```.*?```",
            r"`[^`]*`",
            rf"\b\d+(?: to \d+)? {MONTH}(?: {YEAR})?",
            rf"\b{YEAR}-\d\d-\d\d\b",
            rf"\b{YEAR}(?:\u2013{YEAR})?\b",
            r"#+ \d+\. ",
            r"\b(?:[Pp]arts?|[Ff]indings?|sections?|[Ss]tep|Amendment|Table|table|Figure|M|R|D|T|D-|T-)\s?"
            r"\d+(?:\.\d)?(?:(?:, | to | and )\d+)*\b(?!%)",
            r"\*Parts\*: 1, prediction \(finding 1\); 2, conditions \(2\); 3, types \(3, 4\); 4, people \(5\)\.",
            r"\u00a7\d+",
            r"rule 5d6375d",
            r"Python 3\.14",
            r"CC BY 3\.0 IGO",
        ]
    ),
    re.DOTALL,
)
# Numbers fixed by a rule or by a definition, not read from a result. A sentence of the list may print only these.
FIXED = {
    "95%": "the level of every published interval",
    "90%": "the level of the predictions' intervals",
    "15\u201329": "an age group",
    "15\u201324": "an age group",
    "10\u201359": "an age group",
    "26\u201359": "an age group",
    "5-year": "the width of the age bands",
    "20-point": "the unit of the urban association",
    "20 points": "the unit of the urban association",
    "near 0": "no association",
    "0 in": "no association",
    "include 0": "no association",
    "excludes 0": "no association",
    "each exclude 0": "no association",
    "2-type": "the kind of split",
    "0.5-point": "the bar of Part 1, docs/plan-emigration-drivers.md section 5",
    "limits 0.8 to 1.2": "the calibration limits of Part 1",
    "limits 0.9 to 1.1": "the calibration limits of Part 4",
    "0.8\u20131.2": "the calibration limits of Part 1",
    "80\u201397%": "the coverage limits of Part 1",
    "0.8 bar": "the bar of docs/rule-full-cov.md",
    "80% sign rule": "docs/rule-spatial-stability.md",
    "the 4 distinct": "the four associations named beside it",
    "4 distinct": "the four associations named beside it",
    "k = 5": "the number of neighbours of a graph",
    "5 or more people": "a size of household",
    "for every 100": "the base of a share",
    "Review it in 5 minutes": "a link",
    "4 times in 5": "the power that defines a detectable gain, docs/rule-mde.md",
    "a gain of 1.5 points would": "a planted gain; its words are tied in tests/test_design_power.py",
    "for 1 point the answer": "a planted gain; its words are tied in tests/test_design_power.py",
    "1 point would be found": "a planted gain",
    "of 10 cases": "the base of a share",
}


def page(name: str) -> str:
    """Return the text of a page on one line; of a results page, only its verdict."""
    text = (ROOT / name).read_text(encoding="utf-8")
    if name not in (README, CARD):
        text = re.split(r"^## ", text.split("\n## Answer\n", 1)[1], maxsplit=1, flags=re.MULTILINE)[0]
    return " ".join(text.split())


def filled(sentence: str, values: list[str]) -> tuple[str, list[tuple[int, int]]]:
    """Fill the blanks of a sentence; return it with the place of each number."""
    pieces = sentence.split("{}")
    assert len(pieces) == len(values) + 1, f"{len(values)} cells for {len(pieces) - 1} blanks: {sentence}"
    text, places = pieces[0], []
    for value, piece in zip(values, pieces[1:], strict=True):
        places.append((len(text), len(text) + len(value) + piece.startswith("%")))
        text += value + piece
    return text, places


def every(text: str, part: str) -> list[int]:
    """Return where a sentence starts, each time it is on the page."""
    return [m.start() for m in re.finditer(re.escape(part), text)]


def unseen(name: str, text: str) -> list[str]:
    """Return the numbers of a page that no blank, exception, fixed number or label accounts for, with their words."""
    seen = [m.span() for m in NOT_RESULTS.finditer(text)]
    for words in FIXED:
        seen += [(m.start(), m.end()) for m in re.finditer(rf"(?<![\w.]){re.escape(words)}", text)]
    for pages, sentence, _ in EXCEPTIONS:
        seen += [(at, at + len(sentence)) for at in every(text, sentence) if name in pages]
    for pages, sentence, cells in ENTRIES:
        if name in pages:
            line, places = filled(sentence, [c() for c in cells])
            seen += [(at + a, at + b) for at in every(text, line) for a, b in places]
    return [
        text[max(0, m.start() - 40) : m.end() + 40]
        for m in NUMBER.finditer(text)
        if not any(a <= m.start() and m.end() <= b for a, b in seen)
    ]


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda e: e[1][:60])
def test_each_sentence_carries_the_numbers_of_its_tables(entry) -> None:
    pages, sentence, cells = entry
    line, _ = filled(sentence, [c() for c in cells])
    for name in pages:
        assert line in page(name), f"{name} does not say what its table gives: {line}"


@pytest.mark.parametrize("name", PAGES)
def test_every_number_of_the_page_is_in_the_list(name: str) -> None:
    """A new number needs a sentence in the list, or an exception with its reason."""
    assert unseen(name, page(name)) == []


@pytest.mark.parametrize(("pages", "sentence", "reason"), EXCEPTIONS)
def test_an_exception_is_still_on_its_page(pages: tuple[str, ...], sentence: str, reason: str) -> None:
    """An exception whose sentence is gone must leave the list."""
    assert reason
    for name in pages:
        assert sentence in page(name), f"{name} no longer says: {sentence}"


def test_a_changed_number_is_noticed() -> None:
    """The check itself can fail: one digit changed on a page, and a number that nobody listed."""
    text = page(README)
    assert "missed by 3.45 points on average" in text
    assert unseen(README, text.replace("missed by 3.45 points", "missed by 3.55 points")) != []
    assert unseen(README, text + " It holds in 71% of places.") != []
