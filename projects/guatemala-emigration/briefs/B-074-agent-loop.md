# Brief B-074: the "Ask the study" loop (exact-code brief, new file)

## Goal
Create `src/agent_loop.py` with exactly the code below. The tests in `tests/test_agent_loop.py` must pass. Do not
edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_agent_loop.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`,
  `config/`, `agent/`** or any other file in `src/`. The module imports functions that already exist: `check(answer,
  results)` from `src/agent_check.py` (returns a dict whose "claims" is one True or False per claim), `chat(url,
  payload)`, `parse_final(content)` and `run_tool(name, arguments, ctx)` from `src/agent_runtime.py`, and
  `connect(db_path)` from `src/agent_tools.py`.
- **Never run the module and never run anything in the scripts folder**; the judge does. Never call LM Studio.

## Context
M6 T-606. The loop sends a question to the local model with the three tool descriptions, runs each tool call it
asks for (at most `max_tool_calls`; each result gets a citation id C1, C2, ...), and reads its final JSON. The loop
owns the answer's id, question id, date and pipeline fields; the model may only write the six fields in
`MODEL_FIELDS`. Anything else, or JSON that breaks the answer contract, becomes a refusal with reason
"invalid_output". Citations are built by the loop from the tool calls the claims cite, and each claim gets
`numbers_checked` from the number checker. The rule fixes every detail, so this brief gives the code itself.

## The file `src/agent_loop.py` (copy exactly)
```python
"""The "Ask the study" loop: a local model, three tools, a JSON answer checked against the contract (M6 T-606)."""

import argparse
import hashlib
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import jsonschema
import yaml

from src.agent_check import check
from src.agent_runtime import chat, parse_final, run_tool
from src.agent_tools import connect

VALIDATOR = jsonschema.Draft202012Validator(
    json.loads(Path("contracts/answer.schema.json").read_text(encoding="utf-8"))
)
MODEL_FIELDS = ("language", "refused", "refusal_reason", "closest_honest_answer", "answer_short", "claims")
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


def finish(final: dict[str, Any] | None, base: dict[str, Any], calls: dict[str, Any]) -> dict[str, Any]:
    """Return the checked answer: the model's fields on the base, citations built from the cited tool results."""
    if final is None or set(final) - set(MODEL_FIELDS) or not VALIDATOR.is_valid(base | {"citations": []} | final):
        return refusal(base, "invalid_output")
    answer = base | final
    cited = {c for claim in answer["claims"] for c in claim["citation_ids"]} & set(calls)
    answer["citations"] = [citation(c, *calls[c]) for c in sorted(cited, key=lambda c: int(c[1:]))]
    result = check(answer, {cid: call[2] for cid, call in calls.items()})
    for claim, ok in zip(answer["claims"], result["claims"], strict=True):
        claim["numbers_checked"] = ok
    return answer


def ask(
    question: dict[str, str],
    cfg: dict[str, Any],
    ctx: dict[str, Any],
    chat_fn: Callable[[dict[str, Any]], dict[str, Any]],
    as_of: str,
) -> dict[str, Any]:
    """Run one question through the model and its tools; return the answer and its trace."""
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
    try:
        for _ in range(cfg["max_tool_calls"] + 1):
            msg = chat_fn(
                {
                    "model": cfg["model"],
                    "temperature": cfg["temperature"],
                    "messages": messages,
                    "tools": cfg["tool_specs"],
                }
            )
            if not msg.get("tool_calls"):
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
                messages.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(out, default=str)})
    except OSError:
        base["pipeline"]["tool_calls"] = len(calls)
        return {"answer": refusal(base, "generator_unavailable"), "trace": calls}
    base["pipeline"]["tool_calls"] = len(calls)
    return {"answer": finish(final, base, calls), "trace": calls}


def main(argv: list[str] | None = None) -> int:
    """Answer every question in a JSONL file not yet answered in the output file; print counts as JSON."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("questions")
    p.add_argument("out")
    p.add_argument("--as-of", required=True)
    a = p.parse_args(argv)
    cfg = yaml.safe_load(Path("config/agent.yaml").read_text(encoding="utf-8"))
    cfg |= yaml.safe_load(Path("config/agent_prompt.yaml").read_text(encoding="utf-8"))
    cfg["prompt"] = cfg["prompt"].replace("{catalog}", cfg["catalog"])
    out = Path(a.out)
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
    with out.open("a", encoding="utf-8") as f:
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
```

## Known pitfalls
- `refusal` and `finish` return new dictionaries built with `|`; keep them as written.
- Sort citations by their number (`int(c[1:])`), not as text: "C10" comes after "C2".
- The output goes through `sys.stdout.write`, not `print`.

## How to work
- Create the file with the write tool, then run the checks. Run commands from the current folder; don't `cd`. Keep
  your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/agent_loop.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/agent_loop.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/agent_loop.py && .venv/bin/python -m ruff check src/agent_loop.py tests/test_agent_loop.py && .venv/bin/python -m mypy --follow-imports=silent src/agent_loop.py && .venv/bin/python -m pytest -q tests/test_agent_loop.py tests/test_src_hygiene.py`
