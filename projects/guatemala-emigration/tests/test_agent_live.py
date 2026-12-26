"""Tests for src/agent_live.py: what counts as evidence for a live answer, and how a written number must match it."""

from typing import Any

import pytest

from src import agent_live as lv

ROW = {
    "cuota": 0.0383,
    "n": 1234,
    "brecha": -5.55,
    "personas": 1_500_000,
    "muni_2002": 101,
    "t": 2016,
    "grupo": "30-44",
}
QUERY = ("query_aggregates", {"sql": "SELECT * FROM x"}, {"citation_id": "C1", "columns": list(ROW), "rows": [ROW]})


def backed(text: str, call: tuple[str, dict[str, Any], dict[str, Any]] = QUERY) -> bool:
    """Check one short answer that cites one tool call."""
    answer = {"answer_short": text, "claims": [{"text": text, "citation_ids": ["C1"]}], "citations": [{"id": "C1"}]}
    ok, claims = lv.check_live(answer, {"C1": call})
    assert claims == [ok]
    return ok


def sql(text: str, row: dict[str, Any]) -> tuple[str, dict[str, Any], dict[str, Any]]:
    """Return a query call with its SQL and its one result row."""
    return ("query_aggregates", {"sql": text}, {"columns": list(row), "rows": [row]})


@pytest.mark.parametrize(
    "call",
    [
        sql("SELECT 77.7 AS cuota", {"cuota": 77.7}),
        sql("SELECT m, 0.777 AS cuota FROM x", {"m": "a", "cuota": 0.777}),
        sql("SELECT '77.7' AS a FROM x", {"a": "77.7"}),
        sql("SELECT m, 70 + 7.7 AS a FROM x", {"m": "a", "a": 77.7}),
        sql("SELECT m, round(77.71, 1) AS a FROM x", {"m": "a", "a": 77.7}),
        sql("WITH t AS (SELECT 77.7 AS a) SELECT a FROM t", {"a": 77.7}),
        sql('SELECT m AS "77.7" FROM x', {"77.7": "a"}),
        ("lookup_study", {"query": "77.7"}, {"query": "77.7", "hits": [], "more": False}),
        ("lookup_study", {"doc": "77.7"}, {"error": "unknown document: 77.7"}),
        ("lookup_study", {}, {"docs": ["77.7"]}),
        ("query_aggregates", {"sql": "x"}, {"error": "failed after 77.7"}),
    ],
    ids=["literal", "beside", "text", "sum", "rounded", "with", "header", "search echo", "doc echo", "list", "error"],
)
def test_an_echo_is_no_evidence(call: tuple[str, dict[str, Any], dict[str, Any]]) -> None:
    assert not backed("The share is 77.7%.", call)


def test_real_results_are_evidence() -> None:
    assert backed("15.1% of them.", sql("SELECT round(100.0 * si / base, 1) AS p FROM x WHERE id = 3", {"p": 15.1}))
    assert backed("There are 17.", sql("SELECT count(*) AS c FROM x WHERE n > 5", {"c": 17}))
    hit = {"doc": "d", "section": "s-99", "title": "The 0.9 rule", "snippet": "at least 1,000 households"}
    assert backed("0.9 and 1,000", ("lookup_study", {"query": "rule"}, {"query": "rule", "hits": [hit]}))
    assert not backed("99", ("lookup_study", {"query": "rule"}, {"query": "rule", "hits": [hit]}))
    cell = {"cuadro": "A1", "muni_2002": 101, "variable": "hombres", "valor": 444429.0, "pagina_pdf": 68}
    assert backed("444,429 men, on page 68", ("scan_cell", {}, {"cells": [cell]}))


@pytest.mark.parametrize(
    "text",
    [
        "9k homes",
        "9M homes",
        "999km",
        "999th",
        "a share of .999",
        "1e9",
        "9.9 million",
        "7 thousand",
        "3-9",
        "twelve percent",
        "doce por ciento",
        "seven municipalities",
    ],
)
def test_a_number_with_a_unit_is_read(text: str) -> None:
    assert not backed(text)


def test_a_right_number_with_a_unit_passes() -> None:
    for text in ("1.5 million", "1.5M", "1.5 millones", "1,500 thousand", "1.5e6", "the 30-44 group"):
        assert backed(text), text


def test_a_code_is_no_figure() -> None:
    assert not backed("101 households left")
    assert not backed("2016 households left")


@pytest.mark.parametrize("text", ["2018 households", "2,018 emigrants", "2018%", "2,018", "99 households in 2018"])
def test_a_figure_that_looks_like_a_year_is_checked(text: str) -> None:
    assert not backed(text)


@pytest.mark.parametrize(
    "text",
    [
        "In 2018 households reported",
        "2008-2018 emigrants",
        "the 2002 report",
        "in 2016",
        "department code 13",
        "women aged 15-19",
        "the 20-24 age band",
        "cell A9, B-070",
        "One household",
    ],
)
def test_a_label_is_not_checked(text: str) -> None:
    assert backed(text)


def test_percent_against_share_and_count() -> None:
    assert backed("3.83% or 4 percent, a share of 0.0383; 1,234 households")
    assert not backed("0.0383%")
    assert not backed("0.04 percent")
    assert not backed("1234%")
    assert not backed("123,400 households")
    assert not backed("4 households")
    assert not backed("a gap of 40%", sql("SELECT brecha FROM x", {"brecha": 0.4}))


def test_the_sign_holds() -> None:
    for text in ("-5.55 points", "\u22125.55 points", "5.55 points below", "It fell 5.55 points"):
        assert backed(text), text
    for text in ("rose by 5.55 points", "+5.55 points", "5.55 points higher", "subi\u00f3 5.55 puntos", "-3.83%"):
        assert not backed(text), text


def test_a_claim_needs_its_own_known_citation() -> None:
    answer = {
        "answer_short": "1,234 households",
        "claims": [{"text": "1,234", "citation_ids": ["C2"]}, {"text": "Yes.", "citation_ids": ["C1", "C9"]}],
        "citations": [{"id": "C1"}, {"id": "C2"}],
    }
    calls = {"C1": QUERY, "C2": sql("SELECT a FROM x", {"a": None})}
    assert lv.check_live(answer, calls) == (True, [False, False])
