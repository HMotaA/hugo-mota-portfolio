"""B-056: the checks every recorded persona answer must pass before the site shows it (M5 plan, §5)."""

import gzip
import json
from collections import Counter

import pytest

from spike.src.persona import answer as A

SCRIPT = ("Phone call from your bank, the agent says: 'Hello, I'm calling about a simple savings option: you put "
          "aside from 100 euros for 3 months, it earns 2% a year, no fees, and you get it all back at the end. "
          "Would that interest you?'")
CARD = "Your money: about EUR 1050 a month. Your loan payments take about EUR 360 a month."
MOMENT = "It is Sunday 25 May 2008, 10:00. Your current account balance is about EUR 1,070."


def ok(thought: str, **fields: object) -> dict:
    return {"understood": True, "deal_breaker": "none", "interested": False, "thought": thought, **fields}


@pytest.mark.parametrize("text, amounts", [
    ("about EUR 1,070 left", [1070.0]), ("€100 is fine", [100.0]), ("100 euros for 3 months", [100.0]),
    ("1050 EUR a month and EUR360 in loans", [1050.0, 360.0]), ("one euro", []), ("2% a year", []),
    ("EUR 12.50 of fees", [12.5]), ("100 Euro", [100.0]),
])
def test_euro_amounts(text: str, amounts: list[float]) -> None:
    assert A.euro_amounts(text) == amounts


@pytest.mark.parametrize("thought, english", [
    ("I can't spare the money before payday.", True),
    ("No entendo bem o que é isso de 2% ao ano.", False),          # two listed words: entendo, isso
    ("Prefiro manter o dinheiro.", False),                           # prefiro, dinheiro
    ("A poupança parece boa.", False),                               # ç
    ("Não sei.", False),                                             # ã
    ("I have a conta at another bank.", True),                       # one listed word is not enough
    ("Muito bem, pero no.", False),
])
def test_is_english(thought: str, english: bool) -> None:
    assert A.is_english(thought) is english


def test_facts_accept_amounts_from_the_card_moment_or_script_within_5_percent() -> None:
    sources = [CARD, MOMENT, SCRIPT]
    assert A.facts_ok("I have EUR 1070 and could put aside 100 euros.", sources)
    assert A.facts_ok("My EUR 1,100 salary", sources)            # 1100 is within 5% of 1050
    assert not A.facts_ok("My EUR 1,200 salary", sources)        # 14% off every source amount
    assert not A.facts_ok("I owe EUR 5,000 on my car.", sources)
    assert A.facts_ok("No figures at all.", sources)
    assert not A.facts_ok("EUR 100", [])


@pytest.mark.parametrize("answer, stage", [
    ({"understood": False, "deal_breaker": None, "interested": None}, "understanding"),
    ({"understood": True, "deal_breaker": "Liquidity constraint", "interested": None}, "deal-breaker"),
    ({"understood": True, "deal_breaker": "none", "interested": False}, "interest"),
    ({"understood": True, "deal_breaker": "None", "interested": True}, "considering"),
    ({"understood": True, "deal_breaker": None, "interested": True}, "considering"),
    ({"understood": True, "deal_breaker": "  no ", "interested": False}, "interest"),
])
def test_stopped_at(answer: dict, stage: str) -> None:
    assert A.stopped_at(answer) == stage


@pytest.mark.parametrize("answer, valid", [
    (ok("Fine."), True),
    ({"understood": False, "deal_breaker": None, "interested": None, "thought": "Too technical."}, True),
    ({"understood": True, "deal_breaker": "cash flow", "interested": None, "thought": "Not before payday."}, True),
    ({"understood": True, "deal_breaker": "none", "interested": None, "thought": "Hmm."}, False),
    (ok(""), False), (ok("   "), False), (ok(None), False),
    ({"understood": "yes", "deal_breaker": None, "interested": True, "thought": "Sure."}, False),
    ({"deal_breaker": None, "interested": True, "thought": "Sure."}, False),
])
def test_well_formed(answer: dict, valid: bool) -> None:
    assert A.well_formed(answer) is valid


def test_check_reports_the_first_failure_in_order() -> None:
    sources = [CARD, MOMENT, SCRIPT]
    assert A.check(ok("I can put aside 100 euros."), [], sources) is None
    assert A.check(ok(""), ["reason missing"], sources) == "format"
    assert A.check(ok("Não."), ["has_deal_breaker"], sources) == "gate order"
    assert A.check(ok("Não sei, EUR 9,999."), [], sources) == "language"
    assert A.check(ok("I owe EUR 9,999."), [], sources) == "facts"


def test_every_reason_has_a_left_out_line() -> None:
    assert set(A.LEFT_OUT) == {"format", "gate order", "language", "facts", "hand check"}
    assert all(line.startswith("Left out: ") for line in A.LEFT_OUT.values())


def test_the_checks_on_the_recorded_2008_09_answers_find_the_known_problems() -> None:
    """The recorded answers hold known flaws (pilots: about 1% non-English; the run: 49 repaired gate orders)."""
    with gzip.open("reports/e8/decisions_2010_run.jsonl.gz", "rt") as lines:
        rows = [json.loads(line) for line in lines if line.strip()]
    dev = [r for r in rows if r["group"] == "2008-09"]
    assert len(dev) == 6174
    reasons = Counter(A.check(r["answer"], r["chain_violations"], [r["situation"], SCRIPT]) for r in dev)
    assert reasons["gate order"] == 49
    assert reasons["language"] > 0
    assert reasons[None] > 0.8 * len(dev)
