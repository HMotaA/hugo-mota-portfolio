"""Why the personas refuse (M5b plan, section 5): each refusal sorted into one of 12 fixed themes, each theme with the
lever that might answer it (an untested idea) and its family. Lifted from the rejection map
(reports/rejection-map/rejection_map.py, whose imports no longer resolve; its wording is kept word for word) and
aggregate.py's families. The model call is passed in, so the module never touches the network and tests use a fake.
"""

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from .answer import stopped_at

THEMES = {
    "cash_timing": "money is short until payday / right now; timing of the month",
    "cant_afford": "can't afford the amount at all; income too low; no savings",
    "lock_in": "doesn't want money tied up; lock-in or term too long; wants access",
    "minimum_too_high": "the minimum amount is too high",
    "not_understood": "didn't understand the wording, terms or jargon",
    "not_relevant": "the offer doesn't apply to them (e.g. no loans to consolidate)",
    "distrust_scam": "distrusts the bank or the message; fears a scam; wary of calls or links",
    "wrong_channel_moment": "busy, bad moment, wrong channel, doesn't read such messages",
    "contacted_too_often": "annoyed by repeated contact from the bank",
    "low_value": "rate or benefit too small to bother; not worth it",
    "debt_first": "prefers to pay debts first / already has debts to handle",
    "not_interested": "simply not interested, no specific reason",
}
LEVERS = {
    "cash_timing": "send just after payday",
    "cant_afford": "lower the minimum, or target customers with savings",
    "lock_in": "shorter term, easy access, or a visible premium for locking",
    "minimum_too_high": "lower the minimum amount",
    "not_understood": "plain wording; one clear example",
    "not_relevant": "target only customers it applies to",
    "distrust_scam": "known channel, no links, say how to verify it's the bank",
    "wrong_channel_moment": "change the channel or the hour",
    "contacted_too_often": "cap contact frequency; space contacts out",
    "low_value": "higher rate or clearer benefit",
    "debt_first": "offer debt help first (consolidation) before savings",
    "not_interested": "different product or segment",
}
FAMILY = {"cash_timing": "money right now", "lock_in": "money right now", "cant_afford": "money right now",
          "minimum_too_high": "money right now", "not_relevant": "offer doesn't fit", "low_value": "offer doesn't fit",
          "debt_first": "offer doesn't fit", "not_interested": "offer doesn't fit",
          "not_understood": "the message", "distrust_scam": "the message", "wrong_channel_moment": "the message",
          "contacted_too_often": "the message"}
SCHEMA = {"type": "json_schema", "json_schema": {"name": "themes", "schema": {
    "type": "object", "additionalProperties": False,
    "properties": {"themes": {"type": "array", "items": {"type": "string", "enum": list(THEMES)}}},
    "required": ["themes"]}}}
SYSTEM = ("You classify why bank customers refused an offer. For each numbered reason, return the single best theme. "
          "Themes:\n" + "\n".join(f"- {k}: {v}" for k, v in THEMES.items())
          + "\nReturn JSON {\"themes\": [...]} with exactly one theme per reason, in order.")
STAGE = {"understanding": "not_understood", "deal-breaker": "deal_breaker", "interest": "not_interested"}
SEED = 20251208
Ask = Callable[[str, str, int], tuple[dict[str, Any], float]]


def refusal_stage(answer: Mapping[str, Any]) -> str | None:
    """'not_understood', 'deal_breaker' or 'not_interested' for a refusal; None for a persona that would consider it."""
    return STAGE.get(stopped_at(answer))


def prompt_line(n: int, stage: str, answer: Mapping[str, Any]) -> str:
    """One numbered reason, as the rejection map sent it."""
    reason = answer.get("deal_breaker") if stage == "deal_breaker" else None
    return f"{n}. [{stage}] reason: {reason or '-'} | thought: {answer['thought']}"


def classify(refusals: list[tuple[str, Mapping[str, Any]]], ask: Ask, batch: int = 10, start: int = 0) -> list[str]:
    """One theme per (stage, answer), 10 per request; a batch that comes back misaligned is asked one by one. start is
    the list's offset in a longer run, so a run split into parts uses the same seeds as one run."""
    out: list[str] = []
    for i in range(0, len(refusals), batch):
        chunk = refusals[i:i + batch]
        user = "\n".join(prompt_line(j + 1, stage, a) for j, (stage, a) in enumerate(chunk))
        themes = ask(SYSTEM, user, SEED + start + i)[0]["themes"]
        if len(themes) != len(chunk):
            themes = [ask(SYSTEM, prompt_line(1, stage, a), SEED + start + i + j)[0]["themes"][0]
                      for j, (stage, a) in enumerate(chunk)]
        out += themes
    return out


def summary(themes: Iterable[str], top: int = 3) -> dict[str, Any]:
    """A group's refusals: their number, the share of each family, and the top themes with their levers."""
    found = list(themes)
    total = len(found)
    if total == 0:
        return {"total": 0, "families": {}, "top": []}
    counts: dict[str, int] = {}
    for theme in found:
        counts[theme] = counts.get(theme, 0) + 1
    families: dict[str, int] = {}
    for theme, n in counts.items():
        families[FAMILY[theme]] = families.get(FAMILY[theme], 0) + n
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:top]
    return {"total": total,
            "families": {name: round(n / total, 4) for name, n in sorted(families.items(), key=lambda kv: (-kv[1], kv[0]))},
            "top": [{"theme": t, "share": round(n / total, 4), "lever": LEVERS[t]} for t, n in ranked]}
