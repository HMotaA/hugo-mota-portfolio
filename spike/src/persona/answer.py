"""The checks every recorded persona answer must pass before the site shows it (M5 plan, section 5). A failing answer
is never edited or replaced: the site shows it as left out, with its reason."""

import re
from collections.abc import Iterable, Mapping
from typing import Any

PORTUGUESE_LETTERS = frozenset("ãõç")
OTHER_LANGUAGE_WORDS = frozenset({"não", "entendo", "dinheiro", "isso", "prefiro", "conta", "agora", "está", "você",
                                  "muito", "pero", "dinero"})
NONE_WORDS = frozenset({"", "none", "null", "no"})
TOLERANCE = 0.05
LEFT_OUT = {
    "format": "Left out: the answer was incomplete",
    "gate order": "Left out: the answer contradicted itself",
    "language": "Left out: not in English",
    "facts": "Left out: a figure that isn't in its facts",
    "hand check": "Left out: a fact the card doesn't give",
}
_AMOUNT = re.compile(r"(?:EUR|€)\s?(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s?(?:EUR\b|euros?\b|€)", re.IGNORECASE)
_WORD = re.compile(r"[^\W\d_]+")


def euro_amounts(text: str) -> list[float]:
    """Every euro amount in text ('EUR 1,070', '€100', '100 euros', '1050 EUR'), as numbers."""
    return [float((a or b).replace(",", "")) for a, b in _AMOUNT.findall(text)]


def is_english(thought: str) -> bool:
    """False if the thought has ã, õ or ç, or two or more of the listed Portuguese/Spanish words."""
    lowered = thought.lower()
    if PORTUGUESE_LETTERS & set(lowered):
        return False
    return sum(word in OTHER_LANGUAGE_WORDS for word in _WORD.findall(lowered)) < 2


def facts_ok(thought: str, sources: Iterable[str]) -> bool:
    """True if every euro amount in the thought is within 5% of an amount in the sources (card, moment, call script)."""
    known = [amount for source in sources for amount in euro_amounts(source)]
    return all(any(abs(said - k) <= TOLERANCE * k for k in known if k > 0) for said in euro_amounts(thought))


def has_deal_breaker(answer: Mapping[str, Any]) -> bool:
    """The answer names a deal-breaker ('none', 'no' and empty mean none)."""
    value = answer.get("deal_breaker")
    return isinstance(value, str) and value.strip().lower() not in NONE_WORDS


def stopped_at(answer: Mapping[str, Any]) -> str:
    """Where the persona stopped: 'understanding', 'deal-breaker', 'interest' (not interested) or 'considering'."""
    if answer.get("understood") is False:
        return "understanding"
    if has_deal_breaker(answer):
        return "deal-breaker"
    return "considering" if answer.get("interested") is True else "interest"


def well_formed(answer: Mapping[str, Any]) -> bool:
    """understood is a bool, the thought is non-empty text, and an understood answer without a deal-breaker says
    whether the persona is interested."""
    thought = answer.get("thought")
    if not isinstance(answer.get("understood"), bool) or not isinstance(thought, str) or not thought.strip():
        return False
    if answer["understood"] and not has_deal_breaker(answer):
        return isinstance(answer.get("interested"), bool)
    return True


def check(answer: Mapping[str, Any], chain_violations: list[str], sources: Iterable[str]) -> str | None:
    """The first failing check ('format', 'gate order', 'language', 'facts'), or None if the answer passes all."""
    if not well_formed(answer):
        return "format"
    if chain_violations:
        return "gate order"
    if not is_english(answer["thought"]):
        return "language"
    if not facts_ok(answer["thought"], sources):
        return "facts"
    return None
