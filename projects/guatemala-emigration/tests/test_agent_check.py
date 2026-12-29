"""Tests for src/agent_check.py, the number checker of "Ask the study" (M6 T-606)."""

from src import agent_check as ac


def test_written_numbers_reads_separators_signs_and_decimals() -> None:
    text = "In 2018, 1,234 households (3.83%) and a gap of \u22125.55 points; 32 of 266 municipalities."
    assert ac.written_numbers(text) == [(1234.0, 0), (3.83, 2), (-5.55, 2), (32.0, 0), (266.0, 0)]


def test_written_numbers_skips_study_years_only() -> None:
    assert ac.written_numbers("from 2008 to 2018, in 2025 and 2002.5") == [(2025.0, 0), (2002.5, 1)]


def test_written_numbers_ignores_digits_inside_words_and_codes() -> None:
    assert ac.written_numbers("model e_lineal, cell A3, B-070, q017") == []


def test_source_numbers_walks_json() -> None:
    res = {"rows": [{"muni_2002": 101, "cuota": 0.0289, "ok": True, "txt": "3.1 points"}], "n": None}
    assert ac.source_numbers(res) == [101.0, 0.0289, 3.1]


def test_supported_scales_and_rounding() -> None:
    src = [0.028935185, 942348.0, -5.5512]
    assert ac.supported((2.9, 1), src)
    assert ac.supported((2.89, 2), src)
    assert ac.supported((942348.0, 0), src)
    assert ac.supported((5.55, 2), src)
    assert ac.supported((-5.55, 2), src)
    assert not ac.supported((5.55, 2), [5.66])
    assert not ac.supported((-2.89, 2), src)
    assert not ac.supported((2.95, 2), src)
    assert not ac.supported((942349.0, 0), src)


def _answer(short: str, claims: list[tuple[str, list[str]]], cites: list[str]) -> dict:
    return {
        "answer_short": short,
        "claims": [{"text": t, "citation_ids": c} for t, c in claims],
        "citations": [{"id": c, "kind": "table_row", "source": "gap_map", "locator": "x"} for c in cites],
    }


RESULTS = {"C1": {"rows": [{"observado": 0.3216, "n": 1250}]}, "C2": {"rows": [{"predicho": 0.041}]}}


def test_check_passes_when_every_number_is_cited() -> None:
    a = _answer("About 32.2% against 4.1% predicted.", [("32.16% of 1,250 households", ["C1"])], ["C1", "C2"])
    out = ac.check(a, RESULTS)
    assert out == {"ok": True, "unsupported": [], "unknown_citations": [], "claims": [True]}


def test_check_fails_a_number_from_an_uncited_result() -> None:
    a = _answer("About 32.2% against 4.1% predicted.", [("4.1% predicted", ["C1"])], ["C1"])
    out = ac.check(a, RESULTS)
    assert not out["ok"]
    assert out["unsupported"] == [("answer_short", 4.1), ("claims[0]", 4.1)]
    assert out["claims"] == [False]


def test_check_fails_a_claim_citing_an_unknown_id() -> None:
    a = _answer("No number here.", [("32.16%", ["C9"])], ["C1"])
    out = ac.check(a, RESULTS)
    assert not out["ok"]
    assert out["unknown_citations"] == ["C9"]


def test_check_fails_a_made_up_number() -> None:
    a = _answer("It was 12.5%.", [], ["C1", "C2"])
    assert ac.check(a, RESULTS)["unsupported"] == [("answer_short", 12.5)]


def test_refusal_without_numbers_passes() -> None:
    assert ac.check(_answer("This is not something the study can say.", [], []), {})["ok"]


def test_study_years_are_pinned() -> None:
    assert sorted(ac.STUDY_YEARS) == [1981, 1992, 1994, 2002, 2007, 2008, 2009, 2012, 2013, 2017, 2018]
    assert ac.written_numbers("2010 households, 2018.0") == [(2010.0, 0), (2018.0, 1)]


def test_a_thousandfold_error_is_not_supported() -> None:
    assert not ac.supported((28.9, 1), [0.0289])


def test_decimals_in_text_are_not_read_as_whole_numbers() -> None:
    assert ac.source_numbers("share 0.0289, cell B-1234") == [0.0289]


def test_unknown_citation_fails_without_any_number() -> None:
    out = ac.check(_answer("No number.", [("Nor here.", ["C9"])], ["C1"]), RESULTS)
    assert out["ok"] is False
    assert out["claims"] == [False]
    out = ac.check(_answer("No number.", [], ["C9"]), RESULTS)
    assert out["ok"] is False
    assert out["unknown_citations"] == ["C9"]
