"""The agent's query tool: read-only SQL over the published-tables database, locked at the engine (M6 T-605)."""

import json
import math
import re
import threading
from decimal import Decimal
from typing import Any

import duckdb

from src.suppress import check_rows

FORBIDDEN = re.compile(
    r"\b(copy|attach|detach|install|load|pragma|set|reset|create|insert|update|delete|drop|alter|export|import|"
    r"call|checkpoint|vacuum|use|current_setting)\b|read_\w+|glob\s*\(|\w+_scan\s*\(|getenv\s*\(",
    re.IGNORECASE,
)
OTHER_SOURCES = {"TABLE_FUNCTION", "SHOW_REF", "PIVOT"}
MAX_BYTES = 100_000  # ten times the largest result of the saved development runs (9,838)
TIMEOUT_S = 10.0


def plain(value: Any) -> Any:  # noqa: ANN401 - any SQL value
    """Return a JSON-ready value: Decimal as float, NaN and infinity as None, anything else unchanged."""
    if isinstance(value, Decimal):
        value = float(value)
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def connect(db_path: str) -> duckdb.DuckDBPyConnection:
    """Open the database read-only with external access, extensions and settings locked."""
    con = duckdb.connect(
        db_path,
        read_only=True,
        config={
            "enable_external_access": False,
            "autoinstall_known_extensions": False,
            "autoload_known_extensions": False,
            "allow_community_extensions": False,
            "threads": 2,
            "memory_limit": "1GB",
            "max_temp_directory_size": "1GB",
        },
    )
    con.execute("SET lock_configuration = true")
    return con


def parse_sql(sql: str) -> dict[str, Any] | None:
    """Return DuckDB's own syntax tree of one SELECT statement, or None when it can't be parsed as one."""
    with duckdb.connect(":memory:", config={"enable_external_access": False}) as con:
        row = con.execute("SELECT json_serialize_sql(?::VARCHAR)", [sql]).fetchone()
    tree: dict[str, Any] = json.loads(row[0]) if row else {"error": True}
    return None if tree["error"] else tree


def sources(node: object, scope: frozenset[str] = frozenset()) -> list[str]:
    """Return every table the tree reads that is not a WITH name in scope, and every other source as "name()"."""
    if isinstance(node, list):
        return [s for v in node for s in sources(v, scope)]
    if not isinstance(node, dict):
        return []
    out = []
    for cte in (node.get("cte_map") or {}).get("map", []):
        name, body = cte["key"].lower(), cte["value"]
        recursive = '"RECURSIVE_CTE_NODE"' in json.dumps(body)
        out += sources(body, scope | {name} if recursive else scope)
        scope |= {name}
    if node.get("type") == "BASE_TABLE":
        path = [p for p in (node.get("catalog_name"), node.get("schema_name"), node["table_name"]) if p]
        if len(path) > 1 or path[0].lower() not in scope:
            out.append(".".join(path))
    elif node.get("type") in OTHER_SOURCES:
        out.append(f"{(node.get('function') or {}).get('function_name') or node['type'].lower()}()")
    return out + [s for k, v in node.items() if k != "cte_map" for s in sources(v, scope)]


def sql_literals(sql: str) -> set[float] | None:
    """Return the numbers the SQL spells out; None when it can't be parsed or computes one from constants alone.

    A result cell equal to one of them may be an echo of the query, so it is no evidence for an answer.
    """
    tree = parse_sql(sql.strip().rstrip(";"))
    found: set[float] = set()

    def visit(node: object) -> bool:
        """Collect the literals below a node; return True when it reads a column, a star, a subquery or a count."""
        if isinstance(node, list):
            return any([visit(v) for v in node])
        if not isinstance(node, dict):
            return False
        if node.get("type") == "VALUE_CONSTANT":
            text = re.sub(r"(?<=\d),(?=\d{3})", "", str(node["literal"].get("text")))
            for n in re.findall(r"(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?", text):
                found.update((float(n), -float(n)))
        below = any([visit(v) for v in node.values()])
        if node.get("class") == "FUNCTION" and node["arguments"] and not below:
            raise ValueError("a function of constants alone")
        return below or node.get("class") in {"COLUMN_REF", "STAR", "SUBQUERY"} or node.get("arguments") == []

    try:
        if tree is None:
            return None
        visit(tree)
    except ValueError:
        return None
    return found


def validate_sql(sql: str, allowed: set[str]) -> str | None:
    """Return why the query is refused, or None: one SELECT or WITH statement over allow-listed tables only."""
    text = sql.strip().rstrip(";").strip()
    if not text:
        return "empty query"
    if ";" in text:
        return "one statement only"
    if not re.match(r"(?is)^(select|with)\b", text):
        return "only SELECT or WITH queries"
    if FORBIDDEN.search(text):
        return "keyword or function not allowed"
    tree = parse_sql(text)
    if tree is None:
        return "not a query DuckDB can read"
    return next((f"table not allowed: {s}" for s in sources(tree) if s.lower() not in allowed), None)


def query_aggregates(con: duckdb.DuckDBPyConnection, sql: str, allowed: set[str], row_limit: int) -> dict[str, Any]:
    """Run a validated query; return {"columns", "rows", "truncated"} or {"error"}; rows pass suppress.check_rows."""
    reason = validate_sql(sql, allowed)
    if reason:
        return {"error": f"refused: {reason}"}
    timer = threading.Timer(TIMEOUT_S, con.interrupt)
    timer.start()
    try:
        cur = con.execute(sql.strip().rstrip(";"))
        columns = [d[0] for d in cur.description]
        raw: list[tuple[Any, ...]] = []
        size = 0
        while len(raw) <= row_limit and (r := cur.fetchone()) is not None:
            raw.append(r)
            size += sum(len(str(v).encode("utf-8", "replace")) for v in r)
            if size > MAX_BYTES:
                return {"error": f"refused: the result is over {MAX_BYTES} bytes; select fewer columns or rows"}
    except duckdb.Error as e:
        return {"error": f"query failed: {type(e).__name__}"}
    finally:
        timer.cancel()
    rows = [{c: plain(v) for c, v in zip(columns, r, strict=True)} for r in raw[:row_limit]]
    if check_rows([{c.lower(): v for c, v in r.items()} for r in rows]):
        return {"error": "refused: the result would show a suppressed value"}
    return {"columns": columns, "rows": rows, "truncated": len(raw) > row_limit}
