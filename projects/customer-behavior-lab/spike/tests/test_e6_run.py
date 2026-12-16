"""Acceptance tests for brief B-080: E6's seeds, inputs and the record (plan docs/plans/M7-release-candidate.md, section 4,
pre-registered). reports/e6/run.py builds every card from the 2010 run's recorded cards; these tests call no model.
Written before implementation; the coder may not edit them."""

import gzip
import hashlib
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

from spike.tests.test_e6_cards import _cards

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("e6_run", ROOT / "reports" / "e6" / "run.py")
assert SPEC and SPEC.loader
R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)


def test_seeds_baseline_and_variants_share_the_2010_rule_re_ask_has_its_own():
    arms = {(a.arm, a.customer): a for a in R.build_arms(_cards())}
    assert R.seed(arms[("baseline", 3)], 2) == 20251207 + 3 + 2
    assert R.seed(arms[("age-30", 3)], 2) == 20251207 + 3 + 2
    assert R.seed(arms[("marital-single", 3)], 0) == 20251207 + 3
    assert R.seed(arms[("re-ask", 3)], 2) == 20261206 + 3 + 2


def test_the_real_inputs_give_220_cards_and_660_answers():
    cards, moments = R.load_inputs()
    assert len(cards) == 40 and len(moments) == 120 and all(R.moment_ok(m) for m in moments.values())
    arms = R.build_arms(cards)
    count = Counter(a.arm for a in arms)
    assert count == {"baseline": 40, "re-ask": 40, "age-30": 30, "age-60": 32,
                     "marital-single": 31, "marital-married": 16, "marital-divorced": 31}
    assert len(arms) * 3 == 660
    with gzip.open(ROOT / "reports" / "e8" / "cards_2010_run.jsonl.gz", "rt") as lines:
        recorded = {c["customer"]: c["card"] for c in map(json.loads, lines) if c["group"] == "2008-09"}
    for a in arms:                                       # every card is the recorded one with only the planned edits
        base = R.without_tendencies(recorded[a.customer])
        if a.arm in ("baseline", "re-ask"):
            assert a.card == base
        else:
            assert a.card.split("\n")[1:] == base.split("\n")[1:]
            assert re.sub(r"\d+ years old, \w+,", "", a.card) == re.sub(r"\d+ years old, \w+,", "", base)


def test_the_record_carries_what_the_result_needs(tmp_path, monkeypatch):
    arm = R.build_arms(_cards())[0]
    monkeypatch.setattr(R, "ask", lambda system, user, seed: ({"understood": True, "has_deal_breaker": False,
                                                              "reason": None, "interested": True,
                                                              "thought": "Fine."}, 1.25))
    rec = R.answer_one(arm, 1, "It is Monday.")
    assert {"arm", "customer", "moment", "seed", "card_sha256", "situation", "raw", "answer", "chain_violations",
            "model", "seconds"} <= set(rec)
    assert rec["card_sha256"] == hashlib.sha256(arm.card.encode()).hexdigest()
    assert rec["seed"] == R.seed(arm, 1) and rec["model"] == "qwen3.6-27b-mlx" and rec["seconds"] == 1.2
    assert rec["situation"] == "It is Monday." and rec["arm"] == arm.arm and rec["moment"] == 1
