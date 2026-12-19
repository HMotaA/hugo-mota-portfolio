# Brief B-071: the agent's SQL tool, locked at the engine (exact-code brief, new file)

## Goal
Create `src/agent_tools.py` with exactly the code below. The tests in `tests/test_agent_tools.py` must pass. Do not
edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_agent_tools.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`,
  `config/`, `agent/`** or any other file in `src/`. The one function it imports, `check_rows(rows: list[dict]) ->
  list[str]` from `src/suppress.py`, returns the problems in a query result (an empty list when it is clean).
- **Never run the module from the command line and never run anything in the scripts folder**; the judge does.

## Context
M6 T-605. "Ask the study" answers questions with a local model that may write SQL. This module is its only door to
the data: it opens the published-tables database read-only with file access, extensions and settings locked at the
engine, refuses any query that is not a single SELECT or WITH over allow-listed tables, stops a query after 10
seconds, and refuses a result that would show a suppressed value. The rule fixes every detail, so this brief gives
the code itself.

## The file `src/agent_tools.py` (copy exactly)
```python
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
```

## Known pitfalls
- Keep the regular expressions exactly as written, including the raw-string prefixes.
- Keep the `# noqa: ANN401 - any SQL value` comment as written.
- The timeout test stops a slow query in about 0.2 seconds; never run a query of your own against a database.

## How to work
- Create the file with the write tool, then run the checks. Run commands from the current folder; don't `cd`. Keep
  your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/agent_tools.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/agent_tools.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/agent_tools.py && .venv/bin/python -m ruff check src/agent_tools.py tests/test_agent_tools.py && .venv/bin/python -m mypy --follow-imports=silent src/agent_tools.py && .venv/bin/python -m pytest -q tests/test_agent_tools.py tests/test_src_hygiene.py`
