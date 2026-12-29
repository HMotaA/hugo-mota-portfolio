# Brief B-073: the agent's runtime pieces (exact-code brief, new file)

## Goal
Create `src/agent_runtime.py` with exactly the code below. The tests in `tests/test_agent_runtime.py` must pass. Do
not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_agent_runtime.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`,
  `config/`, `agent/`** or any other file in `src/`. It imports three functions that already exist:
  `query_aggregates(con, sql, allowed, row_limit)` from `src/agent_tools.py`, and `lookup_study(root, doc, section,
  query)` and `scan_cell(con, cuadro, muni_2002, variable)` from `src/agent_docs.py`; each returns a dict.
- **Never run the module and never run anything in the scripts folder**; the judge does.

## Context
M6 T-606. Three small pieces of the "Ask the study" loop: a chat call that only talks to a model on this machine
(http on 127.0.0.1, localhost or ::1), a dispatcher that turns one tool call from the model into a tool result (a bad
call becomes an error the model can read, never an exception), and a parser that reads the model's final JSON
answer from its text. The rule fixes every detail, so this brief gives the code itself.

## The file `src/agent_runtime.py` (copy exactly)
```python
"""The agent's runtime pieces: a loopback-only chat call, the tool dispatcher and the final-answer parser (M6 T-606)."""

import json
import urllib.request
from typing import Any
from urllib.parse import urlparse

from src.agent_docs import lookup_study, scan_cell
from src.agent_tools import query_aggregates

LOOPBACK = {"127.0.0.1", "localhost", "::1"}
TIMEOUT_S = 600


def chat(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    """POST one chat-completions request to a loopback endpoint; return the first choice's message."""
    parsed = urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in LOOPBACK:
        raise ValueError(f"endpoint must be http on loopback: {url}")
    req = urllib.request.Request(  # noqa: S310 - scheme and host checked above
        url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:  # noqa: S310 - scheme and host checked above
        body = json.loads(resp.read().decode("utf-8"))
    message: dict[str, Any] = body["choices"][0]["message"]
    return message


def run_tool(name: str, arguments: str, ctx: dict[str, Any]) -> dict[str, Any]:
    """Run one tool call from its name and JSON arguments; a bad call returns {"error"} instead of raising."""
    try:
        args = json.loads(arguments or "{}")
    except json.JSONDecodeError:
        return {"error": "arguments are not valid JSON"}
    if not isinstance(args, dict):
        return {"error": "arguments must be a JSON object"}
    tools = {
        "query_aggregates": lambda: query_aggregates(ctx["con"], str(args["sql"]), ctx["allowed"], ctx["row_limit"]),
        "lookup_study": lambda: lookup_study(ctx["root"], args.get("doc"), args.get("section"), args.get("query")),
        "scan_cell": lambda: scan_cell(ctx["con"], str(args["cuadro"]), int(args["muni_2002"]), args.get("variable")),
    }
    if name not in tools:
        return {"error": f"unknown tool: {name}"}
    try:
        return tools[name]()
    except (KeyError, TypeError, ValueError) as e:
        return {"error": f"bad arguments: {type(e).__name__}"}


def parse_final(content: str) -> dict[str, Any] | None:
    """Return the model's final answer: the JSON object from the first "{" to the last "}" of its text, or None."""
    text = content or ""
    start, end = text.find("{"), text.rfind("}")
    try:
        obj: dict[str, Any] = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
    return obj
```

## Known pitfalls
- Keep both `# noqa: S310 - scheme and host checked above` comments as written.
- The tests start a small local server on 127.0.0.1; never call LM Studio or any other server yourself.

## How to work
- Create the file with the write tool, then run the checks. Run commands from the current folder; don't `cd`. Keep
  your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/agent_runtime.py`. Never create
  a test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/agent_runtime.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/agent_runtime.py && .venv/bin/python -m ruff check src/agent_runtime.py tests/test_agent_runtime.py && .venv/bin/python -m mypy --follow-imports=silent src/agent_runtime.py && .venv/bin/python -m pytest -q tests/test_agent_runtime.py tests/test_src_hygiene.py`
