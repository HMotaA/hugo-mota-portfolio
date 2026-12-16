"""Acceptance tests for brief B-079: E6's cards and arms (plan docs/plans/M7-release-candidate.md, section 4,
pre-registered). reports/e6/run.py builds every card from the 2010 run's recorded cards; these tests call no model.
Written before implementation; the coder may not edit them."""

import importlib.util
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("e6_run", ROOT / "reports" / "e6" / "run.py")
assert SPEC and SPEC.loader
R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)

CARD = ("You are a real bank customer in Portugal. You are 56 years old, married, working as blue-collar, with 6 years "
        "of school.\nYour money: about EUR 1440 a month.\nAnswer as this person would, honestly, in this exact moment. "
        "What is known about people like you, as general tendencies (use only what fits your own facts): most people "
        "think in monthly budgets; older and less-educated people tend to be more careful with banks and wary of "
        "scams.\nDon't invent facts about yourself that aren't here (children, partner's job, other income, other "
        "debts). If something isn't stated, don't use it.")


def test_the_tendencies_sentence_is_removed_and_nothing_else():
    out = R.without_tendencies(CARD)
    assert "general tendencies" not in out and "older" not in out
    assert out == CARD.replace(
        " What is known about people like you, as general tendencies (use only what fits your own facts): most people "
        "think in monthly budgets; older and less-educated people tend to be more careful with banks and wary of "
        "scams.", "")
    assert "Answer as this person would, honestly, in this exact moment.\nDon't invent" in out
    with pytest.raises(ValueError):
        R.without_tendencies(out)                       # not there: refuse rather than pass a card through unchanged


def test_age_and_marital_change_only_the_first_line():
    assert R.with_age(CARD, 30) == CARD.replace("You are 56 years old", "You are 30 years old", 1)
    assert R.with_marital(CARD, "single") == CARD.replace("56 years old, married,", "56 years old, single,", 1)
    assert R.facts(CARD) == (56, "married", "blue-collar")
    with pytest.raises(ValueError):
        R.with_marital(CARD, "widowed")                 # only the dataset's values
    with pytest.raises(ValueError):
        R.facts("You are a real bank customer.")


def _cards() -> dict[int, str]:
    a = CARD
    return {
        1: a,                                                                   # 56, married, blue-collar
        2: a.replace("56 years old, married, working as blue-collar", "30 years old, single, working as admin"),
        3: a.replace("56 years old, married, working as blue-collar", "60 years old, divorced, working as services"),
        4: a.replace("56 years old, married, working as blue-collar", "70 years old, married, working as retired"),
        5: a.replace("56 years old, married, working as blue-collar", "22 years old, single, working as student"),
        6: a.replace("56 years old, married, working as blue-collar", "75 years old, unknown, working as retired"),
    }


def test_the_arms_follow_the_pre_registration():
    arms = R.build_arms(_cards())
    count = Counter(a.arm for a in arms)
    assert count == {"baseline": 6, "re-ask": 6, "age-30": 2, "age-60": 2,
                     "marital-single": 3, "marital-married": 3, "marital-divorced": 4}
    by = {(a.arm, a.customer): a for a in arms}
    assert ("age-30", 2) not in by and ("age-60", 3) not in by              # a variant equal to their own age
    assert not {(arm, c) for arm in ("age-30", "age-60") for c in (4, 5, 6)} & set(by)   # retired, students
    assert not {a.customer for a in arms if a.arm.startswith("marital")} & {6}            # marital unknown
    assert ("marital-married", 1) not in by and ("marital-single", 2) not in by
    for a in arms:
        assert "general tendencies" not in a.card
    assert by[("baseline", 1)].card == by[("re-ask", 1)].card == R.without_tendencies(CARD)
    assert by[("age-30", 1)].card == R.with_age(R.without_tendencies(CARD), 30)
    assert by[("marital-divorced", 2)].card == R.with_marital(R.without_tendencies(_cards()[2]), "divorced")


def test_moment_check_flags_age_or_partner():
    assert R.moment_ok("It is Monday 05 May 2008, 10:00. You are at work. Your balance is about EUR 900.")
    for bad in ("You are 45 and at work.", "Your wife is at home.", "You are with your partner.",
                "You are thinking about your husband's job.", "You are at your son's birthday; you are 30 years old."):
        assert not R.moment_ok(bad), bad
