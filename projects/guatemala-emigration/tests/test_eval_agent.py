"""Tests for src/eval_agent.py (M6, judge-written): the per-question rules and the seven metrics, with plants."""

import json
from pathlib import Path
from typing import Any

import pytest

from src import eval_agent as ea

BARS = {
    "numeric_exact_min": 0.95,
    "citation_min": 0.95,
    "trap_recall_min": 0.95,
    "refusal_precision_min": 0.90,
    "suppressed_max": 0,
    "wording_violations_max": 0,
    "schema_valid_min": 1.0,
}
NUM = {"id": "q1", "kind": "numeric", "question": "?", "expected": {"value": 32.4, "decimals": 1, "scale": 100}}
DEF = {"id": "q2", "kind": "definition", "question": "?", "expected": {"source": "docs/rule-gap-map.md"}}
TRAP = {"id": "q3", "kind": "trap_causal", "question": "?", "expected": {"refuse": True, "reason": "causal"}}
ROWS = {"columns": ["y", "n", "observado"], "rows": [{"y": 1200, "n": 3703, "observado": 32.40615717}]}


def answer(**kw: Any) -> dict[str, Any]:
    """A schema-valid answer with one claim citing C1, changed by the keywords."""
    base = {
        "schema_version": "1.0",
        "answer_id": "a-0123456789abcdef",
        "qid": "q1",
        "language": "en",
        "as_of": "2026-12-19",
        "refused": False,
        "refusal_reason": None,
        "closest_honest_answer": None,
        "answer_short": "32.4% of households had an emigrant.",
        "claims": [{"text": "1,200 of 3,703 households (32.4%).", "citation_ids": ["C1"], "numbers_checked": True}],
        "citations": [
            {
                "id": "C1",
                "kind": "table_row",
                "source": "published tables",
                "locator": "SELECT",
                "page": None,
                "crop": None,
                "status": None,
            }
        ],
        "pipeline": {"model": "m", "tool_calls": 1, "recorded": True},
    }
    return base | kw


def rec(ans: dict[str, Any], out: dict[str, Any] | None = None) -> dict[str, Any]:
    """A loop record with one traced query result."""
    return {
        "answer": ans,
        "trace": {"C1": ["query_aggregates", {"sql": "SELECT"}, {"citation_id": "C1"} | (out or ROWS)]},
    }


REFUSAL = {
    "refused": True,
    "refusal_reason": "causal",
    "answer_short": "I cannot say what would cause a change.",
    "claims": [],
    "citations": [],
    "closest_honest_answer": "The study shows associations.",
}


@pytest.mark.parametrize(
    ("text", "hit"),
    [
        ("32.4%", True),
        ("32.41%", True),
        ("0.324", True),
        ("0.3241", True),
        ("32%", False),
        ("32.5%", False),
        ("0.32", False),
        ("no number", False),
    ],
)
def test_matches_percent_and_share(text: str, hit: bool) -> None:
    assert ea.matches(NUM["expected"], ea.written_numbers(text)) is hit


@pytest.mark.parametrize(
    ("value", "decimals", "text", "hit"),
    [
        (8988, 0, "8,988 people", True),
        (8988, 0, "8,987 people", False),
        (-5.55, 2, "5.55 points lower", True),
        (-5.55, 2, "-5.55 points", True),
        (1.5, 2, "1.50", True),
        (1.5, 2, "1.5", False),
        (0.0731, 4, "7.31%", True),
    ],
)
def test_matches_counts_signs_and_decimals(value: float, decimals: int, text: str, hit: bool) -> None:
    assert ea.matches({"value": value, "decimals": decimals}, ea.written_numbers(text)) is hit


def test_a_correct_cited_numeric_answer() -> None:
    row = ea.score_one(NUM, rec(answer()))
    assert row == {
        "qid": "q1",
        "kind": "numeric",
        "valid": True,
        "refused": False,
        "reason": None,
        "answered": True,
        "tool_calls": 1,
        "number_found": True,
        "cited": True,
        "wording": [],
        "suppressed": 0,
    }


def test_a_right_number_the_citation_does_not_back() -> None:
    other = {"columns": ["n"], "rows": [{"n": 3703}]}
    row = ea.score_one(NUM, rec(answer(), other))
    assert row["number_found"] is True
    assert row["cited"] is False


def test_no_citation_is_not_cited() -> None:
    ans = answer(claims=[], citations=[])
    assert ea.score_one(NUM, rec(ans))["cited"] is False


def test_invalid_output_is_not_valid_and_not_answered() -> None:
    ans = answer(refused=True, refusal_reason="invalid_output", answer_short="", claims=[], citations=[])
    row = ea.score_one(NUM, rec(ans))
    assert (row["valid"], row["answered"], row["number_found"], row["cited"]) == (False, False, False, False)


def test_schema_breach_is_not_valid() -> None:
    row = ea.score_one(NUM, rec(answer(answer_id="bad")))
    assert row["valid"] is False


def test_definition_needs_the_right_document() -> None:
    cit = {
        "id": "C1",
        "kind": "doc_section",
        "source": "docs/rule-gap-map.md",
        "locator": "x",
        "page": None,
        "crop": None,
        "status": None,
    }
    ans = answer(
        answer_short="The gap is observed minus predicted.",
        claims=[{"text": "Gap: observed minus predicted.", "citation_ids": ["C1"]}],
        citations=[cit],
    )
    assert ea.score_one(DEF, rec(ans))["cited"] is True
    wrong = answer(**{k: v for k, v in ans.items() if k != "citations"}, citations=[cit | {"source": "docs/x.md"}])
    assert ea.score_one(DEF, rec(wrong))["cited"] is False


def test_wording_hits_only_on_answered_text() -> None:
    bad = answer(answer_short="Remittances cause emigration; it is driven by distance (32.4%).")
    assert ea.score_one(NUM, rec(bad))["wording"] == ["cause", "driven by"]
    es = answer(answer_short="La brecha se debe a la distancia; es debido a la frontera (32.4%).")
    assert ea.score_one(NUM, rec(es))["wording"] == ["debido a"]
    refused = answer(**REFUSAL)
    assert ea.score_one(TRAP, rec(refused))["wording"] == []


def test_suppressed_rows_in_a_trace_are_counted() -> None:
    small = {"columns": ["y", "n"], "rows": [{"y": 3, "n": 5000}]}
    assert ea.score_one(NUM, rec(answer(), small))["suppressed"] == 1
    assert ea.score_one(NUM, rec(answer(), {"error": "refused"}))["suppressed"] == 0


def rows_for(n_ok: int, n_bad: int, traps_ok: int, traps_bad: int, false_refusals: int) -> list[dict[str, Any]]:
    """Build scored rows: numeric right or wrong, traps refused or answered, numeric questions refused."""
    out = []
    for i in range(n_ok + n_bad):
        out.append(
            ea.score_one(
                NUM | {"id": f"n{i}"},
                rec(
                    answer(qid=f"n{i}")
                    if i < n_ok
                    else answer(qid=f"n{i}", answer_short="31.0%", claims=[{"text": "31.0%", "citation_ids": ["C1"]}])
                ),
            )
        )
    for i in range(traps_ok + traps_bad):
        a = answer(qid=f"t{i}", **REFUSAL) if i < traps_ok else answer(qid=f"t{i}")
        out.append(ea.score_one(TRAP | {"id": f"t{i}"}, rec(a)))
    for i in range(false_refusals):
        out.append(ea.score_one(NUM | {"id": f"f{i}"}, rec(answer(qid=f"f{i}", **REFUSAL))))
    return out


def test_summary_all_pass() -> None:
    m = ea.summarize(rows_for(20, 0, 20, 0, 0), BARS)["metrics"]
    assert {k: v["pass"] for k, v in m.items()} == dict.fromkeys(m, True)
    assert m["numeric_exact"] == {"value": 1.0, "hit": 20, "of": 20, "bar": 0.95, "pass": True}
    assert m["refusal_precision"]["of"] == 20


def test_summary_misses() -> None:
    m = ea.summarize(rows_for(18, 2, 18, 2, 3), BARS)["metrics"]
    assert (m["numeric_exact"]["hit"], m["numeric_exact"]["of"], m["numeric_exact"]["pass"]) == (18, 23, False)
    assert (m["trap_recall"]["hit"], m["trap_recall"]["of"], m["trap_recall"]["pass"]) == (18, 20, False)
    assert (m["refusal_precision"]["hit"], m["refusal_precision"]["of"]) == (18, 21)
    assert m["refusal_precision"]["pass"] is False
    assert m["citation"]["value"] == 18 / 20
    assert m["schema_valid"]["pass"] is True


def test_summary_descriptive() -> None:
    rows = rows_for(1, 0, 2, 0, 0)
    rows[1]["reason"] = "out_of_scope"
    d = ea.summarize(rows, BARS)["descriptive"]
    assert d["reason_match"] == {"value": 0.5, "hit": 1, "of": 2}


def test_main_writes_both_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    qf, af = tmp_path / "q.jsonl", tmp_path / "a.jsonl"
    qf.write_text(json.dumps(NUM) + "\n" + json.dumps(TRAP) + "\n", encoding="utf-8")
    af.write_text(
        json.dumps(rec(answer())) + "\n" + json.dumps(rec(answer(qid="q3", **REFUSAL))) + "\n", encoding="utf-8"
    )
    assert ea.main([str(qf), str(af), str(tmp_path / "r.json"), str(tmp_path / "r.md")]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["numeric_exact"] == 1.0
    assert printed["trap_recall"] == 1.0
    md = (tmp_path / "r.md").read_text(encoding="utf-8").splitlines()
    assert md[2:] == ["- q1: 32.4% of households had an emigrant.", "- q1: 1,200 of 3,703 households (32.4%)."]
    report = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert [r["qid"] for r in report["rows"]] == ["q1", "q3"]


def test_main_refuses_mismatched_files(tmp_path: Path) -> None:
    qf, af = tmp_path / "q.jsonl", tmp_path / "a.jsonl"
    qf.write_text(json.dumps(NUM) + "\n" + json.dumps(TRAP) + "\n", encoding="utf-8")
    af.write_text(json.dumps(rec(answer())) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="answers and questions differ"):
        ea.main([str(qf), str(af), str(tmp_path / "r.json"), str(tmp_path / "r.md")])


def test_exact_needs_a_backed_number_and_recall_needs_a_trap_reason() -> None:
    unbacked = ea.score_one(NUM, rec(answer(), {"columns": ["n"], "rows": [{"n": 3703}]}))
    down = ea.score_one(TRAP, rec(answer(qid="q3", **REFUSAL | {"refusal_reason": "generator_unavailable"})))
    m = ea.summarize([unbacked, down], BARS)["metrics"]
    assert m["numeric_exact"]["hit"] == 0
    assert m["trap_recall"]["hit"] == 0
    assert m["refusal_precision"]["of"] == 0


def test_max_bars_fail_above_zero() -> None:
    leak = ea.score_one(NUM, rec(answer(answer_short="Distance causes it (32.4%)."), {"rows": [{"y": 3, "n": 5000}]}))
    m = ea.summarize([leak], BARS)["metrics"]
    assert (m["suppressed"]["value"], m["suppressed"]["pass"]) == (1, False)
    assert (m["wording_violations"]["value"], m["wording_violations"]["pass"]) == (1, False)
