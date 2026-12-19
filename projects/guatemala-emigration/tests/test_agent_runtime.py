"""Tests for src/agent_runtime.py (M6 T-606, B-073): loopback-only chat, tool dispatch and the final-answer parser."""

import json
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

    monkeypatch.setattr(ar.urllib.request, "urlopen", no_network)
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
