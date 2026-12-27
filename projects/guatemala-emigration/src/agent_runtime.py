"""The agent's runtime pieces: a loopback-only chat call, the tool dispatcher and the final-answer parser (M6 T-606)."""

import http.client
import json
import urllib.request
from typing import Any
from urllib.parse import urlparse

import duckdb

from src.agent_docs import lookup_study, scan_cell
from src.agent_tools import query_aggregates

LOOPBACK = {"127.0.0.1", "localhost", "::1"}
TIMEOUT_S = 600


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse every redirect: the endpoint was checked, the place it points to was not."""

    def redirect_request(self, *_args: object, **_kwargs: object) -> None:
        """Return None, so that urllib raises the redirect as an HTTPError."""


# No proxy either, whatever http_proxy or the system settings say: a question never leaves the machine.
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)


def check_endpoint(url: str) -> None:
    """Raise ValueError unless the endpoint is plain http on this machine."""
    parsed = urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in LOOPBACK:
        raise ValueError(f"endpoint must be http on loopback: {url}")


def chat(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    """POST one chat-completions request to a loopback endpoint; return the first choice's message.

    A reply that is no chat completion raises ConnectionError: the server failed, not the model's answer.
    """
    check_endpoint(url)
    req = urllib.request.Request(  # noqa: S310 - scheme and host checked above
        url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with OPENER.open(req, timeout=TIMEOUT_S) as resp:
            message: dict[str, Any] = json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]
    except (http.client.HTTPException, ValueError, KeyError, IndexError, TypeError) as e:
        raise ConnectionError(f"no chat completion in the reply: {type(e).__name__}") from e
    return message


def run_tool(name: str, arguments: str, ctx: dict[str, Any]) -> dict[str, Any]:
    """Run one tool call from its name and JSON arguments; a bad call returns {"error"} instead of raising."""
    try:
        args = json.loads(arguments or "{}")
    except (ValueError, TypeError, RecursionError):  # also an endless integer, or arguments that are not text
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
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError, duckdb.Error) as e:
        return {"error": f"bad arguments: {type(e).__name__}"}


def parse_final(content: str) -> dict[str, Any] | None:
    """Return the model's final answer: the JSON object from the first "{" to the last "}" of its text, or None."""
    text = content if isinstance(content, str) else ""
    start, end = text.find("{"), text.rfind("}")
    try:
        obj: dict[str, Any] = json.loads(text[start : end + 1])
    except (ValueError, RecursionError):
        return None
    return obj
