"""Tests of scripts/m3_score.py (the analysis script of docs/prereg-desk.md) on placeholder readings."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("m3_score", ROOT / "scripts" / "m3_score.py")
assert _spec is not None
assert _spec.loader is not None
m3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m3)

ORDER = ("vision_ocr", "qwen", "claude_blind")


def result(key: str, accepted: bool, values: dict[str, int], read: dict[str, list[str]]) -> dict[str, Any]:
    """Return one router result in the router's shape."""
    return {"key": key, "accepted": accepted, "step": "qwen" if accepted else None, "values": values, "read": read}


def test_identity_lists_every_difference_with_m1() -> None:
    reads = {"vision_ocr": {"a": 1, "b": 2}, "qwen": {"a": 1, "b": 2}, "claude_blind": {"a": 1, "b": 9}}
    cols = [{"cell_ids": ["a", "b"], "printed_check": 3}]
    read = {"vision_ocr": ["a", "b"], "qwen": ["a", "b"], "claude_blind": []}
    assert m3.identity([result("k", True, {"a": 1, "b": 2}, read)], cols, reads) == []
    assert m3.identity([result("k", False, {}, read)], cols, reads) == ["k: desk False, M1 True"]
    assert m3.identity([result("k", True, {"a": 1, "b": 3}, read)], cols, reads) == ["k b: desk 3, M1 2"]
    wrong_sum = [{"cell_ids": ["a", "b"], "printed_check": 4}]
    assert m3.identity([result("k", True, {"a": 1, "b": 2}, read)], wrong_sum, reads) == ["k: desk True, M1 False"]


def test_cost_counts_only_cells_read() -> None:
    res = [
        result("k1", True, {}, {"vision_ocr": ["a", "b"], "qwen": ["a", "b"], "claude_blind": []}),
        result("k2", False, {}, {"vision_ocr": ["c", "d"], "qwen": ["c", "d"], "claude_blind": ["d"]}),
    ]
    out = m3.cost(res, 4)
    assert out["cells_read"] == {"vision_ocr": 4, "qwen": 4, "claude_blind": 1}
    assert out["machine_seconds_per_1000"] == pytest.approx(4.4 + 1483.4)
    assert out["claude_minutes_per_1000"] == pytest.approx(81.9 / 4)
    assert out["m1_claude_minutes_per_1000"] == 81.9
    fewer = [result("k", True, {}, {"vision_ocr": ["a", "b"], "qwen": ["a"], "claude_blind": []})]
    assert m3.cost(fewer, 2)["machine_seconds_per_1000"] == pytest.approx((4.4 * 2 + 1483.4) / 2)


def test_disagreements_use_only_readings_the_desk_made() -> None:
    reads = {
        "vision_ocr": {"a": 1, "b": 2, "c": 5},
        "qwen": {"a": 1, "b": 3, "c": None},
        "claude_blind": {"a": 7, "b": 3, "c": 6},
    }
    read = {"vision_ocr": ["a", "b", "c"], "qwen": ["a", "b", "c"], "claude_blind": ["b"]}
    # a: Claude's 7 was never asked for, so no disagreement; b: 2 against 3; c: one parsable value only
    assert m3.disagreements([result("k", False, {}, read)], reads) == {
        "b": {"vision_ocr": 2, "qwen": 3, "claude_blind": 3}
    }


def test_draw_is_seeded_sorted_and_complete_when_small() -> None:
    cells = [f"c{i:03d}" for i in range(200)]
    a = m3.draw(cells, 50, 20261215)
    assert a == m3.draw(list(reversed(cells)), 50, 20261215)
    assert len(a) == 50
    assert len(set(a)) == 50
    assert a == sorted(a)
    assert a != cells[:50]
    assert a[:5] == ["c002", "c004", "c006", "c008", "c012"]  # pinned: the seed is the rule's
    assert m3.draw(cells[:7], 50, 20261215) == cells[:7]


def test_invented_values() -> None:
    assert m3.invented_values("the 1,234 looks like 1,284", [1234, 1284, None]) == []
    assert m3.invented_values("reads 1,254", [1234, None]) == [1254]
    assert m3.invented_values("ink from the row above", [5]) == []
    assert m3.invented_values("7 or 1", [None, None]) == [7, 1]


def test_valid_answer_schema() -> None:
    assert m3.valid_answer({"cause": "edge_cut", "note": "the left digit is cut"}) == (
        "edge_cut",
        "the left digit is cut",
    )
    assert m3.valid_answer({"cause": "cut", "note": "x"}) == ("unclear", "")
    assert m3.valid_answer({"cause": "smudge"}) == ("unclear", "")
    assert m3.valid_answer({"cause": "smudge", "note": 3}) == ("unclear", "")
    assert m3.valid_answer({"cause": "smudge", "note": "x", "value": 12}) == ("unclear", "")
    assert m3.valid_answer("smudge") == ("unclear", "")
    assert m3.valid_answer(None) == ("unclear", "")


def test_d3_bars() -> None:
    def rows(agree: int, invented: int = 0, n: int = 50) -> list[dict[str, bool]]:
        return [{"agree": i < agree, "invented": i < invented} for i in range(n)]

    assert m3.score_explanations(rows(40), 50)["verdict"] == "pass"
    assert m3.score_explanations(rows(39), 50)["verdict"] == "miss"
    assert m3.score_explanations(rows(50, invented=1), 50)["verdict"] == "miss"
    assert m3.score_explanations(rows(48, n=49), 50)["verdict"] == "miss"  # a drawn cell is missing
    assert m3.score_explanations(rows(24, n=30), 30)["verdict"] == "pass"  # fewer than 50 disagreements: all of them
    assert m3.score_explanations([], 0)["verdict"] == "miss"
    out = m3.score_explanations(rows(40), 50)
    assert (out["n"], out["agree"], out["invented"]) == (50, 40, 0)
    assert out["share"] == pytest.approx(0.8)
    assert out["wilson"][0] < 0.8 < out["wilson"][1]


def test_frozen_lists_changed_phase1_keys() -> None:
    old = {"rule_commit": "abc", "D2": "pass", "disagreements": 7, "D3": "pending: no blind check yet"}
    assert m3.frozen(old, {"rule_commit": "abc", "D2": "pass", "disagreements": 7}) == []
    assert m3.frozen(old, {"rule_commit": "abc", "D2": "pass", "disagreements": 8}) == ["disagreements"]


def test_phase2_refuses_every_way_round_the_freeze() -> None:
    old = {"rule_commit": "abc", "D2": "pass", "disagreements": 7, "D3": m3.PENDING}
    new = {"rule_commit": "abc", "D2": "pass", "disagreements": 7}
    ok = {"pass A pushed": True, "pass A committed before pass B": True}
    assert m3.phase2_problems(old, new, [None, None], ok) == []
    assert m3.phase2_problems(old, new, ["x is not committed", None], ok) == ["x is not committed"]
    scored = {**old, "D3": {"verdict": "pass"}}
    assert m3.phase2_problems(scored, new, [None], ok) == [
        "D3 was already scored: nothing is rerun after a result is seen"
    ]
    assert m3.phase2_problems(old, {**new, "disagreements": 8}, [None], ok) == [
        "phase-1 figure would change: disagreements"
    ]
    assert m3.phase2_problems(old, new, [None], {**ok, "pass A pushed": False}) == ["not met: pass A pushed"]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_explanation_rows_check_pass_b_against_pass_a(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(m3.m1, "ROOT", tmp_path)
    write_jsonl(
        tmp_path / "data/eval/read_list.jsonl",
        [{"cell_id": "a", "crop": "s44/a.png"}, {"cell_id": "b", "crop": "s44/b.png"}],
    )
    (tmp_path / m3.JUDGE_PROMPT).parent.mkdir(parents=True)
    (tmp_path / m3.JUDGE_PROMPT).write_text("protocol\n", encoding="utf-8")
    prompt = hashlib.sha256(b"protocol\n").hexdigest()
    inputs = hashlib.sha256(b"a\ts44/a.png\nb\ts44/b.png").hexdigest()
    assert m3.inputs_sha256(["b", "a"], {"a": "s44/a.png", "b": "s44/b.png"}) == inputs
    tags = {"inputs_sha256": inputs, "prompt_sha256": prompt}
    write_jsonl(
        tmp_path / m3.EXPLAIN_FILE,
        [
            {"rule_commit": "abc", "cell_id": "a", "answer": {"cause": "edge_cut", "note": "1,234 is cut"}},
            {"rule_commit": "abc", "cell_id": "b", "answer": "not json"},
        ],
    )
    write_jsonl(
        tmp_path / m3.BLIND_FILE,
        [{"cell_id": "a", "judge_cause": "edge_cut", **tags}, {"cell_id": "b", "judge_cause": "smudge", **tags}],
    )
    write_jsonl(
        tmp_path / m3.JUDGE_FILE,
        [
            {"cell_id": "a", "judge_cause": "edge_cut", "agree": True},
            {"cell_id": "b", "judge_cause": "smudge", "agree": False},
        ],
    )
    answers = {"a": {"qwen": 1234, "claude_blind": 1284}, "b": {"qwen": 5, "claude_blind": 6}}
    assert m3.explanation_rows(["a", "b"], answers) == [
        ["a", "edge_cut", "edge_cut", True, ""],
        ["b", "unclear", "smudge", False, ""],
    ]
    answers["a"] = {"qwen": 1254, "claude_blind": 1284}
    assert m3.explanation_rows(["a", "b"], answers)[0][4] == "1234"
    with pytest.raises(ValueError, match="pass A was not given exactly the drawn cells"):
        m3.explanation_rows(["a"], answers)  # pass A's input hash is for a and b
    write_jsonl(
        tmp_path / m3.JUDGE_FILE,
        [
            {"cell_id": "a", "judge_cause": "smudge", "agree": True},
            {"cell_id": "b", "judge_cause": "smudge", "agree": False},
        ],
    )
    with pytest.raises(ValueError, match="pass B changed the blind cause"):
        m3.explanation_rows(["a", "b"], answers)
    write_jsonl(tmp_path / m3.BLIND_FILE, [{"cell_id": "a", "judge_cause": "edge_cut", **tags}])
    with pytest.raises(ValueError, match="does not cover exactly the drawn cells"):
        m3.explanation_rows(["a", "b"], answers)
    (tmp_path / m3.JUDGE_PROMPT).write_text("edited protocol\n", encoding="utf-8")
    with pytest.raises(ValueError, match="under the fixed protocol"):
        m3.explanation_rows(["a", "b"], answers)


def test_git_checks_in_a_scratch_repo(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(m3, "ROOT", tmp_path)
    run = m3.git
    assert run("init", "-q").returncode == 0
    run("config", "user.email", "t@example.invalid")
    run("config", "user.name", "t")
    (tmp_path / "a.txt").write_text("a\n", encoding="utf-8")
    assert m3.file_problem("a.txt") == "a.txt is not committed"
    run("add", "a.txt")
    run("commit", "-q", "-m", "a")
    assert m3.file_problem("a.txt") is None
    (tmp_path / "a.txt").write_text("changed\n", encoding="utf-8")
    assert m3.file_problem("a.txt") == "a.txt changed or missing since its commit"
    (tmp_path / "a.txt").unlink()
    assert m3.file_problem("a.txt") == "a.txt changed or missing since its commit"
    run("checkout", "-q", "--", "a.txt")
    (tmp_path / "b.txt").write_text("b\n", encoding="utf-8")
    run("add", "b.txt")
    run("commit", "-q", "-m", "b")
    assert m3.committed_before("a.txt", "b.txt") is True
    assert m3.committed_before("b.txt", "a.txt") is False
    (tmp_path / "c.txt").write_text("c\n", encoding="utf-8")
    (tmp_path / "d.txt").write_text("d\n", encoding="utf-8")
    run("add", "c.txt", "d.txt")
    run("commit", "-q", "-m", "cd")
    assert m3.committed_before("c.txt", "d.txt") is False  # the same commit is not before
    assert m3.committed_before("a.txt", "missing.txt") is False
    assert m3.single_commit("a.txt") is True
    (tmp_path / "a.txt").write_text("edited\n", encoding="utf-8")
    run("commit", "-q", "-am", "edit a")
    assert m3.single_commit("a.txt") is False
    assert m3.pushed("b.txt") is False  # no remote
    assert m3.pushed("missing.txt") is False
    remote = tmp_path.parent / f"{tmp_path.name}-remote.git"
    assert subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=False).returncode == 0  # noqa: S603, S607
    run("remote", "add", "origin", str(remote))
    assert run("push", "-q", "origin", "HEAD:refs/heads/m3").returncode == 0
    run("fetch", "-q", "origin")
    assert m3.pushed("b.txt") is True


def test_constants_match_the_rule() -> None:
    rule = (ROOT / "docs" / "prereg-desk.md").read_text(encoding="utf-8")
    assert m3.EXPLAIN_SEED == 20261215
    assert "seed 20261215" in rule
    assert m3.N_EXPLAIN == 50
    assert m3.AGREE_MIN == 0.80
    assert m3.ORDER == ORDER
    assert m3.SPEED == {"vision_ocr": 4.4, "qwen": 1483.4}
    assert m3.CLAUDE_MINUTES == 81.9
    router = (ROOT / "config" / "router.yaml").read_text(encoding="utf-8")
    assert f"causes: [{', '.join(m3.CAUSES)}]" in router
    for f in m3.RESULT, m3.DISAGREE_FILE, m3.EXPLAIN_FILE, m3.BLIND_FILE, m3.JUDGE_FILE, "reports/desk/columns.csv":
        assert f in rule


def test_committed_text_when_the_project_is_a_subfolder(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    proj = tmp_path / "projects" / "p"
    (proj / "results").mkdir(parents=True)
    monkeypatch.setattr(m3, "ROOT", proj)
    init = subprocess.run(["git", "init", "-q", str(tmp_path)], check=False)  # noqa: S603, S607
    assert init.returncode == 0  # the repo's top is two levels above the project, as in the real repo
    m3.git("config", "user.email", "t@example.invalid")
    m3.git("config", "user.name", "t")
    (proj / "results" / "r.json").write_text('{"phase": 1}\n', encoding="utf-8")
    m3.git("add", "results/r.json")
    m3.git("commit", "-q", "-m", "r")
    assert m3.committed_text("results/r.json") == '{"phase": 1}\n'
    assert m3.committed_text("results/missing.json") == ""
