"""Tests for src/agent_runtime.py (M6 T-606, B-073): loopback-only chat, tool dispatch and the final-answer parser."""

import json
import os
import subprocess
import sys
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import duckdb
import pytest

from src import agent_runtime as ar
from src.agent_tools import connect


class _Stub(BaseHTTPRequestHandler):
    """A local chat-completions stub that records the request and answers with one tool call."""

    seen: list[dict[str, Any]] = []  # noqa: RUF012 - shared by the test on purpose

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _Stub.seen.append({"path": self.path, "body": body})
        out = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {"id": "t1", "type": "function", "function": {"name": "lookup_study", "arguments": "{}"}}
                        ],
                    }
                }
            ]
        }
        data = json.dumps(out).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_args: object) -> None:
        """Keep test output quiet."""


@pytest.fixture
def stub() -> Iterator[str]:
    server = HTTPServer(("127.0.0.1", 0), _Stub)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    _Stub.seen.clear()
    yield f"http://127.0.0.1:{server.server_address[1]}/v1"
    server.shutdown()


def test_chat_posts_to_the_local_endpoint(stub: str) -> None:
    msg = ar.chat(stub, {"model": "m", "messages": [{"role": "user", "content": "hola"}]})
    assert msg["tool_calls"][0]["function"]["name"] == "lookup_study"
    assert _Stub.seen == [
        {"path": "/v1/chat/completions", "body": {"model": "m", "messages": [{"role": "user", "content": "hola"}]}}
    ]


@pytest.mark.parametrize(
    "url",
    [
        "https://127.0.0.1:1234/v1",
        "http://10.0.0.5:1234/v1",
        "http://api.example.com/v1",
        "http://127.0.0.1.example.com/v1",
        "file:///etc/hosts",
        "http://192.168.1.2/v1",
    ],
)
def test_chat_refuses_anything_but_http_on_loopback(url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    def no_network(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("a request left the machine")

    monkeypatch.setattr(ar.OPENER, "open", no_network)
    with pytest.raises(ValueError, match="endpoint must be http on loopback"):
        ar.chat(url, {"model": "m", "messages": []})


@pytest.fixture
def ctx(tmp_path: Path) -> Iterator[dict[str, Any]]:
    db = tmp_path / "agg.duckdb"
    con = duckdb.connect(str(db))
    con.execute(
        "CREATE TABLE municipios AS SELECT 101 AS muni_2002, 'Guatemala' AS municipio, 'Guatemala' AS departamento"
    )
    con.execute(
        "CREATE TABLE censo2002 AS SELECT 101 AS muni_2002, 'A1' AS cuadro, 'hombres' AS variable,"
        " 444429.0 AS valor, 68 AS pagina_pdf, 'verificado' AS estado"
    )
    con.close()
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "data-card.md").write_text("## Sources\n\nINE.\n", encoding="utf-8")
    c = connect(str(db))
    yield {"con": c, "allowed": {"municipios", "censo2002"}, "row_limit": 50, "root": str(tmp_path)}
    c.close()


def test_run_tool_dispatches_each_tool(ctx: dict[str, Any]) -> None:
    q = ar.run_tool("query_aggregates", '{"sql": "SELECT municipio FROM municipios"}', ctx)
    assert q == {"columns": ["municipio"], "rows": [{"municipio": "Guatemala"}], "truncated": False}
    assert ar.run_tool("lookup_study", '{"doc": "data-card", "section": "sources"}', ctx)["text"] == "INE."
    assert ar.run_tool("lookup_study", "", ctx) == {"docs": ["data-card"]}
    cell = ar.run_tool("scan_cell", '{"cuadro": "A1", "muni_2002": "101", "variable": "hombres"}', ctx)
    assert cell["cells"][0]["valor"] == 444429.0


@pytest.mark.parametrize(
    ("name", "arguments", "error"),
    [
        ("query_aggregates", "{not json", "arguments are not valid JSON"),
        ("query_aggregates", "[1, 2]", "arguments must be a JSON object"),
        ("query_aggregates", "{}", "bad arguments: KeyError"),
        ("scan_cell", '{"cuadro": "A1", "muni_2002": "abc"}', "bad arguments: ValueError"),
        ("scan_cell", '{"cuadro": "A1", "muni_2002": Infinity}', "bad arguments: OverflowError"),
        ("scan_cell", '{"cuadro": "A1", "muni_2002": 1' + "0" * 60 + "}", "bad arguments: InvalidInputException"),
        ("scan_cell", '{"cuadro": "A1", "muni_2002": ' + "9" * 5000 + "}", "arguments are not valid JSON"),
        ("lookup_study", '{"query": 5}', "bad arguments: AttributeError"),
        ("shell", '{"cmd": "ls"}', "unknown tool: shell"),
    ],
)
def test_run_tool_turns_bad_calls_into_errors(ctx: dict[str, Any], name: str, arguments: str, error: str) -> None:
    assert ar.run_tool(name, arguments, ctx) == {"error": error}


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ('{"refused": false, "answer_short": "x"}', {"refused": False, "answer_short": "x"}),
        ('```json\n{"refused": true}\n```', {"refused": True}),
        ('Here is my answer:\n{"a": {"b": 1}}\nThanks.', {"a": {"b": 1}}),
        ("no json here", None),
        ("{broken", None),
        ("[1, 2]", None),
        ("", None),
    ],
)
def test_parse_final(content: str, expected: dict[str, Any] | None) -> None:
    assert ar.parse_final(content) == expected


def test_arguments_that_are_not_text_are_an_error(ctx: dict[str, Any]) -> None:
    arguments: Any = {"sql": "SELECT 1"}
    assert ar.run_tool("query_aggregates", arguments, ctx) == {"error": "arguments are not valid JSON"}


def _serve(
    status: int, headers: dict[str, str], body: bytes, length: int | None = None
) -> tuple[HTTPServer, list[str]]:
    """Start a loopback server that gives one fixed answer; return it with the list of requests it saw."""
    seen: list[str] = []

    class Fixed(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            seen.append(f"{self.command} {self.path}")
            self.send_response(status)
            for k, v in {**headers, "Content-Length": str(length or len(body))}.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        do_GET = do_POST  # noqa: N815 - the name http.server calls

        def log_message(self, *_args: object) -> None:
            """Keep test output quiet."""

    server = HTTPServer(("127.0.0.1", 0), Fixed)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, seen


def test_chat_uses_no_proxy(stub: str) -> None:
    """In a fresh Python, because urllib reads http_proxy once: the call reaches the endpoint, not the proxy."""
    proxy, seen = _serve(200, {}, b'{"choices": [{"message": {"content": "from the proxy"}}]}')
    address = f"http://127.0.0.1:{proxy.server_address[1]}"
    env = {k: v for k, v in os.environ.items() if k.lower() != "no_proxy"} | {"http_proxy": address}
    code = "import sys; from src.agent_runtime import chat; print(chat(sys.argv[1], {}))"
    out = subprocess.run([sys.executable, "-c", code, stub], env=env, capture_output=True, text=True, check=True)  # noqa: S603
    proxy.shutdown()
    assert seen == []
    assert "lookup_study" in out.stdout


def test_chat_follows_no_redirect(stub: str) -> None:
    server, seen = _serve(302, {"Location": stub + "/elsewhere"}, b"")
    with pytest.raises(OSError, match="302"):
        ar.chat(f"http://127.0.0.1:{server.server_address[1]}/v1", {})
    server.shutdown()
    assert seen == ["POST /v1/chat/completions"]
    assert _Stub.seen == []


@pytest.mark.parametrize("body", [b'{"error": "crashed"}', b"<html>", b"[]", b'{"choices": []}'])
def test_a_reply_that_is_no_completion_is_a_server_failure(body: bytes) -> None:
    server, _ = _serve(200, {}, body)
    with pytest.raises(ConnectionError, match="no chat completion"):
        ar.chat(f"http://127.0.0.1:{server.server_address[1]}/v1", {})
    server.shutdown()


def test_a_connection_cut_short_is_a_server_failure() -> None:
    """The server promises 99 bytes and sends 2: http.client raises IncompleteRead, which is no OSError."""
    server, _ = _serve(200, {}, b"{}", length=99)
    with pytest.raises(ConnectionError, match="IncompleteRead"):
        ar.chat(f"http://127.0.0.1:{server.server_address[1]}/v1", {})
    server.shutdown()


def test_an_answer_that_is_not_text_is_no_answer() -> None:
    parts: Any = [{"type": "text", "text": "{}"}]
    assert ar.parse_final(parts) is None
