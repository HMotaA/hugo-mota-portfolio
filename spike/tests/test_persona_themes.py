"""B-069: why the personas refuse, by theme (M5b plan, section 5)."""

import pytest

from spike.src.persona import themes as T


def test_the_themes_levers_and_families_cover_each_other() -> None:
    assert set(T.THEMES) == set(T.LEVERS) == set(T.FAMILY)
    assert len(T.THEMES) == 12
    assert set(T.FAMILY.values()) == {"money right now", "offer doesn't fit", "the message"}
    assert T.SCHEMA["json_schema"]["schema"]["properties"]["themes"]["items"]["enum"] == list(T.THEMES)
    assert all(f"- {k}: {v}" in T.SYSTEM for k, v in T.THEMES.items())


def test_the_wording_is_the_rejection_map_s() -> None:
    """Kept word for word from reports/rejection-map/rejection_map.py (read without importing it)."""
    import ast
    from pathlib import Path
    source = (Path(__file__).resolve().parents[2] / "reports" / "rejection-map" / "rejection_map.py").read_text()
    tree = ast.parse(source)
    found = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body  # type: ignore[attr-defined]
             if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("THEMES", "LEVERS")}
    assert found["THEMES"] == T.THEMES and found["LEVERS"] == T.LEVERS


@pytest.mark.parametrize("answer, stage", [
    ({"understood": False, "deal_breaker": None, "interested": None}, "not_understood"),
    ({"understood": True, "deal_breaker": "cash flow", "interested": None}, "deal_breaker"),
    ({"understood": True, "deal_breaker": "none", "interested": False}, "not_interested"),
    ({"understood": True, "deal_breaker": "none", "interested": True}, None),
])
def test_refusal_stage(answer: dict, stage: str | None) -> None:
    assert T.refusal_stage(answer) == stage


def test_prompt_line_is_the_rejection_map_s_format() -> None:
    a = {"deal_breaker": "Cash flow", "thought": "Not before payday."}
    assert T.prompt_line(3, "deal_breaker", a) == "3. [deal_breaker] reason: Cash flow | thought: Not before payday."
    assert T.prompt_line(1, "not_understood", {"deal_breaker": None, "thought": "Too technical."}) == \
        "1. [not_understood] reason: - | thought: Too technical."


def test_classify_batches_ten_and_retries_a_misaligned_batch() -> None:
    calls: list[tuple[str, int]] = []

    def fake(system: str, user: str, seed: int) -> tuple[dict, float]:
        calls.append((user, seed))
        n = user.count("\n") + 1
        if n == 2:                                      # the second batch comes back one short
            return {"themes": ["lock_in"]}, 0.1
        return {"themes": ["cash_timing"] * n}, 0.1

    refusals = [("deal_breaker", {"deal_breaker": "x", "thought": f"t{i}"}) for i in range(12)]
    out = T.classify(refusals, fake)
    assert out == ["cash_timing"] * 10 + ["cash_timing", "cash_timing"]
    assert [seed for _, seed in calls[:2]] == [T.SEED, T.SEED + 10]
    assert [seed for _, seed in calls[2:]] == [T.SEED + 10, T.SEED + 11]          # one by one after the misaligned batch
    assert calls[0][0].startswith("1. [deal_breaker] reason: x | thought: t0\n2.")


def test_classify_with_an_offset_uses_the_same_seeds_as_one_run() -> None:
    seeds: list[int] = []

    def fake(system: str, user: str, seed: int) -> tuple[dict, float]:
        seeds.append(seed)
        return {"themes": ["lock_in"] * (user.count("\n") + 1)}, 0.1

    rows = [("deal_breaker", {"deal_breaker": "x", "thought": "t"})] * 20
    T.classify(rows[10:], fake, start=10)
    assert seeds == [T.SEED + 10]


def test_summary_families_and_top_three_with_levers() -> None:
    s = T.summary(["cash_timing"] * 5 + ["lock_in"] * 3 + ["not_understood"] * 2)
    assert s["total"] == 10
    assert s["families"] == {"money right now": 0.8, "the message": 0.2}
    assert s["top"] == [{"theme": "cash_timing", "share": 0.5, "lever": "send just after payday"},
                        {"theme": "lock_in", "share": 0.3, "lever": T.LEVERS["lock_in"]},
                        {"theme": "not_understood", "share": 0.2, "lever": T.LEVERS["not_understood"]}]
    assert T.summary([]) == {"total": 0, "families": {}, "top": []}


def test_summary_breaks_ties_by_name() -> None:
    assert [t["theme"] for t in T.summary(["lock_in", "cash_timing"])["top"]] == ["cash_timing", "lock_in"]
