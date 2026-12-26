"""The agent's query tool: read-only SQL over the published-tables database, locked at the engine (M6 T-605)."""

import math
import re
import threading
from decimal import Decimal
from typing import Any

import duckdb

from src.suppress import check_rows

FORBIDDEN = re.compile(
    r"\b(copy|attach|detach|install|load|pragma|set|reset|create|insert|update|delete|drop|alter|export|import|"
    r"call|checkpoint|vacuum|use)\b|read_\w+|glob\s*\(|\w+_scan\s*\(|getenv\s*\(",
    re.IGNORECASE,
)
TABLE_REF = re.compile(r"\b(?:from|join)\s+([A-Za-z_][\w.]*)", re.IGNORECASE)
CTE_NAME = re.compile(r"(?:\bwith|,)\s*([A-Za-z_]\w*)\s+as\s*\(", re.IGNORECASE)
TIMEOUT_S = 10.0


def plain(value: Any) -> Any:  # noqa: ANN401 - any SQL value
    """Return a JSON-ready value: Decimal as float, NaN as None, anything else unchanged."""
    if isinstance(value, Decimal):
        value = float(value)
    if isinstance(value, float) and math.isnan(value):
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
    ctes = {m.lower() for m in CTE_NAME.findall(text)}
    for name in TABLE_REF.findall(text):
        if name.lower() not in allowed and name.lower() not in ctes:
            return f"table not allowed: {name}"
    return None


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
        raw = cur.fetchmany(row_limit + 1)
    except duckdb.Error as e:
        return {"error": f"query failed: {type(e).__name__}"}
    finally:
        timer.cancel()
    rows = [{c: plain(v) for c, v in zip(columns, r, strict=True)} for r in raw[:row_limit]]
    if check_rows(rows):
        return {"error": "refused: the result would show a suppressed value"}
    return {"columns": columns, "rows": rows, "truncated": len(raw) > row_limit}
