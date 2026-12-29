"""Acceptance tests for src/log_stats.py (M5 T-503): counts from the coder log."""

import json
from pathlib import Path

import pytest

from src import log_stats as ls

LOG = Path("briefs/LOG.md")

SYNTH = """# Coder log

Intro text with First attempt: ignored because it is before any entry.

## B-001: first thing (2026-12-08)

- **Model:** qwen; spec brief, 6 functions + `main`.
- **Time:** 110 s. **First
  attempt: accepted.**

## B-051 and B-051a: two briefs in one entry (2026-12-15)

- **Model:** qwen. B-051: spec brief, 97 s. **Both first attempt.**
- **Tests:** 3 s of tests, not a run time.

## B-062: helpers, attempt 1 (2026-12-18): rejected

- **Model:** qwen; spec brief. **Hit the 900 s limit (exit 142); rejected.**

## B-062: helpers, attempt 2 (2026-12-18): accepted

- **Model:** qwen; exact-code brief, 53.5 s (50 s in the tool log). **First attempt: rejected** (judge note).

### A sub-heading inside the entry

- **Time:** 7 s, counted as part of B-062.
"""


def test_entries_split_on_brief_headings() -> None:
    es = ls.entries(SYNTH)
    assert [e["id"] for e in es] == ["B-001", "B-051", "B-062", "B-062"]
    assert es[0]["heading"] == "first thing (2026-12-08)"
    assert es[1]["heading"] == "and B-051a: two briefs in one entry (2026-12-15)"
    assert es[2]["heading"] == "helpers, attempt 1 (2026-12-18): rejected"
    assert "### A sub-heading" in es[3]["body"]
    assert "B-051" not in es[0]["body"]


def test_entries_empty_text() -> None:
    assert ls.entries("# Coder log\n\nnothing yet\n") == []


def test_outcome_reads_wrapped_first_attempt() -> None:
    es = ls.entries(SYNTH)
    assert ls.outcome(es[0]) == "accepted"


def test_outcome_not_recorded_without_the_form() -> None:
    assert ls.outcome(ls.entries(SYNTH)[1]) is None


def test_outcome_falls_back_to_the_heading() -> None:
    assert ls.outcome(ls.entries(SYNTH)[2]) == "rejected"


def test_outcome_body_wins_over_heading() -> None:
    assert ls.outcome(ls.entries(SYNTH)[3]) == "rejected"


def test_seconds_from_model_or_time_bullet_only() -> None:
    es = ls.entries(SYNTH)
    assert [ls.seconds(e) for e in es] == [110.0, 97.0, 900.0, 53.5]


def test_seconds_none_without_a_time() -> None:
    e = {
        "id": "B-009",
        "heading": "x",
        "body": "\n- **Model:** qwen; one R script. **Runs:** 2.\n- **Run 1 (29 s):** ok\n",
    }
    assert ls.seconds(e) is None


def test_summary_counts() -> None:
    s = ls.summary(ls.entries(SYNTH))
    assert s == {
        "entries": 4,
        "briefs": 3,
        "outcome": {"accepted": 1, "not recorded": 1, "rejected": 2},
        "time_limit_hits": 1,
        "timed": 4,
        "median_seconds": 103.5,
        "total_seconds": 1160.5,
    }


def test_summary_empty() -> None:
    assert ls.summary([]) == {
        "entries": 0,
        "briefs": 0,
        "outcome": {},
        "time_limit_hits": 0,
        "timed": 0,
        "median_seconds": None,
        "total_seconds": 0,
    }


# Hand count on 5 real entries of briefs/LOG.md, read by the judge on 2026-12-19.
HAND = {
    "B-001": ("accepted", 110.0, False),
    "B-003": (None, 900.0, True),
    "B-038": (None, None, False),
    "B-062 attempt 1": ("rejected", 900.0, True),
    "B-066": ("accepted", 13.0, False),
}


@pytest.mark.parametrize("key", sorted(HAND))
def test_hand_count_on_real_entries(key: str) -> None:
    es = ls.entries(LOG.read_text(encoding="utf-8"))
    bid, _, attempt = key.partition(" ")
    match = [e for e in es if e["id"] == bid and attempt in e["heading"]]
    assert len(match) == 1
    want_outcome, want_seconds, want_limit = HAND[key]
    assert ls.outcome(match[0]) == want_outcome
    assert ls.seconds(match[0]) == want_seconds
    assert (ls.TIME_LIMIT in match[0]["body"]) is want_limit


def test_main_prints_one_json_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    p = tmp_path / "LOG.md"
    p.write_text(SYNTH, encoding="utf-8")
    assert ls.main([str(p)]) == 0
    out = capsys.readouterr().out
    assert out.count("\n") == 1
    assert json.loads(out)["entries"] == 4
