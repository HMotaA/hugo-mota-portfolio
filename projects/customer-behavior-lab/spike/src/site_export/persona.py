"""Chapter 3's data (M5 plan, sections 4-5): four real 2008-09 customers per type, the card their AI persona was given,
split into sentences badged by source, and the persona's recorded answers to the bank's call in three moments, each
checked (spike.src.persona.answer) and, if it fails, left out with its reason, never replaced.

Inputs, all committed: reports/e8/decisions_2010_run.jsonl.gz and cards_2010_run.jsonl.gz (2008-09 rows only),
generated/forest/oof_predictions.csv.gz, generated/simulator/memberships.csv.gz, the pilots' answer files,
reports/m5/hand_check.json, and the real fields in data/raw/bank-additional-full.csv.
Schema: site/schemas/persona.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.persona
"""

import gzip
import hashlib
import json
import re
import sys
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pandas as pd

from spike.src.persona import answer as A
from spike.src.persona import select as S
from spike.src.persona import themes as TH

REPO = Path(__file__).resolve().parents[3]
CARDS = REPO / "reports" / "e8" / "cards_2010_run.jsonl.gz"
HAND_CHECK = REPO / "reports" / "m5" / "hand_check.json"
CALLS = REPO / "reports" / "m5b" / "calls.jsonl.gz"
THEMES = REPO / "reports" / "m5b" / "themes.jsonl.gz"
CALLS_HAND_CHECK = REPO / "reports" / "m5b" / "hand_check.json"
CALL_IDS = ("same", "jargon", "12-months", "3-percent")
RAW = REPO / "data" / "raw" / "bank-additional-full.csv"
OUT = REPO / "site" / "public" / "data" / "v1" / "persona.json"
CONTRACT = "site-data/v1"
SCRIPT = ("Phone call from your bank, the agent says: 'Hello, I'm calling about a simple savings option: you put "
          "aside from 100 euros for 3 months, it earns 2% a year, no fees, and you get it all back at the end. "
          "Would that interest you?'")
RECORDING = {"model": "Qwen3.6-27B", "card": "card v6 + R1 line", "recorded": "2026-12-02",
             "file": "reports/e8/decisions_2010_run.jsonl.gz"}
RULE = ("Fixed before any answer was read: from the 2008-09 customers whose answers the 2010 run recorded, minus every "
        "customer a pilot used, the type's 40 most typical members; then the four nearest the 12.5th, 37.5th, 62.5th "
        "and 87.5th percentiles of the forest's estimate.")
SOURCES = [
    ("real", ("You are a real bank customer", "The bank has no record", "In earlier campaigns")),
    ("synthetic", ("Your money:", "Your loan payments", "You have savings", "You have almost no", "You have no credit",
                   "You have a credit", "You carry", "You paid", "Your habits with the bank", "Of the bank's last",
                   "Of messages you opened", "You accepted", "Recent contacts with the bank",
                   "You are comfortable with", "You understand everyday", "Bank jargon", "You tend to say",
                   "You're open to", "You consider offers", "You're careful with", "You're very wary")),
    ("research", ("What is known about people like you",)),
    ("instruction", ("Answer as this person would", "Don't invent facts", "If something isn't stated")),
]
_AGE = re.compile(r"^You are \d+ years old")
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
EDUCATION = {"basic.4y": "4 years of school", "basic.6y": "6 years of school", "basic.9y": "9 years of school",
             "high.school": "high school", "professional.course": "professional course",
             "university.degree": "university degree", "illiterate": "no schooling", "unknown": "unknown"}
EARLIER = {"nonexistent": "never contacted before", "failure": "said no last time", "success": "said yes last time"}
FORBIDDEN_KEYS = frozenset({"p_accept", "truth", "group", "raw", "chain_violations", "digital", "literacy",
                            "liquidity_need", "trust", "active_hours", "caution", "caution_tier", "caution_visible",
                            "caution_tier_visible", "why_short", "income_eur", "buffer_months", "debt_to_income"})


def card_source(sentence: str) -> str:
    """The source of one card sentence. Raises ValueError for a sentence no rule covers."""
    if _AGE.match(sentence):
        return "real"
    for source, openings in SOURCES:
        if sentence.startswith(openings):
            return source
    raise ValueError(f"no source rule for card sentence: {sentence[:60]!r}")


def split_card(card: str) -> list[dict[str, str]]:
    """The card as its sentences, in order, each with its source."""
    sentences = [s.strip() for line in card.splitlines() for s in _SENTENCE.split(line) if s.strip()]
    return [{"text": s, "source": card_source(s)} for s in sentences]


def yes_no(value: str) -> bool | None:
    """'yes' -> True, 'no' -> False, anything else (unknown) -> None."""
    return {"yes": True, "no": False}.get(value)


def real_fields(row: pd.Series) -> dict[str, Any]:
    """The customer's bank facts, in words."""
    return {"age": int(row["age"]), "job": str(row["job"]).rstrip("."), "marital": str(row["marital"]),
            "education": EDUCATION[str(row["education"])], "housing_loan": yes_no(str(row["housing"])),
            "personal_loan": yes_no(str(row["loan"])), "earlier_campaigns": EARLIER[str(row["poutcome"])]}


def read_jsonl_gz(path: Path) -> list[dict[str, Any]]:
    """Every row of a gzipped JSON-lines file."""
    with gzip.open(path, "rt") as lines:
        return [json.loads(line) for line in lines if line.strip()]


def content_sha256(path: Path) -> str:
    """The SHA-256 of a gzipped file's decompressed bytes: the hash frozen before 2010 was opened (reports/e8)."""
    return hashlib.sha256(gzip.decompress(path.read_bytes())).hexdigest()


def automated_checks(decisions: Iterable[dict[str, Any]], cards: dict[int, str]) -> dict[int, dict[int, str | None]]:
    """customer -> moment -> the first failing check (or None), with the card, moment and script as fact sources."""
    out: dict[int, dict[int, str | None]] = {}
    for d in decisions:
        sources = [cards[d["customer"]], d["situation"], SCRIPT]
        out.setdefault(d["customer"], {})[d["moment"]] = A.check(d["answer"], d["chain_violations"], sources)
    return out


def check_totals(results: dict[int, dict[int, str | None]], decisions: list[dict[str, Any]],
                 shown: set[int], hand: set[tuple[int, int]]) -> dict[str, Any]:
    """Chapter 7's totals and one left-out example (the most common reason's first case)."""
    reasons = Counter(r for moments in results.values() for r in moments.values())
    counted = {key: reasons.get(key, 0) for key in ("format", "gate order", "language", "facts")}
    common = max(counted, key=lambda k: (counted[k], k))
    first = min((d for d in decisions if results[d["customer"]][d["moment"]] == common),
                key=lambda d: (d["customer"], d["moment"]))
    return {"answers": len(decisions), "passed": reasons.get(None, 0), "left_out": counted,
            "shown": 3 * len(shown), "hand_left_out": len(hand),
            "example": {"reason": common, "thought": first["answer"]["thought"]}}


def forbidden_keys(node: Any, path: str = "") -> list[str]:
    """Paths of every key in node that names a hidden trait, the answer key or a raw model field."""
    found: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key in FORBIDDEN_KEYS:
                found.append(f"{path}/{key}")
            found += forbidden_keys(value, f"{path}/{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            found += forbidden_keys(value, f"{path}/{i}")
    return found


def call_answers(calls: list[dict[str, Any]], cards: dict[int, str],
                 hand: set[tuple[str, int, int]]) -> dict[tuple[str, int], list[dict[str, Any]]]:
    """(call, customer) -> the three checked answers, in moment order; a failing one is left out with its reason."""
    out: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for r in sorted(calls, key=lambda r: (r["call"], r["customer"], r["moment"])):
        reason = A.check(r["answer"], r["chain_violations"], [cards[r["customer"]], r["situation"], r["text"]])
        reason = reason or ("hand check" if (r["call"], r["customer"], r["moment"]) in hand else None)
        out.setdefault((r["call"], r["customer"]), []).append(
            {"stopped_at": A.stopped_at(r["answer"]), "thought": None if reason else r["answer"]["thought"], "left_out": reason})
    return out


def refusal_summaries(theme_rows: list[dict[str, Any]], main_type: dict[int, int],
                      shown: set[int]) -> tuple[dict[int, Any], dict[str, Any]]:
    """Per type (1-10), the example call's refusals by theme over every recorded customer of the type; per call
    (the example included), the refusals of the shown customers only, so the calls compare like for like."""
    by_type: dict[int, list[str]] = {t: [] for t in range(1, 11)}
    by_call: dict[str, list[str]] = {c: [] for c in ("example", *CALL_IDS)}
    for r in theme_rows:
        if r["source"] == "example":
            by_type[main_type[r["customer"]]].append(r["theme"])
        if r["customer"] in shown:
            by_call[r["source"]].append(r["theme"])
    return ({t: TH.summary(v) for t, v in by_type.items()}, {c: TH.summary(v) for c, v in by_call.items()})


def to_site(selection: dict[int, list[int]], decisions: list[dict[str, Any]], cards: dict[int, str],
            estimates: pd.Series, raw: pd.DataFrame, hand: set[tuple[int, int]], sha256: str,
            calls: list[dict[str, Any]], theme_rows: list[dict[str, Any]], main_type: dict[int, int],
            calls_hand: set[tuple[str, int, int]]) -> dict[str, Any]:
    """The site-data/v1 persona document. decisions and cards hold 2008-09 rows only."""
    results = automated_checks(decisions, cards)
    by_customer: dict[int, list[dict[str, Any]]] = {}
    for d in sorted(decisions, key=lambda d: (d["customer"], d["moment"])):
        by_customer.setdefault(d["customer"], []).append(d)
    shown = {c for four in selection.values() for c in four}
    by_call = call_answers(calls, cards, calls_hand)
    type_refusals, call_refusals = refusal_summaries(theme_rows, main_type, shown)
    types_list = []
    for type_id in range(1, 11):
        customers = []
        for cid in selection[type_id]:
            answers = []
            for d in by_customer[cid]:
                reason = results[cid][d["moment"]] or ("hand check" if (cid, d["moment"]) in hand else None)
                answers.append({"moment": d["situation"], "stopped_at": A.stopped_at(d["answer"]),
                                "thought": None if reason else d["answer"]["thought"], "left_out": reason})
            customers.append({"customer_id": cid, **real_fields(raw.loc[cid]), "estimate": round(float(estimates[cid]), 4),
                              "card": split_card(cards[cid]), "answers": answers,
                              "calls": {c: by_call[(c, cid)] for c in CALL_IDS}})
        types_list.append({"type_id": type_id, "customers": customers, "refusals": type_refusals[type_id]})
    return {"contract": CONTRACT, "recording": {**RECORDING, "sha256": sha256, "rule": RULE}, "script": SCRIPT,
            "checks": check_totals(results, decisions, shown, hand), "types": types_list,
            "calls": {"texts": {c: next(r["text"] for r in calls if r["call"] == c) for c in CALL_IDS},
                      "refusals": call_refusals}}


def load_inputs() -> tuple[dict[int, list[int]], list[dict[str, Any]], dict[int, str], pd.Series, pd.DataFrame,
                           set[tuple[int, int]], str, list[dict[str, Any]], list[dict[str, Any]], dict[int, int],
                           set[tuple[str, int, int]]]:
    """Everything to_site needs, from the committed files; only 2008-09 rows are kept."""
    decisions = [d for d in read_jsonl_gz(S.DECISIONS) if d["group"] == S.GROUP]
    cards = {int(c["customer"]): c["card"] for c in read_jsonl_gz(CARDS) if c["group"] == S.GROUP}
    estimates = pd.read_csv(S.ESTIMATES).set_index("customer_id")["p_yes"]
    raw = pd.read_csv(RAW, sep=";", usecols=["age", "job", "marital", "education", "housing", "loan", "poutcome"])
    hand = {(int(x["customer"]), int(x["moment"])) for x in json.loads(HAND_CHECK.read_text())["left_out"]}
    memberships = pd.read_csv(S.MEMBERSHIPS)
    weights = memberships.filter(like="type_").to_numpy()
    main_type = dict(zip(memberships["customer_id"].astype(int), (weights.argmax(axis=1) + 1).tolist(), strict=True))
    calls_hand = {(x["call"], int(x["customer"]), int(x["moment"]))
                  for x in json.loads(CALLS_HAND_CHECK.read_text())["left_out"]}
    return (S.load_selection(), decisions, cards, estimates, raw, hand, content_sha256(S.DECISIONS),
            read_jsonl_gz(CALLS), read_jsonl_gz(THEMES), main_type, calls_hand)


def main(argv: list[str]) -> int:
    """Write site/public/data/v1/persona.json (compact JSON, one trailing newline)."""
    doc = to_site(*load_inputs())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
