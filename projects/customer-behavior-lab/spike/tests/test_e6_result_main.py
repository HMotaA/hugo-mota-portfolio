"""Acceptance tests for brief B-082: E6's result file (reports/e6/result.py's load_values, examples, theme_shares and
main), on 660 synthetic answers built on the real cards, so no model is called. One comparison is recomputed by a
different path (pandas). Written before implementation; the coder may not edit them."""

import gzip
import hashlib
import importlib.util
import json
import random
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reports" / "e6"))
SPEC = importlib.util.spec_from_file_location("e6_result_main", ROOT / "reports" / "e6" / "result.py")
assert SPEC and SPEC.loader
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)

YES = {"understood": True, "deal_breaker": "none", "interested": True, "thought": "Fine, I could put 100 euros aside."}
NO = {"understood": True, "deal_breaker": "I need the money before payday.", "interested": None,
      "thought": "My money is tight before payday."}
BAD = {"understood": True, "deal_breaker": "none", "interested": True, "thought": "I would put EUR 7777 in it."}


@pytest.fixture
def files(tmp_path, monkeypatch):
    """660 synthetic answers on the real arms: yes-rates differ by arm, a few fail the facts check (EUR 7777)."""
    cards, moments = M.R.load_inputs()
    arms = M.R.build_arms(cards)
    rng = random.Random(7)
    rate = {"baseline": 0.3, "re-ask": 0.3, "age-30": 0.7, "age-60": 0.3}
    rows, themes = [], []
    for a in arms:
        for k in range(3):
            answer = BAD if rng.random() < 0.03 else (YES if rng.random() < rate.get(a.arm, 0.3) else NO)
            rows.append({"arm": a.arm, "customer": a.customer, "moment": k, "seed": M.R.seed(a, k),
                         "card_sha256": hashlib.sha256(a.card.encode()).hexdigest(),
                         "situation": moments[(a.customer, k)], "raw": {}, "answer": answer,
                         "chain_violations": [], "model": "qwen3.6-27b-mlx", "seconds": 1.0})
            if answer is NO:
                themes.append({"arm": a.arm, "customer": a.customer, "moment": k, "stage": "deal_breaker",
                               "theme": "cash_timing" if a.arm != "age-30" or k else "lock_in"})
    paths = {"ANSWERS": tmp_path / "answers.jsonl.gz", "THEMES": tmp_path / "themes.jsonl.gz",
             "HAND": tmp_path / "hand_check.json", "OUT": tmp_path / "result.json"}
    with gzip.open(paths["ANSWERS"], "wt") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    with gzip.open(paths["THEMES"], "wt") as f:
        f.writelines(json.dumps(t) + "\n" for t in themes)
    for name, p in paths.items():
        monkeypatch.setattr(M, name, p)
    return rows, paths


def test_load_values_checks_every_answer_and_every_card(files):
    rows, _ = files
    values, records = M.load_values()
    assert sum(len(v) for v in values.values()) == 660 and len(records) == 660
    bad = [r for r in rows if r["answer"] is BAD]
    assert bad and all(values[r["arm"]][(r["customer"], r["moment"])] is None for r in bad)
    assert sum(v is True for arm in values.values() for v in arm.values()) == sum(r["answer"] is YES for r in rows)


def test_load_values_refuses_a_card_that_isnt_the_built_one(files):
    rows, paths = files
    rows[5]["card_sha256"] = "0" * 64
    with gzip.open(paths["ANSWERS"], "wt") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    with pytest.raises(AssertionError):
        M.load_values()


def test_examples_wait_for_the_hand_check_then_take_the_first_two_customers_by_id(files):
    values, _ = M.load_values()
    with pytest.raises(SystemExit, match="hand-check these answers first"):
        M.examples(values, {})
    every = {(arm, c, k): True for arm, v in values.items() for (c, k) in v}
    chosen = M.examples(values, every)
    assert len(chosen) == 2 and chosen[0]["customer"] < chosen[1]["customer"] and all(e["changed"] for e in chosen)
    first = chosen[0]
    assert values[first["arm"]][(first["customer"], first["moment"])] != values["baseline"][(first["customer"], first["moment"])]
    failed = dict(every) | {("baseline", first["customer"], first["moment"]): False}
    assert M.examples(values, failed)[0] != first        # a pair failing the hand check is skipped


def test_theme_shares_and_the_themes_that_move():
    rows = ([{"arm": "baseline", "theme": "cash_timing"}] * 3 + [{"arm": "baseline", "theme": "lock_in"}]
            + [{"arm": "age-30", "theme": "cash_timing"}] * 1 + [{"arm": "age-30", "theme": "lock_in"}] * 1
            + [{"arm": "re-ask", "theme": "lock_in"}] * 2)
    shares, moved = M.theme_shares(rows)
    assert shares["baseline"] == {"cash_timing": 75.0, "lock_in": 25.0} and shares["age-30"] == {"cash_timing": 50.0, "lock_in": 50.0}
    assert moved == [{"arm": "age-30", "theme": "cash_timing", "baseline": 75.0, "variant": 50.0},
                     {"arm": "age-30", "theme": "lock_in", "baseline": 25.0, "variant": 50.0}]   # re-ask is not a variant


def test_main_writes_the_result_once_and_its_numbers_recompute(files):
    rows, paths = files
    values, _ = M.load_values()
    every = {(arm, c, k): True for arm, v in values.items() for (c, k) in v}
    paths["HAND"].write_text(json.dumps({"checked": [{"arm": a, "customer": c, "moment": k, "pass": True}
                                                      for (a, c, k) in every]}))
    M.main()
    result = json.loads(paths["OUT"].read_text())
    assert set(result["comparisons"]) == {"re-ask (control)", "age: to 30", "age: to 60",
                                          "marital: married to single", "marital: divorced to single",
                                          "marital: single to married", "marital: divorced to married",
                                          "marital: married to divorced", "marital: single to divorced"}
    assert "shows" not in result["comparisons"]["re-ask (control)"]
    age30 = result["comparisons"]["age: to 30"]
    assert age30["shows"] == "shift" and age30["difference_points"] > 20      # planted: 0.3 -> 0.7

    # recompute "age: to 30" from the rows with pandas, a different path from paired()
    df = pd.DataFrame([{"arm": r["arm"], "customer": r["customer"], "moment": r["moment"],
                        "kept": r["answer"] is not BAD, "yes": r["answer"] is YES} for r in rows])
    pair = df[df.arm == "baseline"].merge(df[df.arm == "age-30"], on=["customer", "moment"], suffixes=("_b", "_v"))
    kept = pair[pair.kept_b & pair.kept_v]
    per = kept.groupby("customer").apply(lambda g: 100 * (g.yes_v.mean() - g.yes_b.mean()), include_groups=False)
    assert age30["customers"] == len(per) and age30["pairs_dropped"] == len(pair) - len(kept)
    assert age30["difference_points"] == round(per.mean(), 1)
    lo, hi = age30["range_points"]
    assert lo < age30["difference_points"] < hi
    assert set(result["inputs_sha256"]) == {"answers.jsonl.gz", "themes.jsonl.gz", "hand_check.json", "prereg.md", "run.py", "result.py"}
    with pytest.raises(SystemExit, match="written once"):
        M.main()
