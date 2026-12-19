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
