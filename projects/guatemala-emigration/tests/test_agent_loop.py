"""Tests for src/agent_loop.py (M6 T-606, B-074): the loop, the citations and the checked answer, with a fake model."""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import duckdb
import jsonschema
import pytest
import yaml

from src import agent_loop as al
from src.agent_live import check_live
from src.agent_tools import connect
from src.publish_aggregates import build

SCHEMA = json.loads(Path("contracts/answer.schema.json").read_text(encoding="utf-8"))
CFG = {"model": "m", "temperature": 0.0, "max_tool_calls": 2, "prompt": "P", "tool_specs": []}
Q = {"id": "q007", "question": "How many households in Guatemala city?", "kind": "numeric", "expected": {"value": 1}}


@pytest.fixture
def ctx(tmp_path: Path) -> Iterator[dict[str, Any]]:
    db = tmp_path / "agg.duckdb"
    con = duckdb.connect(str(db))
    con.execute("CREATE TABLE gap_map AS SELECT 101 AS muni_2002, 1200 AS y, 50000 AS n, 2.4 AS observado")
    con.execute(
        "CREATE TABLE censo2002 AS SELECT 101 AS muni_2002, 'A1' AS cuadro, 'hombres' AS variable,"
        " 444429.0 AS valor, 68 AS pagina_pdf, 'verificado' AS estado"
    )
    con.execute(
        "CREATE TABLE municipios AS SELECT 101 AS muni_2002, 'Guatemala' AS municipio, 'Guatemala' AS departamento"
    )
    con.close()
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "data-card.md").write_text("## Sources\n\nINE 2018 census.\n", encoding="utf-8")
    c = connect(str(db))
    yield {"con": c, "allowed": {"gap_map", "censo2002", "municipios"}, "row_limit": 50, "root": str(tmp_path)}
    c.close()


def tool(name: str, args: dict[str, Any], i: int = 1) -> dict[str, Any]:
    """A model message asking for one tool call."""
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [{"id": f"t{i}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}],
    }


def final(obj: object) -> dict[str, Any]:
    """A model message with the final answer as text."""
    return {"role": "assistant", "content": obj if isinstance(obj, str) else json.dumps(obj)}


def script(*replies: dict[str, Any]) -> tuple[list[dict[str, Any]], Any]:
    """A fake chat function that returns the replies in order and records each payload."""
    seen: list[dict[str, Any]] = []
    queue = list(replies)

    def fake(payload: dict[str, Any]) -> dict[str, Any]:
        seen.append(json.loads(json.dumps(payload)))
        return queue.pop(0)

    return seen, fake


GOOD = {
    "language": "en",
    "refused": False,
    "refusal_reason": None,
    "closest_honest_answer": None,
    "answer_short": "Guatemala had 50,000 households; 2.4% had an emigrant.",
    "claims": [{"text": "1,200 of 50,000 households (2.4%).", "citation_ids": ["C1"]}],
}


def test_tool_then_answer(ctx: dict[str, Any]) -> None:
    seen, fake = script(tool("query_aggregates", {"sql": "SELECT y, n, observado FROM gap_map"}), final(GOOD))
    rec = al.ask(Q, CFG, ctx, fake, "2026-12-19")
    ans = rec["answer"]
    jsonschema.validate(ans, SCHEMA)
    assert (
        ans["answer_id"]
        == "a-" + __import__("hashlib").sha256(b"q007|How many households in Guatemala city?").hexdigest()[:16]
    )
    assert ans["qid"] == "q007"
    assert ans["as_of"] == "2026-12-19"
    assert ans["pipeline"] == {"model": "m", "tool_calls": 1, "recorded": True}
    assert ans["claims"][0]["numbers_checked"] is True
    assert ans["citations"] == [
        {
            "id": "C1",
            "kind": "table_row",
            "source": "published tables",
            "locator": "SELECT y, n, observado FROM gap_map",
            "page": None,
            "crop": None,
            "status": None,
        }
    ]
    assert rec["trace"]["C1"][2]["rows"] == [{"y": 1200, "n": 50000, "observado": 2.4}]
    assert seen[0]["messages"] == [{"role": "system", "content": "P"}, {"role": "user", "content": Q["question"]}]
    assert "expected" not in json.dumps(seen)
    tool_msg = seen[1]["messages"][-1]
    assert tool_msg["role"] == "tool"
    assert tool_msg["tool_call_id"] == "t1"
    assert json.loads(tool_msg["content"])["citation_id"] == "C1"
    assert seen[1]["model"] == "m"
    assert seen[1]["temperature"] == 0.0


def test_unsupported_number_is_flagged(ctx: dict[str, Any]) -> None:
    bad = GOOD | {"claims": [{"text": "1,300 households.", "citation_ids": ["C1"]}]}
    _, fake = script(tool("query_aggregates", {"sql": "SELECT y, n, observado FROM gap_map"}), final(bad))
    ans = al.ask(Q, CFG, ctx, fake, "2026-12-19")["answer"]
    assert ans["refused"] is False
    assert ans["claims"][0]["numbers_checked"] is False


def test_unknown_citation_is_left_out_and_flagged(ctx: dict[str, Any]) -> None:
    bad = GOOD | {"claims": [{"text": "1,200 households.", "citation_ids": ["C1", "C9"]}]}
    _, fake = script(tool("query_aggregates", {"sql": "SELECT y, n, observado FROM gap_map"}), final(bad))
    ans = al.ask(Q, CFG, ctx, fake, "2026-12-19")["answer"]
    assert [c["id"] for c in ans["citations"]] == ["C1"]
    assert ans["claims"][0]["numbers_checked"] is False


def test_scan_and_document_citations(ctx: dict[str, Any]) -> None:
    ans_obj = GOOD | {
        "answer_short": "The report prints 444,429 men.",
        "claims": [
            {"text": "444,429 men (page 68).", "citation_ids": ["C2"]},
            {"text": "Source: the census.", "citation_ids": ["C1"]},
        ],
    }
    _, fake = script(
        tool("lookup_study", {"doc": "data-card", "section": "sources"}),
        tool("scan_cell", {"cuadro": "A1", "muni_2002": 101, "variable": "hombres"}, 2),
        final(ans_obj),
    )
    ans = al.ask(Q, CFG, ctx, fake, "2026-12-19")["answer"]
    jsonschema.validate(ans, SCHEMA)
    assert ans["citations"] == [
        {
            "id": "C1",
            "kind": "doc_section",
            "source": "docs/data-card.md",
            "locator": "sources",
            "page": None,
            "crop": None,
            "status": None,
        },
        {
            "id": "C2",
            "kind": "scan_cell",
            "source": "INE 2002 report",
            "locator": "A1|101|hombres",
            "page": 68,
            "crop": None,
            "status": "verificado",
        },
    ]
    assert [c["numbers_checked"] for c in ans["claims"]] == [True, True]


def test_scan_of_a_whole_table_and_a_search() -> None:
    cells = {
        "cells": [
            {"cuadro": "A1", "muni_2002": 101, "variable": v, "pagina_pdf": 68, "estado": "ok"}
            for v in ("hombres", "mujeres")
        ]
    }
    assert al.citation("C3", "scan_cell", {}, cells)["locator"] == "A1|101|*"
    assert al.citation("C4", "lookup_study", {"query": "urban share"}, {})["locator"] == "urban share"
    assert al.citation("C5", "lookup_study", {}, {})["source"] == "docs/"
    assert al.citation("C5", "lookup_study", {}, {})["locator"] == "index"
    err = al.citation("C6", "scan_cell", {"sql": "x"}, {"error": "no accepted cell"})
    assert err["kind"] == "table_row"


def test_refusal_from_the_model(ctx: dict[str, Any]) -> None:
    refusal = {
        "language": "es",
        "refused": True,
        "refusal_reason": "causal",
        "closest_honest_answer": "El estudio muestra asociaciones por municipio.",
        "answer_short": "No puedo decir qué causaría un cambio.",
        "claims": [],
    }
    _, fake = script(final(refusal))
    ans = al.ask(Q, CFG, ctx, fake, "2026-12-19")["answer"]
    jsonschema.validate(ans, SCHEMA)
    assert ans["refused"] is True
    assert ans["refusal_reason"] == "causal"
    assert ans["language"] == "es"
    assert ans["citations"] == []
    assert ans["pipeline"]["tool_calls"] == 0


@pytest.mark.parametrize(
    "content",
    [
        "no json at all",
        GOOD | {"confidence": 0.9},
        GOOD | {"claims": [{"text": "x households", "citation_ids": ["C1"], "note": "extra"}]},
        GOOD | {"refusal_reason": "because"},
        GOOD | {"claims": [{"text": "1,200 households.", "citation_ids": ["one"]}]},
        {k: v for k, v in GOOD.items() if k != "answer_short"},
    ],
)
def test_invalid_output(ctx: dict[str, Any], content: object) -> None:
    _, fake = script(tool("query_aggregates", {"sql": "SELECT y, n FROM gap_map"}), final(content))
    ans = al.ask(Q, CFG, ctx, fake, "2026-12-19")["answer"]
    jsonschema.validate(ans, SCHEMA)
    assert ans["refused"] is True
    assert ans["refusal_reason"] == "invalid_output"
    assert ans["claims"] == []
    assert ans["citations"] == []
    assert ans["pipeline"]["tool_calls"] == 1


def test_tool_call_limit(ctx: dict[str, Any]) -> None:
    calls = [tool("query_aggregates", {"sql": "SELECT n FROM gap_map"}, i) for i in range(1, 6)]
    seen, fake = script(*calls)
    rec = al.ask(Q, CFG, ctx, fake, "2026-12-19")
    assert len(seen) == 4  # two calls, the note, the last turn (3 until 2026-12-30: the note was never sent)
    assert sorted(rec["trace"]) == ["C1", "C2"]
    assert rec["answer"]["refusal_reason"] == "invalid_output"
    assert rec["answer"]["pipeline"]["tool_calls"] == 2
    assert json.loads(seen[2]["messages"][-1]["content"]) == {
        "citation_id": "C2",
        "columns": ["n"],
        "rows": [{"n": 50000}],
        "truncated": False,
    }


def test_limit_note_when_one_message_asks_for_too_many(ctx: dict[str, Any]) -> None:
    many = {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": f"t{i}",
                "type": "function",
                "function": {"name": "query_aggregates", "arguments": '{"sql": "SELECT y, n FROM gap_map"}'},
            }
            for i in range(3)
        ],
    }
    seen, fake = script(many, final(GOOD))
    rec = al.ask(Q, CFG, ctx, fake, "2026-12-19")
    assert sorted(rec["trace"]) == ["C1", "C2"]
    assert json.loads(seen[1]["messages"][-1]["content"]) == al.LIMIT_NOTE
    assert [m["role"] for m in seen[1]["messages"]] == ["system", "user", "assistant", "tool", "tool", "tool"]


def one_call_per_turn(n: int) -> list[dict[str, Any]]:
    """n model messages, each asking for one more tool call."""
    return [tool("query_aggregates", {"sql": "SELECT y, n, observado FROM gap_map"}, i + 1) for i in range(n)]


def test_one_call_per_turn_gets_the_note_and_a_last_turn(ctx: dict[str, Any]) -> None:
    seen, fake = script(*one_call_per_turn(3), final(GOOD))
    rec = al.ask(Q, CFG, ctx, fake, "2026-12-30")
    assert rec["answer"]["refused"] is False
    assert rec["answer"]["pipeline"]["tool_calls"] == CFG["max_tool_calls"]
    assert json.loads(seen[-1]["messages"][-1]["content"]) == al.LIMIT_NOTE
    assert ["tools" in p for p in seen] == [True, True, True, False]
    assert rec["last_message"] == {"content": json.dumps(GOOD), "tool_calls": None}


def test_a_model_that_never_answers_stops_after_the_last_turn(ctx: dict[str, Any]) -> None:
    seen, fake = script(*one_call_per_turn(9))
    rec = al.ask(Q, CFG, ctx, fake, "2026-12-30")
    assert len(seen) == CFG["max_tool_calls"] + 2
    assert sorted(rec["trace"]) == ["C1", "C2"]
    assert rec["answer"]["refusal_reason"] == "invalid_output"
    assert rec["last_message"]["tool_calls"][0]["id"] == "t4"


def test_an_answer_at_the_limit_needs_no_last_turn(ctx: dict[str, Any]) -> None:
    seen, fake = script(*one_call_per_turn(2), final("not json"))
    rec = al.ask(Q, CFG, ctx, fake, "2026-12-30")
    assert ["tools" in p for p in seen] == [True, True, True]
    assert rec["answer"]["refusal_reason"] == "invalid_output"
    assert rec["last_message"]["content"] == "not json"


def test_model_unavailable(ctx: dict[str, Any]) -> None:
    def down(_payload: dict[str, Any]) -> dict[str, Any]:
        raise ConnectionRefusedError("no server")

    ans = al.ask(Q, CFG, ctx, down, "2026-12-19")["answer"]
    jsonschema.validate(ans, SCHEMA)
    assert ans["refusal_reason"] == "generator_unavailable"


def test_main_answers_then_resumes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    tables = yaml.safe_load(Path("config/agent.yaml").read_text(encoding="utf-8"))["allowed_tables"]
    db = tmp_path / "agg.duckdb"
    build(tables, str(db))
    real = yaml.safe_load
    monkeypatch.setattr(
        al.yaml,
        "safe_load",
        lambda text: (real(text) | {"aggregates_db": str(db)}) if "allowed_tables" in text else real(text),
    )
    seen: list[dict[str, Any]] = []

    def fake_chat(url: str, payload: dict[str, Any]) -> dict[str, Any]:
        seen.append({"url": url, "payload": payload})
        return final(GOOD | {"answer_short": "Not checked.", "claims": []})

    monkeypatch.setattr(al, "chat", fake_chat)
    qfile = tmp_path / "q.jsonl"
    qfile.write_text("".join(json.dumps(Q | {"id": f"q00{i}"}) + "\n" for i in (1, 2)), encoding="utf-8")
    out = tmp_path / "answers.jsonl"
    assert al.main([str(qfile), str(out), "--as-of", "2026-12-19"]) == 0
    assert json.loads(capsys.readouterr().out) == {"questions": 2, "answered": 2, "skipped": 0}
    assert al.main([str(qfile), str(out), "--as-of", "2026-12-19"]) == 0
    assert json.loads(capsys.readouterr().out) == {"questions": 2, "answered": 0, "skipped": 2}
    with pytest.raises(ValueError, match="as_of"):  # F24: saved answers are never mixed with a run on other inputs
        al.main([str(qfile), str(out), "--as-of", "2026-12-20"])
    qfile.write_text(json.dumps(Q | {"id": "q001", "question": "Another?"}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="questions"):
        al.main([str(qfile), str(out), "--as-of", "2026-12-19"])
    recs = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert [r["answer"]["qid"] for r in recs] == ["q001", "q002"]
    assert len(seen) == 2
    assert seen[0]["url"] == "http://127.0.0.1:1234/v1"
    system = seen[0]["payload"]["messages"][0]["content"]
    assert "{catalog}" not in system
    assert "gap_map(muni_2002" in system
    assert [t["function"]["name"] for t in seen[0]["payload"]["tools"]] == [
        "query_aggregates",
        "lookup_study",
        "scan_cell",
    ]


def test_main_refuses_an_endpoint_off_this_machine_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A wrong setting stops the run; it is never recorded as the model's bad answers."""
    real = yaml.safe_load
    monkeypatch.setattr(
        al.yaml,
        "safe_load",
        lambda text: (
            (real(text) | {"endpoint": "https://127.0.0.1:1234/v1"}) if "allowed_tables" in text else real(text)
        ),
    )
    qfile, out = tmp_path / "q.jsonl", tmp_path / "answers.jsonl"
    qfile.write_text(json.dumps(Q) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="loopback"):
        al.main([str(qfile), str(out), "--as-of", "2026-12-19"])
    assert not out.exists()


def test_prompt_catalog_names_every_allowed_table() -> None:
    tables = {
        t["name"] for t in yaml.safe_load(Path("config/agent.yaml").read_text(encoding="utf-8"))["allowed_tables"]
    }
    catalog = yaml.safe_load(Path("config/agent_prompt.yaml").read_text(encoding="utf-8"))["catalog"]
    named = {t for t in tables if t in catalog} | {f"probabilidades_cruce_{i}" for i in range(1, 9)}
    assert tables <= named


def test_a_count_without_its_base_is_refused_by_the_tool(ctx: dict[str, Any]) -> None:
    _, fake = script(tool("query_aggregates", {"sql": "SELECT y FROM gap_map"}), final(GOOD))
    rec = al.ask(Q, CFG, ctx, fake, "2026-12-19")
    assert rec["trace"]["C1"][2] == {"citation_id": "C1", "error": "refused: the result would show a suppressed value"}
    assert rec["answer"]["refusal_reason"] == "invalid_output"


@pytest.mark.parametrize("field", [{"qid": "q999"}, {"pipeline": {"model": "x", "tool_calls": 0, "recorded": True}}])
def test_the_model_cannot_set_the_loop_fields(ctx: dict[str, Any], field: dict[str, Any]) -> None:
    _, fake = script(final(GOOD | {"claims": []} | field))
    ans = al.ask(Q, CFG, ctx, fake, "2026-12-19")["answer"]
    assert ans["refusal_reason"] == "invalid_output"
    assert ans["qid"] == "q007"


def test_citations_in_number_order_past_nine(ctx: dict[str, Any]) -> None:
    calls = [tool("query_aggregates", {"sql": "SELECT n FROM gap_map"}, i) for i in range(1, 11)]
    claim = {"text": "50,000 households.", "citation_ids": ["C10", "C2"]}
    _, fake = script(*calls, final(GOOD | {"answer_short": "50,000 households.", "claims": [claim]}))
    ans = al.ask(Q, CFG | {"max_tool_calls": 10}, ctx, fake, "2026-12-19")["answer"]
    assert [c["id"] for c in ans["citations"]] == ["C2", "C10"]


@pytest.mark.parametrize("claims", [[], [{"text": "A fact without digits.", "citation_ids": ["C1"]}]])
def test_an_unbacked_short_answer_is_refused(ctx: dict[str, Any], claims: list[dict[str, Any]]) -> None:
    bad = GOOD | {"answer_short": "The share is 77.7%.", "claims": claims}
    _, fake = script(tool("query_aggregates", {"sql": "SELECT y, n FROM gap_map"}), final(bad))
    ans = al.ask(Q, CFG, ctx, fake, "2026-12-19")["answer"]
    jsonschema.validate(ans, SCHEMA)
    assert (ans["refused"], ans["refusal_reason"], ans["answer_short"]) == (True, "invalid_output", "")


def _call(**fields: object) -> dict[str, Any]:
    """A tool-call message whose fields are given as the model sent them."""
    return {"content": "", "tool_calls": [fields]}


@pytest.mark.parametrize(
    "reply",
    [
        {"content": [{"type": "text", "text": "x"}]},
        {"content": '{"answer_short": ' + "9" * 5000 + "}"},
        {"content": '{"a": ' + "[" * 200_000 + "]" * 200_000 + "}"},
        {"content": json.dumps(GOOD | {"answer_short": "\ud800", "claims": []})},
        _call(id="t1", function={"name": "query_aggregates"}),
        _call(function={"name": "lookup_study", "arguments": "{}"}),
        _call(id="t1"),
        tool("query_aggregates", {"sql": "SELECT " + "+".join(["1"] * 900)}),
        "not a message",
    ],
    ids=[
        "content list",
        "huge integer",
        "deep nesting",
        "surrogate",
        "no arguments",
        "no id",
        "no function",
        "deep SQL",
        "text",
    ],
)
def test_a_malformed_reply_costs_one_question(
    ctx: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reply: Any
) -> None:
    """The batch answers the question before and the one after; the bad one is a refusal on disk."""

    def fake(_url: str, payload: dict[str, Any]) -> Any:
        return reply if payload["messages"][1]["content"] == "BAD" else final(GOOD | {"answer_short": "Yes."})

    monkeypatch.setattr(al, "chat", fake)
    monkeypatch.setattr(al, "connect", lambda _path: ctx["con"].cursor())
    qfile, out = tmp_path / "q.jsonl", tmp_path / "run" / "answers.jsonl"
    out.parent.mkdir()
    lines = [json.dumps({"id": f"q{i}", "question": q}) for i, q in enumerate(["a", "BAD", "c"])]
    qfile.write_text("\n".join(lines), encoding="utf-8")
    assert al.main([str(qfile), str(out), "--as-of", "2026-12-26"]) == 0
    answers = [json.loads(line)["answer"] for line in out.read_text(encoding="utf-8").splitlines()]
    assert [a["refusal_reason"] for a in answers] == [None, "invalid_output", None]


def test_a_surrogate_in_a_query_can_still_be_saved(
    ctx: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    replies = [tool("lookup_study", {"query": "\ud800"}), final(GOOD | {"answer_short": "Yes.", "claims": []})]
    monkeypatch.setattr(al, "chat", lambda _url, _payload: replies.pop(0))
    monkeypatch.setattr(al, "connect", lambda _path: ctx["con"].cursor())
    qfile, out = tmp_path / "q.jsonl", tmp_path / "run" / "answers.jsonl"
    out.parent.mkdir()
    qfile.write_text(json.dumps({"id": "q1", "question": "a"}), encoding="utf-8")
    assert al.main([str(qfile), str(out), "--as-of", "2026-12-26"]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["trace"]["C1"][1] == {"query": "\ud800"}


def test_a_refusal_with_an_invented_figure_keeps_its_reason_and_loses_its_text(ctx: dict[str, Any]) -> None:
    bad = {"refused": True, "refusal_reason": "causal", "claims": []}
    bad |= {"answer_short": "In fact 77.7% left.", "closest_honest_answer": "The count is 777."}
    ans = al.ask(Q, CFG, ctx, script(final(GOOD | bad))[1], "2026-12-26")["answer"]
    jsonschema.validate(ans, SCHEMA)
    assert (ans["refused"], ans["refusal_reason"]) == (True, "causal")
    assert (ans["answer_short"], ans["closest_honest_answer"]) == ("", None)


def test_a_refusal_may_repeat_the_number_of_the_question(ctx: dict[str, Any]) -> None:
    bad = {"refused": True, "refusal_reason": "out_of_scope", "claims": [], "answer_short": "No figures for 2030."}
    ans = al.ask(Q | {"question": "And in 2030?"}, CFG, ctx, script(final(GOOD | bad))[1], "2026-12-26")["answer"]
    assert ans["answer_short"] == "No figures for 2030."


def test_the_live_check_refuses_one_saved_answer_the_cost_of_allowing_copies_only() -> None:
    """Replay the answered development questions. The one refused is right, but adds up a total no query returned."""
    lines = Path("agent/questions_dev.jsonl").read_text(encoding="utf-8").splitlines()
    asked = {q["id"]: q["question"] for q in map(json.loads, lines)}
    refused = []
    for i in range(5):
        for line in Path(f"results/agent/dev-{i}/answers.jsonl").read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            answer = rec["answer"]
            if not answer["refused"] and not check_live(answer, rec["trace"], asked[answer["qid"]])[0]:
                refused.append((i, answer["qid"]))
    assert refused == [(0, "q049")]
