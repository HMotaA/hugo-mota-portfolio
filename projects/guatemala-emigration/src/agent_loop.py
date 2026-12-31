"""The "Ask the study" loop: a local model, three tools, a JSON answer checked against the contract (M6 T-606)."""

import argparse
import hashlib
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import duckdb
import jsonschema
import yaml

from src.agent_live import check_live, drop_unbacked
from src.agent_runtime import chat, check_endpoint, parse_final, run_tool
from src.agent_tools import connect
from src.run_inputs import digest, guard

VALIDATOR = jsonschema.Draft202012Validator(
    json.loads(Path("contracts/answer.schema.json").read_text(encoding="utf-8"))
)
MODEL_FIELDS = ("language", "refused", "refusal_reason", "closest_honest_answer", "answer_short", "claims")
# What a malformed reply can raise on its way through the parser, the tools and the check
BAD_REPLY = (AttributeError, KeyError, TypeError, ValueError, OverflowError, RecursionError, duckdb.Error)
LIMIT_NOTE = {"error": "tool call limit reached; give your final answer now"}


def citation(cid: str, name: str, args: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """Return the contract citation for one tool result: a scanned cell, a document section or a table query."""
    if name == "scan_cell" and result.get("cells"):
        cell = result["cells"][0]
        locator = f"{cell['cuadro']}|{cell['muni_2002']}|{cell['variable'] if len(result['cells']) == 1 else '*'}"
        return {
            "id": cid,
            "kind": "scan_cell",
            "source": "INE 2002 report",
            "locator": locator,
            "page": cell["pagina_pdf"],
            "crop": None,
            "status": cell["estado"],
        }
    if name == "lookup_study":
        source = f"docs/{args['doc']}.md" if args.get("doc") else "docs/"
        locator = str(args.get("section") or args.get("query") or "index")
        return {
            "id": cid,
            "kind": "doc_section",
            "source": source,
            "locator": locator,
            "page": None,
            "crop": None,
            "status": None,
        }
    return {
        "id": cid,
        "kind": "table_row",
        "source": "published tables",
        "locator": str(args.get("sql", "")),
        "page": None,
        "crop": None,
        "status": None,
    }


def refusal(base: dict[str, Any], reason: str) -> dict[str, Any]:
    """Return an answer the loop refuses on the model's behalf (bad output, or no model to ask)."""
    return base | {
        "citations": [],
        "language": "en",
        "refused": True,
        "refusal_reason": reason,
        "closest_honest_answer": None,
        "answer_short": "",
        "claims": [],
    }


def finish(
    final: dict[str, Any] | None, base: dict[str, Any], calls: dict[str, Any], question: str = ""
) -> dict[str, Any]:
    """Return the checked answer: the model's fields on the base, citations built from the cited tool results.

    An answer whose short text holds a number no cited result backs is refused; a claim that does is only flagged,
    and a refusal or a closest honest answer that does loses its text (src/agent_live.py).
    """
    if final is None or set(final) - set(MODEL_FIELDS) or not VALIDATOR.is_valid(base | {"citations": []} | final):
        return refusal(base, "invalid_output")
    answer = base | final
    cited = {c for claim in answer["claims"] for c in claim["citation_ids"]} & set(calls)
    answer["citations"] = [citation(c, *calls[c]) for c in sorted(cited, key=lambda c: int(c[1:]))]
    backed, claims = check_live(answer, calls, question)
    drop_unbacked(answer, calls, question)
    json.dumps(answer, ensure_ascii=False).encode("utf-8")  # half a character (a lone surrogate) raises ValueError
    if not backed and not answer["refused"]:
        return refusal(base, "invalid_output")
    for claim, ok in zip(answer["claims"], claims, strict=True):
        claim["numbers_checked"] = ok
    return answer


def ask(
    question: dict[str, str],
    cfg: dict[str, Any],
    ctx: dict[str, Any],
    chat_fn: Callable[[dict[str, Any]], dict[str, Any]],
    as_of: str,
) -> dict[str, Any]:
    """Run one question through the model and its tools; return the answer, its trace and the model's last message.

    A model that asks for more tools than the limit gets LIMIT_NOTE and one last turn without tools. Until 2026-12-30
    the loop could end before the note was sent (docs/results-agent.md, section 2).
    """
    key = hashlib.sha256(f"{question['id']}|{question['question']}".encode()).hexdigest()[:16]
    calls: dict[str, Any] = {}
    base: dict[str, Any] = {
        "schema_version": "1.0",
        "answer_id": f"a-{key}",
        "qid": question["id"],
        "as_of": as_of,
        "pipeline": {"model": cfg["model"], "tool_calls": 0, "recorded": True},
    }
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": cfg["prompt"]},
        {"role": "user", "content": question["question"]},
    ]
    final = None
    last: dict[str, Any] = {}
    payload = {"model": cfg["model"], "temperature": cfg["temperature"], "messages": messages}
    tools = {"tools": cfg["tool_specs"]}
    try:
        for _ in range(cfg["max_tool_calls"] + 2):  # each turn uses a call or meets the limit, then the last turn
            msg = chat_fn(payload | tools)
            last = {"content": msg.get("content"), "tool_calls": msg.get("tool_calls")}
            if not msg.get("tool_calls") or not tools:
                final = parse_final(msg.get("content") or "")
                break
            messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": msg["tool_calls"]})
            for tc in msg["tool_calls"]:
                fn = tc["function"]
                out = LIMIT_NOTE
                if len(calls) < cfg["max_tool_calls"]:
                    cid = f"C{len(calls) + 1}"
                    out = {"citation_id": cid} | run_tool(fn["name"], fn["arguments"], ctx)
                    args = parse_final(fn["arguments"]) or {}
                    calls[cid] = (fn["name"], args, out)
                else:
                    tools = {}
                messages.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(out, default=str)})
        base["pipeline"]["tool_calls"] = len(calls)
        return {"answer": finish(final, base, calls, question["question"]), "trace": calls, "last_message": last}
    except OSError:
        reason = "generator_unavailable"
    except BAD_REPLY:
        reason = "invalid_output"
    base["pipeline"]["tool_calls"] = len(calls)
    return {"answer": refusal(base, reason), "trace": calls, "last_message": last}


def main(argv: list[str] | None = None) -> int:
    """Answer every question in a JSONL file not yet answered in the output file; print counts as JSON."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("questions")
    p.add_argument("out")
    p.add_argument("--as-of", required=True)
    a = p.parse_args(argv)
    cfg = yaml.safe_load(Path("config/agent.yaml").read_text(encoding="utf-8"))
    cfg |= yaml.safe_load(Path("config/agent_prompt.yaml").read_text(encoding="utf-8"))
    check_endpoint(cfg["endpoint"])  # a wrong setting stops the run; inside ask() it would count as a bad answer
    cfg["prompt"] = cfg["prompt"].replace("{catalog}", cfg["catalog"])
    out = Path(a.out)
    tables = [digest(Path(t["path"])) for t in cfg["allowed_tables"]]
    given = {"questions": Path(a.questions), "config": cfg, "tables": tables, "as_of": a.as_of}
    guard(out.parent, out.name, f"{out.stem}.inputs.json", **given)
    done = (
        {json.loads(line)["answer"]["qid"] for line in out.read_text(encoding="utf-8").splitlines()}
        if out.exists()
        else set()
    )
    con = connect(cfg["aggregates_db"])
    ctx = {
        "con": con,
        "allowed": {t["name"] for t in cfg["allowed_tables"]},
        "row_limit": cfg["row_limit"],
        "root": ".",
    }
    questions = [json.loads(line) for line in Path(a.questions).read_text(encoding="utf-8").splitlines()]
    answered = 0
    with out.open("a", encoding="utf-8", errors="backslashreplace") as f:  # a lone surrogate stays a JSON escape
        for q in questions:
            if q["id"] in done:
                continue
            answered += 1
            rec = ask(q, cfg, ctx, lambda payload: chat(cfg["endpoint"], payload), a.as_of)
            f.write(json.dumps(rec, default=str, ensure_ascii=False) + "\n")
            f.flush()
    con.close()
    sys.stdout.write(
        json.dumps({"questions": len(questions), "answered": answered, "skipped": len(questions) - answered}) + "\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
