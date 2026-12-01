"""Rejection map: why do personas refuse, by whom and for which offer, and what lever would answer it?

Pools every refusal (didn't understand, a deal-breaker, or not interested) from pilots v4-v7 and R1. The AI sorts each
persona's own words into a fixed set of themes (10 reasons per call); the judge hand-checks a random sample.
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
SCRATCH = HERE.parent
sys.path.insert(0, str(SCRATCH / "pilot2"))
import ai_gates_pilot as P  # noqa: E402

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
SCHEMA = {"type": "json_schema", "json_schema": {"name": "themes", "schema": {
    "type": "object", "additionalProperties": False,
    "properties": {"themes": {"type": "array", "items": {"type": "string", "enum": list(THEMES)}}},
    "required": ["themes"]}}}
SYSTEM = ("You classify why bank customers refused an offer. For each numbered reason, return the single best theme. "
          "Themes:\n" + "\n".join(f"- {k}: {v}" for k, v in THEMES.items())
          + "\nReturn JSON {\"themes\": [...]} with exactly one theme per reason, in order.")


def days_since_pay(situation: str) -> float:
    """Days since the last pay, read from the moment's text (NaN for irregular earners)."""
    m = re.search(r"It is (\d+) days since your last pay", situation)
    return float(m.group(1)) if m else float("nan")


def collect() -> pd.DataFrame:
    """Every refusal with its context, from the pilots' answer files."""
    sources = {"v4": SCRATCH / "pilot4/results.jsonl", "v5": SCRATCH / "pilot5/results.jsonl",
               "v6": SCRATCH / "pilot6/results.jsonl", "v7a": SCRATCH / "pilot7/results.jsonl",
               "r1": SCRATCH / "r1_memory/results.jsonl"}
    rows = []
    for name, path in sources.items():
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            r = json.loads(line)
            a, raw = r["answer"], r["raw"]
            if a["understood"] is not True:
                stage = "not_understood"
            elif a["deal_breaker"] not in (None, "none"):
                stage = "deal_breaker"
            elif not a.get("interested"):
                stage = "not_interested"
            else:
                continue
            rows.append({"pilot": name, "customer": r["customer"], "offer": r["offer"], "stage": stage,
                         "reason": a["deal_breaker"] if stage == "deal_breaker" else "", "thought": raw["thought"],
                         "tier": r.get("tier"), "why_short": r.get("why_short"), "two_debts": r.get("two_loans"),
                         "contact": r.get("contact"), "condition": r.get("condition"),
                         "days_since_pay": days_since_pay(r.get("situation", ""))})
    return pd.DataFrame(rows)


def classify(df: pd.DataFrame, batch: int = 10) -> list[str]:
    P.SCHEMA = SCHEMA
    out: list[str] = []
    for i in range(0, len(df), batch):
        chunk = df.iloc[i:i + batch]
        user = "\n".join(f"{j + 1}. [{r.stage}] reason: {r.reason or '-'} | thought: {r.thought}"
                         for j, r in enumerate(chunk.itertuples()))
        ans, _ = P.ask(SYSTEM, user, 20251208 + i)
        themes = ans["themes"]
        if len(themes) != len(chunk):                       # retry one by one if the batch came back misaligned
            themes = [P.ask(SYSTEM, f"1. [{r.stage}] reason: {r.reason or '-'} | thought: {r.thought}", 20251208 + i + j)[0]["themes"][0]
                      for j, r in enumerate(chunk.itertuples())]
        out += themes
        print(f"{min(i + batch, len(df))}/{len(df)}", flush=True)
    return out


def main() -> None:
    df = collect()
    df["theme"] = classify(df)
    df.to_csv(HERE / "rejections.csv", index=False)
    df.sample(min(40, len(df)), random_state=0)[["stage", "reason", "thought", "theme"]].to_csv(HERE / "check_sample.csv",
                                                                                                 index=False)
    print(df.theme.value_counts().to_string())


if __name__ == "__main__":
    main()
