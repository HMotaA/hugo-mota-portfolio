"""B-057: chapter 3's data, persona.json (M5 plan, sections 4-5)."""

import json

import pandas as pd
import pytest

from spike.src.persona import answer as A
from spike.src.persona import select as S
from spike.src.persona import themes as TH
from spike.src.site_export import persona as P
from spike.tests.test_site_contract import validator

CARD_1779 = """You are a real bank customer in Portugal. You are 56 years old, married, working as blue-collar, with 6 years of school.
Your money: about EUR 1440 a month from a monthly salary, paid around day 26. You have savings of about 1.2 months of expenses. You have no credit card. You paid no bill late in the last 12 months. The bank has no record of your credit history. Bank jargon often confuses you; you prefer things explained simply. You're careful with money and rarely commit to new products without a strong reason. In earlier campaigns the bank had never contacted you.
Your habits with the bank (from its records): you log into the app about 6 times a month. Of the bank's last 32 messages, by channel: app: opened 3 of 7, call: opened 1 of 8, email: opened 6 of 10, sms: opened 5 of 7. You accepted 2 offer(s) in total. Of messages you opened, you accepted 2 of 9 plain-language ones and 0 of 6 full of financial jargon.
Recent contacts with the bank, as its staff noted them: Asked branch to confirm a call was really from the bank.
Answer as this person would, honestly, in this exact moment. What is known about people like you, as general tendencies (use only what fits your own facts): most people think in monthly budgets and leave savings in their current account out of habit; being short of money before payday is common mainly for people paying loans, on a low income, unemployed or in manual jobs; people paying loans look at the monthly payment more than the interest rate; older and less-educated people tend to be more careful with banks and wary of scams.
Don't invent facts about yourself that aren't here (children, partner's job, other income, other debts). If something isn't stated, don't use it."""


@pytest.fixture(scope="module")
def inputs() -> tuple:
    return P.load_inputs()


@pytest.fixture(scope="module")
def doc(inputs: tuple) -> dict:
    return P.to_site(*inputs)


def test_split_card_keeps_every_sentence_in_order_with_its_source() -> None:
    parts = P.split_card(CARD_1779)
    assert " ".join(p["text"] for p in parts) == " ".join(CARD_1779.split())
    sources = [p["source"] for p in parts]
    assert sources[:2] == ["real", "real"]                                    # who they are
    assert [p["source"] for p in parts if p["text"].startswith("The bank has no record")] == ["real"]
    assert [p["source"] for p in parts if p["text"].startswith("In earlier campaigns")] == ["real"]
    assert [p["source"] for p in parts if p["text"].startswith("Your money:")] == ["synthetic"]
    assert [p["source"] for p in parts if p["text"].startswith("Recent contacts")] == ["synthetic"]
    assert [p["source"] for p in parts if p["text"].startswith("What is known")] == ["research"]
    assert sources[-2:] == ["instruction", "instruction"]


@pytest.mark.parametrize("sentence, source", [
    ("You are 98 years old, retired.", "real"), ("You have almost no savings.", "synthetic"),
    ("You have a credit card that you pay off.", "synthetic"), ("You carry a credit-card balance.", "synthetic"),
    ("You are comfortable with financial terms.", "synthetic"), ("You understand everyday money matters.", "synthetic"),
    ("You tend to say yes quickly.", "synthetic"), ("You're open to new financial products.", "synthetic"),
    ("You consider offers on their merits.", "synthetic"), ("You're very wary of new products.", "synthetic"),
    ("You accepted 0 offer(s) in total.", "synthetic"), ("Your loan payments take about EUR 360.", "synthetic"),
    ("If something isn't stated, don't use it.", "instruction"),
])
def test_card_source(sentence: str, source: str) -> None:
    assert P.card_source(sentence) == source


def test_card_source_refuses_a_sentence_no_rule_covers() -> None:
    with pytest.raises(ValueError):
        P.card_source("You secretly distrust banks.")


def test_every_2008_09_card_is_covered_by_the_rules(inputs: tuple) -> None:
    cards = inputs[2]
    assert len(cards) == 2058
    for card in cards.values():
        assert P.split_card(card)


@pytest.mark.parametrize("value, expected", [("yes", True), ("no", False), ("unknown", None)])
def test_yes_no(value: str, expected: bool | None) -> None:
    assert P.yes_no(value) is expected


def test_real_fields_in_words() -> None:
    row = pd.Series({"age": 41, "job": "admin.", "marital": "married", "education": "basic.9y", "housing": "yes",
                     "loan": "unknown", "poutcome": "success"})
    assert P.real_fields(row) == {"age": 41, "job": "admin", "marital": "married", "education": "9 years of school",
                                  "housing_loan": True, "personal_loan": None, "earlier_campaigns": "said yes last time"}


def test_forbidden_keys_finds_nested_hidden_fields() -> None:
    node = {"types": [{"customers": [{"customer_id": 1, "trust": 0.2, "answers": [{"truth": {}}]}]}], "group": "2010"}
    assert sorted(P.forbidden_keys(node)) == ["/group", "/types/0/customers/0/answers/0/truth",
                                              "/types/0/customers/0/trust"]
    assert P.forbidden_keys({"thought": "I trust the bank"}) == []


def test_the_document_is_schema_valid_and_holds_no_forbidden_key(doc: dict) -> None:
    validator("persona").validate(doc)
    assert P.forbidden_keys(doc) == []


def test_the_shown_customers_are_the_selection_in_order(doc: dict) -> None:
    selection = S.load_selection()
    for t in doc["types"]:
        assert [c["customer_id"] for c in t["customers"]] == selection[t["type_id"]]
    assert [t["type_id"] for t in doc["types"]] == list(range(1, 11))


def test_each_customer_has_three_moments_and_the_recorded_answers(doc: dict, inputs: tuple) -> None:
    decisions = {(d["customer"], d["moment"]): d for d in inputs[1]}
    for t in doc["types"]:
        for c in t["customers"]:
            assert len(c["answers"]) == 3
            for moment, a in enumerate(c["answers"]):
                d = decisions[(c["customer_id"], moment)]
                assert a["moment"] == d["situation"]
                assert a["stopped_at"] == A.stopped_at(d["answer"])
                if a["left_out"] is None:
                    assert a["thought"] == d["answer"]["thought"]
                else:
                    assert a["thought"] is None and a["left_out"] in A.LEFT_OUT


def test_a_hand_check_exclusion_leaves_the_answer_out(inputs: tuple) -> None:
    selection, decisions, cards, estimates, raw, _, sha, *rest = inputs
    first = selection[1][0]
    doc = P.to_site(selection, decisions, cards, estimates, raw, {(first, 1)}, sha, *rest)
    answer = doc["types"][0]["customers"][0]["answers"][1]
    if answer["left_out"] in (None, "hand check"):
        assert answer == {**answer, "thought": None, "left_out": "hand check"}
    assert doc["checks"]["hand_left_out"] == 1


def test_check_totals_cover_every_2008_09_answer(doc: dict) -> None:
    checks = doc["checks"]
    assert checks["answers"] == 6174
    assert checks["passed"] + sum(checks["left_out"].values()) == 6174
    assert checks["left_out"]["gate order"] == 49
    assert checks["shown"] == 120
    reason = checks["example"]["reason"]
    assert checks["left_out"][reason] == max(checks["left_out"].values())


def test_the_recording_matches_the_hash_frozen_before_2010(doc: dict) -> None:
    rec = doc["recording"]
    assert rec["sha256"].startswith("34d9d564") and rec["sha256"].endswith("b2b83")   # reports/e8/README.md
    assert (rec["model"], rec["card"], rec["recorded"]) == ("Qwen3.6-27B", "card v6 + R1 line", "2026-12-02")
    assert doc["script"] == P.SCRIPT and "100 euros for 3 months" in P.SCRIPT and "2% a year" in P.SCRIPT


def test_no_2010_customer_is_shown(doc: dict) -> None:
    sealed = set(pd.read_csv(P.REPO / "reports" / "e8" / "predictions_2010.csv", usecols=["customer_id"])["customer_id"])
    shown = {c["customer_id"] for t in doc["types"] for c in t["customers"]}
    assert len(shown) == 40 and not shown & sealed


def test_the_committed_file_is_fresh(doc: dict) -> None:
    assert P.OUT.read_text() == json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n"


def test_the_page_words_match_the_checks_and_stages() -> None:
    """The judge's copy in story.json names every left-out reason in the export's words, and every stage."""
    words = json.loads((P.REPO / "site" / "src" / "content" / "story.json").read_text())["persona"]
    assert words["left_out"] == A.LEFT_OUT
    assert set(words["stopped"]) == {"understanding", "deal-breaker", "interest", "considering"}
    assert set(words["sources"]) == {"real", "synthetic", "research", "instruction"}
    assert "not their words" in words["persona"] and "{id}" in words["persona"]
    assert "don't predict" in words["honest"] and "chapter 6" in words["honest"]


# B-069 (M5b plan, sections 4-5): the same call, one change at a time, and why the personas refuse.

CALL_TEXTS = {
    "same": P.SCRIPT,
    "jargon": ("Phone call from your bank, the agent says: 'Hello, I'm calling about a term deposit: minimum "
               "subscription 100 euros, 3-month maturity, TANB 2% gross, no commissions, capital reimbursed at "
               "maturity. Would that interest you?'"),
    "12-months": P.SCRIPT.replace("for 3 months", "for 12 months"),
    "3-percent": P.SCRIPT.replace("it earns 2% a year", "it earns 3% a year"),
}


def test_the_four_calls_are_the_plan_s_appendix_a(doc: dict) -> None:
    assert P.CALL_IDS == ("same", "jargon", "12-months", "3-percent")
    assert doc["calls"]["texts"] == CALL_TEXTS


def test_every_shown_customer_has_three_answers_per_call(doc: dict, inputs: tuple) -> None:
    calls = {(r["call"], r["customer"], r["moment"]): r for r in inputs[7]}
    assert len(calls) == 480
    for t in doc["types"]:
        for c in t["customers"]:
            assert list(c["calls"]) == list(P.CALL_IDS)
            for call, answers in c["calls"].items():
                assert len(answers) == 3
                for moment, a in enumerate(answers):
                    r = calls[(call, c["customer_id"], moment)]
                    assert a["stopped_at"] == A.stopped_at(r["answer"])
                    if a["left_out"] is None:
                        assert a["thought"] == r["answer"]["thought"]
                    else:
                        assert a["thought"] is None and a["left_out"] in A.LEFT_OUT


def test_the_calls_hand_check_is_applied(doc: dict, inputs: tuple) -> None:
    hand = inputs[10]
    assert len(hand) == 78 and ("12-months", 2619, 2) in hand
    by_id = {c["customer_id"]: c for t in doc["types"] for c in t["customers"]}
    assert by_id[2619]["calls"]["12-months"][2] == {**by_id[2619]["calls"]["12-months"][2], "thought": None,
                                                      "left_out": "hand check"}
    left = sum(a["left_out"] is not None for c in by_id.values() for answers in c["calls"].values() for a in answers)
    assert left >= 78


def test_refusals_per_type_cover_every_recorded_customer_of_the_type(doc: dict, inputs: tuple) -> None:
    themes = [r for r in inputs[8] if r["source"] == "example"]
    assert sum(t["refusals"]["total"] for t in doc["types"]) == len(themes)
    for t in doc["types"]:
        r = t["refusals"]
        assert r["total"] > 0 and len(r["top"]) == 3
        assert abs(sum(r["families"].values()) - 1) < 1e-3
        assert all(x["lever"] == TH.LEVERS[x["theme"]] for x in r["top"])


def test_call_refusals_compare_the_shown_customers_only(doc: dict, inputs: tuple) -> None:
    shown = {c["customer_id"] for t in doc["types"] for c in t["customers"]}
    refusals = doc["calls"]["refusals"]
    assert list(refusals) == ["example", *P.CALL_IDS]
    for call, summary in refusals.items():
        expected = [r for r in inputs[8] if r["source"] == call and r["customer"] in shown]
        assert summary["total"] == len(expected)
