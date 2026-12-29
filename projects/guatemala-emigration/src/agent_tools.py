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
    r"call|checkpoint|vacuum|use)\b|read_\w+|glob\s*\(|\w+_scan\s*\(|getenv\s*\(",
    re.IGNORECASE,
)
# The only functions a query may call. None makes a value much longer than what it reads, as repeat, replace or || can:
# such a value passes memory_limit before MAX_BYTES sees it.
FUNCTION_NAMES = """
count_star count count_if sum avg min max median mode any_value first arg_min arg_max min_by max_by bool_and
bool_or stddev stddev_samp stddev_pop variance var_samp var_pop corr quantile_cont quantile_disc row_number rank
dense_rank percent_rank cume_dist ntile lag lead first_value last_value + - * / // % ** ^ abs round floor ceil
ceiling trunc sqrt exp ln log log10 power pow sign greatest least ~~ ~~* !~~ !~~* if nullif isnan date_part
lower upper trim length substr substring strip_accents starts_with contains
"""
FUNCTIONS = frozenset(FUNCTION_NAMES.split())
OTHER_SOURCES = ("TABLE_FUNCTION", "SHOW_REF")
NESTED = {"list", "array", "map", "struct", "union"}
# the parts of a query that choose rows; a number there is not one the query shows
CONDITIONS = {"where_clause", "having", "qualify", "condition", "modifiers", "group_expressions", "filter"}
MAX_BYTES = (
    100_000  # of JSON, as the model is sent it: ten times the largest result of the saved development runs (9,838)
)
TIMEOUT_S = 10.0


def plain(value: Any) -> Any:  # noqa: ANN401 - any SQL value
    """Return a JSON-ready value: Decimal as float, NaN and infinity as None, a date or any other type as text."""
    if isinstance(value, Decimal):
        value = float(value)
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value if value is None or isinstance(value, bool | int | float | str) else str(value)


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


def own_source(node: dict[str, Any], scope: frozenset[str]) -> list[str]:
    """Return what one node of the tree itself reads: a table outside the WITH names in scope, a sample, a function."""
    kind = node.get("type")
    if kind in OTHER_SOURCES:
        return [f"{(node.get('function') or {}).get('function_name') or str(kind).lower()}()"]
    if kind != "BASE_TABLE":
        return []
    path = [p for p in (node.get("catalog_name"), node.get("schema_name"), node["table_name"]) if p]
    table = [".".join(path)] if len(path) > 1 or path[0].lower() not in scope else []
    return table + (["a random sample"] if node.get("sample") else [])


def sources(node: object, scope: frozenset[str] = frozenset()) -> list[str]:
    """Return every table the tree reads that is not a WITH name in scope, and every other source as "name()".

    A WITH name is in scope after its own definition; a recursive one also in its second half, never in its first.
    """
    if isinstance(node, list):
        return [s for v in node for s in sources(v, scope)]
    if not isinstance(node, dict):
        return []
    out = []
    for cte in (node.get("cte_map") or {}).get("map", []):
        out += sources(cte["value"], scope)
        scope |= {cte["key"].lower()}
    out += own_source(node, scope)
    inner = scope | {node["cte_name"].lower()} if node.get("type") == "RECURSIVE_CTE_NODE" else scope
    parts = [(v, inner if k == "right" else scope) for k, v in node.items() if k != "cte_map"]
    return out + [s for v, names in parts for s in sources(v, names)]


def functions(node: object) -> set[str]:
    """Return the name of every function and operator the tree calls (the parser writes them in lower case)."""
    if isinstance(node, list):
        return {f for v in node for f in functions(v)}
    if not isinstance(node, dict):
        return set()
    own = {node["function_name"]} if node.get("class") in {"FUNCTION", "WINDOW"} else set()
    return own.union(*(functions(v) for v in node.values()))


def sql_literals(sql: str) -> set[float] | None:
    """Return the numbers the SQL can show as its own: those outside its conditions (CONDITIONS).

    A result cell equal to one of them may be an echo of the query, so it is no evidence for an answer. None when the
    SQL can't be parsed, or shows a function of constants alone (`70 + 7.7`), whose value this does not work out.
    """
    tree = parse_sql(sql.strip().rstrip(";"))
    found: set[float] = set()

    def visit(node: object, shown: bool = True) -> bool:
        """Collect the literals shown below a node; return True when it reads a column, a star or a count."""
        if isinstance(node, list):
            return any([visit(v, shown) for v in node])
        if not isinstance(node, dict):
            return False
        if shown and node.get("type") == "VALUE_CONSTANT":
            text = re.sub(r"(?<=\d),(?=\d{3})", "", str(node["literal"].get("text")))
            for n in re.findall(r"(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?", text):
                found.update((float(n), -float(n)))
        below = any([visit(v, shown and k not in CONDITIONS) for k, v in node.items()])
        if shown and node.get("class") == "FUNCTION" and node["arguments"] and not below:
            raise ValueError("a function of constants alone")
        return below or node.get("class") in {"COLUMN_REF", "STAR"} or node.get("arguments") == []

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
    reasons = [f"table not allowed: {s}" for s in sources(tree) if s.lower() not in allowed]
    reasons += [f"function not allowed: {f}" for f in sorted(functions(tree) - FUNCTIONS)]
    return reasons[0] if reasons else None


class SizeError(ValueError):
    """A result with more bytes than a tool may give."""


def read_rows(cur: duckdb.DuckDBPyConnection, columns: list[str], row_limit: int) -> tuple[list[dict[str, Any]], bool]:
    """Return at most row_limit rows and whether more were left; raise SizeError past MAX_BYTES of JSON."""
    rows: list[dict[str, Any]] = []
    size = len(json.dumps(columns))
    while (r := cur.fetchone()) is not None and len(rows) < row_limit:
        rows.append({c: plain(v) for c, v in zip(columns, r, strict=True)})
        size += len(json.dumps(rows[-1]))
        if size > MAX_BYTES:
            raise SizeError(f"the result is over {MAX_BYTES} bytes; select fewer columns or rows")
    return rows, r is not None


def query_aggregates(con: duckdb.DuckDBPyConnection, sql: str, allowed: set[str], row_limit: int) -> dict[str, Any]:
    """Run a validated query; return {"columns", "rows", "truncated"} or {"error"}; rows pass suppress.check_rows."""
    reason = validate_sql(sql, allowed)
    if reason:
        return {"error": f"refused: {reason}"}
    timer = threading.Timer(TIMEOUT_S, con.interrupt)
    timer.start()
    try:
        cur = con.execute(sql.strip().rstrip(";"))
        if any(d[1].id in NESTED for d in cur.description):
            return {"error": "refused: select plain columns, not lists, maps or structs"}
        columns = [d[0] for d in cur.description]
        rows, truncated = read_rows(cur, columns, row_limit)
    except SizeError as e:
        return {"error": f"refused: {e}"}
    except duckdb.Error as e:
        return {"error": f"query failed: {type(e).__name__}"}
    finally:
        timer.cancel()
    if check_rows([{c.lower(): v for c, v in r.items()} for r in rows]):
        return {"error": "refused: the result would show a suppressed value"}
    return {"columns": columns, "rows": rows, "truncated": truncated}
