"""Tests for src/agent_tools.py (M6 T-605, B-071): the agent's SQL tool, locked at the engine and by a validator.

Ported from the old app's tests/test_nl_query_safety.py (Portafolio-Ideas): reads outside the data, a same-prefix
sibling folder, frozen settings, write and DDL keywords inside a condition, and reads through validated SQL.
"""

from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest
import yaml

from src import agent_tools as at
from src.publish_aggregates import build

ALLOWED = {"gap_map", "municipios"}


@pytest.fixture
def db(tmp_path: Path) -> str:
    """A small database with two allowed tables and one that is not allowed."""
    p = tmp_path / "data" / "agg.duckdb"
    p.parent.mkdir()
    con = duckdb.connect(str(p))
    con.execute(
        "CREATE TABLE gap_map AS SELECT * FROM (VALUES (101, 120, 5000, 0.024), (102, NULL, 600, NULL))"
        " t(muni_2002, y, n, observado)"
    )
    con.execute(
        "CREATE TABLE municipios AS SELECT * FROM (VALUES (101, 'Guatemala'), (102, 'Santa Catarina Pinula'))"
        " t(muni_2002, municipio)"
    )
    con.execute("CREATE TABLE crudos AS SELECT * FROM (VALUES (101, 3, 5000)) t(muni_2002, y, n)")
    con.close()
    (tmp_path / "secret.txt").write_text("canary-outside", encoding="utf-8")
    sib = tmp_path / "data_sibling"
    sib.mkdir()
    (sib / "secret.csv").write_text("a\ncanary-sibling\n", encoding="utf-8")
    return str(p)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM gap_map",
        "select muni_2002, observado from gap_map where y is not null;",
        "SELECT m.municipio, g.observado FROM gap_map g JOIN municipios m ON m.muni_2002 = g.muni_2002",
        "WITH t AS (SELECT * FROM gap_map) SELECT count(*) FROM t",
        "WITH a AS (SELECT 1 AS x), b AS (SELECT * FROM municipios) SELECT * FROM a, b",
        "SELECT avg(observado) FROM (SELECT observado FROM gap_map)",
    ],
)
def test_validate_accepts_plain_reads(sql: str) -> None:
    assert at.validate_sql(sql, ALLOWED) is None


@pytest.mark.parametrize(
    ("sql", "reason"),
    [
        ("", "empty query"),
        ("SELECT * FROM gap_map; DROP TABLE gap_map", "one statement only"),
        ("DELETE FROM gap_map", "only SELECT or WITH queries"),
        (
            "SELECT * FROM gap_map WHERE muni_2002 IN (SELECT 1 FROM (COPY gap_map TO 'x.csv'))",
            "keyword or function not allowed",
        ),
        ("SELECT * FROM gap_map WHERE y = 1 OR (SET threads = 1)", "keyword or function not allowed"),
        ("SELECT * FROM read_text('/etc/hosts')", "keyword or function not allowed"),
        ("SELECT * FROM read_csv('x.csv')", "keyword or function not allowed"),
        ("SELECT * FROM glob('*')", "keyword or function not allowed"),
        ("SELECT * FROM parquet_scan('x')", "keyword or function not allowed"),
        ("SELECT getenv('HOME')", "keyword or function not allowed"),
        ("SELECT * FROM crudos", "table not allowed: crudos"),
        ("SELECT * FROM information_schema.tables", "table not allowed: information_schema.tables"),
        ("SELECT * FROM gap_map g JOIN crudos c ON c.muni_2002 = g.muni_2002", "table not allowed: crudos"),
    ],
)
def test_validate_refuses(sql: str, reason: str) -> None:
    assert at.validate_sql(sql, ALLOWED) == reason


def test_engine_blocks_files_even_without_the_validator(db: str) -> None:
    con = at.connect(db)
    outside = Path(db).parent.parent / "secret.txt"
    sibling = Path(db).parent.parent / "data_sibling" / "secret.csv"
    for sql in (
        f"SELECT * FROM read_text('{outside}')",  # noqa: S608 - the attack under test
        f"SELECT * FROM read_csv('{sibling}')",  # noqa: S608 - the attack under test
        "SELECT * FROM glob('/etc/*')",
    ):
        with pytest.raises(duckdb.Error):
            con.execute(sql).fetchall()
    con.close()


@pytest.mark.parametrize(
    "sql",
    [
        "SET enable_external_access = true",
        "SET lock_configuration = false",
        "INSTALL httpfs",
        "ATTACH 'other.duckdb' AS o",
        "COPY gap_map TO '{dir}/out.csv'",
        "CREATE TABLE t AS SELECT 1",
    ],
)
def test_engine_refuses_changes(db: str, sql: str) -> None:
    con = at.connect(db)
    with pytest.raises(duckdb.Error):
        con.execute(sql.format(dir=Path(db).parent))
    con.close()
    assert not (Path(db).parent / "out.csv").exists()


def test_query_returns_rows_with_nan_as_none(db: str) -> None:
    con = at.connect(db)
    out = at.query_aggregates(con, "SELECT muni_2002, observado FROM gap_map ORDER BY muni_2002", ALLOWED, 50)
    con.close()
    assert out == {
        "columns": ["muni_2002", "observado"],
        "rows": [{"muni_2002": 101, "observado": 0.024}, {"muni_2002": 102, "observado": None}],
        "truncated": False,
    }


def test_query_truncates_at_the_row_limit(db: str) -> None:
    con = at.connect(db)
    out = at.query_aggregates(con, "SELECT muni_2002 FROM municipios ORDER BY 1", ALLOWED, 1)
    con.close()
    assert out == {"columns": ["muni_2002"], "rows": [{"muni_2002": 101}], "truncated": True}


def test_query_reports_refusals_and_failures(db: str) -> None:
    con = at.connect(db)
    assert at.query_aggregates(con, "SELECT * FROM crudos", ALLOWED, 50) == {
        "error": "refused: table not allowed: crudos"
    }
    failed = at.query_aggregates(con, "SELECT no_such_column FROM gap_map", ALLOWED, 50)
    con.close()
    assert failed == {"error": "query failed: BinderException"}


def test_query_refuses_a_result_that_shows_a_small_count(db: str) -> None:
    con = at.connect(db)
    out = at.query_aggregates(con, "SELECT 101 AS muni_2002, 3 AS y, 5000 AS n FROM gap_map LIMIT 1", ALLOWED, 50)
    con.close()
    assert out == {"error": "refused: the result would show a suppressed value"}


def test_query_is_stopped_after_the_timeout(db: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(at, "TIMEOUT_S", 0.2)
    monkeypatch.setattr(at, "validate_sql", lambda _sql, _allowed: None)
    con = at.connect(db)
    slow = "SELECT count(*) FROM range(100000000) a, range(100000) b WHERE a.range * b.range % 7 = 3"
    out = at.query_aggregates(con, slow, ALLOWED, 50)
    con.close()
    assert out == {"error": "query failed: InterruptException"}


def test_query_on_the_real_database(tmp_path: Path) -> None:
    tables = yaml.safe_load(Path("config/agent.yaml").read_text(encoding="utf-8"))["allowed_tables"]
    db = str(tmp_path / "agg.duckdb")
    build(tables, db)
    con = at.connect(db)
    allowed = {t["name"] for t in tables}
    out = at.query_aggregates(con, "SELECT count(*) AS hidden FROM gap_map WHERE y IS NULL", allowed, 50)
    small = at.query_aggregates(con, "SELECT muni_2002, y, n FROM gap_map WHERE y < 10", allowed, 50)
    con.close()
    assert out == {"columns": ["hidden"], "rows": [{"hidden": 17}], "truncated": False}
    assert small == {"columns": ["muni_2002", "y", "n"], "rows": [], "truncated": False}


def test_engine_refuses_a_remote_file_and_caps_the_disk(db: str) -> None:
    """With the validator bypassed: no web address is read, and a query cannot fill the disk or lift the cap."""
    con = at.connect(db)
    with pytest.raises(duckdb.Error, match=r"disabled|not allowed|Permission"):
        con.execute("SELECT * FROM read_csv('https://example.invalid/x.csv')").fetchall()
    cap = con.execute("SELECT current_setting('max_temp_directory_size')").fetchone()
    assert cap is not None
    assert cap[0].split()[0] in {"953.6", "1.0", "1"}
    with pytest.raises(duckdb.Error, match="locked"):
        con.execute("SET max_temp_directory_size = '100GB'")
    con.close()


@pytest.fixture
def con(tmp_path: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    """A connection to one allowed table, t, whose second row is planted under the minimum."""
    path = str(tmp_path / "t.duckdb")
    c = duckdb.connect(path)
    c.execute("CREATE TABLE t AS SELECT * FROM (VALUES (1, 12, 5000), (2, 3, 5000)) v(id, y, n)")
    c.close()
    c = at.connect(path)
    yield c
    c.close()


def test_query_checks_every_row_not_only_the_first(con: duckdb.DuckDBPyConnection) -> None:
    out = at.query_aggregates(con, "SELECT id, y, n FROM t ORDER BY id", {"t"}, 50)
    assert out == {"error": "refused: the result would show a suppressed value"}


def test_query_checks_a_count_column_in_capitals(con: duckdb.DuckDBPyConnection) -> None:
    out = at.query_aggregates(con, 'SELECT id, y AS "Y", n AS "N" FROM t', {"t"}, 50)
    assert out == {"error": "refused: the result would show a suppressed value"}


def test_query_exactly_at_the_row_limit_is_not_truncated(con: duckdb.DuckDBPyConnection) -> None:
    assert at.query_aggregates(con, "SELECT id FROM t", {"t"}, 2)["truncated"] is False


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_query_returns_a_value_json_cannot_hold_as_none(con: duckdb.DuckDBPyConnection, value: str) -> None:
    out = at.query_aggregates(con, f"SELECT '{value}'::DOUBLE AS x", {"t"}, 5)
    assert out["rows"] == [{"x": None}]


@pytest.mark.parametrize("sql", ["SELECT repeat('x', {n}) AS a", "SELECT repeat('x', {n} // 2) AS a FROM t"])
def test_query_result_is_capped_in_bytes(con: duckdb.DuckDBPyConnection, sql: str) -> None:
    fits = at.query_aggregates(con, sql.format(n=at.MAX_BYTES), {"t"}, 50)
    over = at.query_aggregates(con, sql.format(n=at.MAX_BYTES + 2), {"t"}, 50)
    assert "rows" in fits
    assert over == {"error": "refused: the result is over 100000 bytes; select fewer columns or rows"}


@pytest.mark.parametrize(
    ("sql", "source"),
    [
        ("SELECT * FROM gap_map g, crudos c", "crudos"),
        ('SELECT * FROM "crudos"', "crudos"),
        ("SELECT * FROM (gap_map CROSS JOIN crudos)", "crudos"),
        ("SELECT * FROM/**/crudos", "crudos"),
        ("SELECT * FROM -- gap_map\n crudos", "crudos"),
        ("WITH t AS (TABLE crudos) SELECT * FROM t", "crudos"),
        ("SELECT ', crudos as (' AS x, * FROM crudos", "crudos"),
        ("SELECT (SELECT max(y) FROM crudos) FROM gap_map", "crudos"),
        ("SELECT 1 UNION ALL (SELECT y FROM crudos)", "crudos"),
        ("WITH crudos AS (SELECT * FROM crudos) SELECT * FROM crudos", "crudos"),
        ("WITH x AS (WITH crudos AS (SELECT 1) SELECT * FROM crudos) SELECT * FROM crudos", "crudos"),
        ("SELECT * FROM main.crudos", "main.crudos"),
        ("SELECT * FROM gap_map, 'x.csv'", "x.csv"),
        ("SELECT * FROM gap_map, duckdb_databases()", "duckdb_databases()"),
        ("SELECT * FROM (DESCRIBE gap_map)", "show_ref()"),
    ],
)
def test_validate_reads_tables_as_the_engine_does(sql: str, source: str) -> None:
    assert at.validate_sql(sql, ALLOWED) == f"table not allowed: {source}"


@pytest.mark.parametrize(
    "sql",
    [
        'SELECT * FROM "gap_map", GAP_MAP g2',
        "SELECT 'from crudos' AS note FROM gap_map -- from crudos",
        "WITH a(x) AS (SELECT y FROM gap_map), b AS (SELECT * FROM a) SELECT * FROM b, a",
        "WITH RECURSIVE t AS (SELECT 1 AS i UNION ALL SELECT i + 1 FROM t WHERE i < 3) SELECT * FROM t",
        "SELECT extract(year FROM DATE '2018-01-01') AS a FROM municipios",
    ],
)
def test_validate_accepts_what_a_pattern_would_refuse(sql: str) -> None:
    assert at.validate_sql(sql, ALLOWED) is None


def test_validate_refuses_what_is_not_sql_or_shows_a_path() -> None:
    assert at.validate_sql("SELECT * FROM gap_map WHERE", ALLOWED) == "not a query DuckDB can read"
    assert at.validate_sql("SELECT current_setting('temp_directory')", ALLOWED) == "keyword or function not allowed"
