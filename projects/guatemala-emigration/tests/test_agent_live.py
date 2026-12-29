"""Tests for src/agent_live.py: what counts as evidence for a live answer, and how a written number must match it."""

import time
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


def backed(text: str, call: tuple[str, dict[str, Any], dict[str, Any]] = QUERY, question: str = "") -> bool:
    """Check one short answer that cites one tool call."""
    answer = {"answer_short": text, "claims": [{"text": text, "citation_ids": ["C1"]}], "citations": [{"id": "C1"}]}
    ok, claims = lv.check_live(answer, {"C1": call}, question)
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
        "its 2018 households",
        "the 2016 rate",
        "Part 2 and Part 4",
        "type 3, a type-3 place",
        "codes (1/2)",
        "muni_2002 = 805",
        "municipality 805",
        "children 7-14",
        "a 95% interval, the 90% flag",
        "the 2.5th percentile",
        "one household in the 2018 households",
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
    assert lv.check_live(answer, calls, "") == (True, [False, False])


@pytest.mark.parametrize(
    "text",
    [
        "One million people",
        "Two hundred households",
        "seventy-seven percent",
        "cuarenta y cinco por ciento",
        "Sixteen municipalities",
        "a hundred thousand people",
        "Q77.7",
        "mujeres-77.7%",
        "roughly-90% left",
        "the average age 37",
        "77 años",
        "by 2010 people",
        "in 2016 households",
        "two municipalities",
        "a 77% interval",
        "Part 77%",
        "type-3 households",
    ],
)
def test_an_invented_figure_is_not_read_as_a_name(text: str) -> None:
    assert not backed(text, sql("SELECT a, b FROM x", {"a": 7, "b": 5, "c": 6}))


def test_a_right_figure_in_words_passes() -> None:
    row = {"a": 77, "b": 200, "c": 70_000, "d": 16, "e": 2}
    text = "Seventy-seven percent, two hundred households, seventy thousand people, sixteen municipalities, two places"
    assert backed(text, sql("SELECT * FROM x", row))


def test_a_hyphen_after_a_digit_or_a_percent_sign_is_a_range() -> None:
    row = {"ic_inf": 0.0903, "ic_sup": 0.1106}
    assert backed("9.0%-11.1%, or 9.0-11.1%", sql("SELECT * FROM x", row))
    assert not backed("9.0%-12.1%", sql("SELECT * FROM x", row))


def test_a_number_in_a_condition_is_still_evidence() -> None:
    assert backed("10 municipalities", sql("SELECT count(*) AS c FROM x WHERE n >= 10", {"c": 10}))
    assert backed("1,234", sql("SELECT n FROM x WHERE lower(m) = lower('Pet\u00e9n')", {"n": 1234}))


@pytest.mark.parametrize(
    "column",
    [
        "y",
        "n",
        "si",
        "base",
        "hogares",
        "hogares_base",
        "persona_anios",
        "eventos",
        "municipios",
        "2008-2012",
        "2013-2018",
        "no_declarado",
        "pagina_pdf",
    ],
)
def test_a_count_is_no_percent(column: str) -> None:
    call = sql("SELECT * FROM x", {column: 50})
    assert backed("50 of them", call)
    assert not backed("50%", call)
    assert not backed("100 of them", sql("SELECT * FROM x", {column: 1}))


@pytest.mark.parametrize("column", ["cuota", "cuota_2018", "cuota_sup", "tasa_observada", "p_modelo"])
def test_a_share_is_no_percent_until_multiplied(column: str) -> None:
    call = sql("SELECT * FROM x", {column: 0.25})
    assert backed("25%, a share of 0.25", call)
    assert not backed("0.25%", call)


@pytest.mark.parametrize("column", ["observado", "predicho", "brecha", "brecha_lo", "brecha_hi"])
def test_a_percent_is_not_multiplied_again(column: str) -> None:
    call = sql("SELECT * FROM x", {column: 0.25})
    assert backed("0.25%", call)
    assert not backed("25%", call)


@pytest.mark.parametrize("column", ["muni_2002", "departamento", "dep", "t"])
def test_a_code_column_is_no_evidence(column: str) -> None:
    assert not backed("77 of them", sql("SELECT * FROM x", {column: 77}))


def test_a_percent_over_100_is_no_count() -> None:
    assert not backed("1234%", sql("SELECT * FROM x", {"total": 1234}))


def test_up_and_down_words() -> None:
    row = {"brecha": -5.55}
    assert backed("5.55 points lower than in the more rural places", sql("SELECT * FROM x", row))
    assert not backed("5.55 points higher", sql("SELECT * FROM x", row))
    assert backed("5.55 points higher", sql("SELECT * FROM x", {"brecha": 5.55}))


def test_a_half_rounds_either_way() -> None:
    for text in ("12%", "13%"):
        assert backed(text, sql("SELECT * FROM x", {"cuota": 0.125}))


def test_evidence_takes_time_in_line_with_its_length() -> None:
    """A result at the size cap is read in well under a second; it took 22 s when each number re-read the text."""
    text = "123456 " * 14_000
    start = time.process_time()
    assert len(lv.evidence(sql("SELECT a FROM x", {"a": text}))) == 14_000
    assert time.process_time() - start < 5


def test_drop_unbacked_empties_only_what_has_no_source() -> None:
    def left(refused: bool, short: str, closest: str | None, question: str = "") -> tuple[str, str | None]:
        answer = {"refused": refused, "answer_short": short, "closest_honest_answer": closest}
        lv.drop_unbacked(answer, {"C1": QUERY}, question)
        return answer["answer_short"], answer["closest_honest_answer"]

    assert left(True, "In fact 77.7% left.", "77.7% left.") == ("", None)
    assert left(False, "77.7% left.", "77.7% left.") == ("77.7% left.", None)
    good = ("No figures for 2030.", "It covers 331 municipalities; 1,234 households.")
    assert left(True, *good, "Who leaves in 2030?") == good
    assert left(True, "No.", None) == ("No.", None)


def test_true_is_not_the_number_one() -> None:
    assert not backed("1 of them", sql("SELECT ok FROM x", {"ok": True}))


def test_the_question_s_own_numbers_may_be_repeated() -> None:
    assert backed("Of the 1,016 rows, 1,234 left.", question="Of the 1,016 rows, how many left?")
    assert not backed("Of the 1,017 rows, 1,234 left.", question="Of the 1,016 rows, how many left?")


@pytest.mark.parametrize(
    "text",
    [
        "type 90 households",
        "department 45000 households",
        "municipality 805 people",
        "women 70-90 emigrants",
        "Part 4 households",
        "type 900",
        "department 45000",
        "women 700-900 emigrated",
        "the 700-900 age band",
        "B-45000",
        "777th percentile",
        "aged 77%",
        "About 2016 left",
    ],
)
def test_a_label_word_does_not_hide_a_figure(text: str) -> None:
    assert not backed(text)


def test_the_sections_of_a_document_are_evidence() -> None:
    section = {"section": "s-1", "title": "Limits", "text": "at least 1,000 households"}
    assert backed("It asks for 1,000.", ("lookup_study", {"doc": "d"}, {"doc": "d", "sections": [section]}))


def test_a_share_of_exactly_1_is_100_percent() -> None:
    call = sql("SELECT cuota FROM x", {"cuota": 1.0})
    assert backed("100% of them.", call)
    assert not backed("1% of them.", call)
