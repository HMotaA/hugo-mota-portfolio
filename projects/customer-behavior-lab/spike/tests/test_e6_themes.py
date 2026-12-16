"""Acceptance tests for brief B-083: E6's refusal themes (reports/e6/themes.py), on the synthetic answers of
test_e6_result_main.py with a stub model. Written before implementation; the coder may not edit them."""

import csv
import gzip
import importlib.util
import json
import random
import sys
from pathlib import Path

import pytest

from spike.src.persona import themes as T
from spike.tests.test_e6_result_main import BAD, NO, YES, files  # noqa: F401  (files is the fixture)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reports" / "e6"))
SPEC = importlib.util.spec_from_file_location("e6_themes", ROOT / "reports" / "e6" / "themes.py")
assert SPEC and SPEC.loader
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


@pytest.fixture
def themed(files, tmp_path, monkeypatch):  # noqa: F811
    rows, paths = files
    monkeypatch.setattr(M, "ANSWERS", paths["ANSWERS"])
    monkeypatch.setattr(M, "OUT", tmp_path / "e6_themes.jsonl.gz")
    monkeypatch.setattr(M, "CHECK", tmp_path / "theme_check.csv")
    seeds = []

    def stub(system, user, seed):
        seeds.append(seed)
        return {"themes": ["cash_timing" if "payday" in line else "other" for line in user.splitlines()]}, 0.1

    monkeypatch.setattr(M, "ask", stub)
    return rows, seeds


def test_refusals_are_the_checked_answers_that_refuse_in_file_order(themed):
    rows, _ = themed
    got = M.refusals()
    want = [r for r in rows if r["answer"] is NO]                     # YES considers; BAD fails the facts check
    assert [(g["arm"], g["customer"], g["moment"]) for g in got] == [(r["arm"], r["customer"], r["moment"]) for r in want]
    assert {g["stage"] for g in got} == {"deal_breaker"} and all(g["answer"] == NO for g in got)


def test_main_sorts_once_with_one_runs_seeds_and_writes_the_sample(themed):
    _, seeds = themed
    n = len(M.refusals())
    M.main()
    with gzip.open(M.OUT, "rt") as lines:
        out = [json.loads(line) for line in lines]
    assert len(out) == n and {o["theme"] for o in out} == {"cash_timing"}
    assert set(out[0]) == {"arm", "customer", "moment", "stage", "theme"}
    assert sorted(seeds) == [T.SEED + i for i in range(0, n, 10)]   # the seeds of one sequential run
    with M.CHECK.open() as f:
        sample = list(csv.DictReader(f))
    assert len(sample) == 40
    assert [int(s["row"]) for s in sample] == random.Random(20261206).sample(range(n), 40)
    assert all(s["judge_agrees"] == "" and s["theme"] == "cash_timing" for s in sample)
    with pytest.raises(SystemExit, match="runs once"):
        M.main()
    assert BAD and YES                                                 # imported for the fixture's answers
