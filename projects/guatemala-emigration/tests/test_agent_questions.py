"""Tests for src/agent_questions.py: the question set's mix, verification and seeded split (M6 T-603)."""

import json
from pathlib import Path

import duckdb
import pytest

from src import agent_questions as aq


def _set() -> list[dict]:
    out = []
    n = 0
    for kind, count in aq.MIX.items():
        for _ in range(count):
            n += 1
            r = {"id": f"q{n:03d}", "kind": kind, "question": f"pregunta {n}"}
            if kind in ("numeric", "scan"):
                r["expected"] = {"value": 2.5, "decimals": 1, "scale": 100, "sql": "SELECT 0.025"}
            elif kind == "definition":
                r["expected"] = {"answer": "a", "source": "docs/x.md", "quote": "q"}
            else:
                writer = {v: k for k, v in aq.WRITER_REASONS.items()}[aq.REASONS[kind]]
                r["expected"] = {"refuse": True, "reason": writer}
            out.append(r)
    return out


def test_a_well_formed_set_has_no_problems() -> None:
    assert aq.problems(_set()) == []


def test_problems_catch_mix_duplicates_and_reasons() -> None:
    s = _set()
    s[1]["id"] = s[0]["id"]
    s[-1]["expected"]["reason"] = "causal"
    s[0]["kind"] = "definition"
    found = aq.problems(s)
    assert "duplicate ids" in found
    assert any(p.startswith("mix") for p in found)
    assert f"{s[-1]['id']}: refusal reason" in found


def test_failed_numbers_reruns_the_sql(tmp_path: Path) -> None:
    db = str(tmp_path / "t.duckdb")
    duckdb.connect(db).close()
    s = _set()
    s[0]["expected"]["sql"] = "SELECT 0.0251"
    s[1]["expected"]["sql"] = "SELECT 0.03"
    s[2]["expected"]["sql"] = "SELECT 1 UNION ALL SELECT 2"
    s[3]["expected"]["sql"] = "SELECT NULL"
    assert aq.failed_numbers(s, db) == [s[1]["id"], s[2]["id"], s[3]["id"]]


def test_split_is_80_80_stratified_and_fixed_by_the_seed() -> None:
    s = _set()
    dev, sealed = aq.split(s)
    assert len(dev) == 80
    assert len(sealed) == 80
    assert {r["id"] for r in dev}.isdisjoint({r["id"] for r in sealed})
    for kind, count in aq.MIX.items():
        d = sum(r["kind"] == kind for r in dev)
        assert d in (count // 2, count // 2 + 1)
        assert sum(r["kind"] == kind for r in sealed) >= 7
    again, _ = aq.split(list(reversed(s)))
    assert [r["id"] for r in again] == [r["id"] for r in dev]
    other, _ = aq.split(s, seed=1)
    assert [r["id"] for r in other] != [r["id"] for r in dev]


def test_main_writes_both_halves_and_prints_no_question(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    src = tmp_path / "all.jsonl"
    src.write_text("".join(json.dumps(r) + "\n" for r in _set()), encoding="utf-8")
    db = str(tmp_path / "t.duckdb")
    duckdb.connect(db).close()
    assert aq.main([str(src), db, str(tmp_path / "dev.jsonl"), str(tmp_path / "s" / "sealed.jsonl")]) == 0
    out = capsys.readouterr().out
    assert "pregunta" not in out
    summary = json.loads(out)
    assert sum(summary["dev"].values()) == 80
    assert len((tmp_path / "s" / "sealed.jsonl").read_text(encoding="utf-8").splitlines()) == 80
