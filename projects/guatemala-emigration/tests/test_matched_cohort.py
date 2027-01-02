"""The census and the US survey on the same people: tables come back, the page says them, planted errors show."""

import csv
import hashlib
import importlib.util
import math
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "docs/checks/matched-cohort"
RAW = Path.home() / "Documents/Datos Guatemala/db_csv_/MIGRACION_BDP.csv"
_spec = importlib.util.spec_from_file_location("matched_cohort", HERE / "matched.py")
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)
COUNTED, AVERAGE, MOST, LESS = m.READINGS
# The names of the readings on the page, in its two tables.
SAID = {
    COUNTED: "As counted",
    AVERAGE: "10% of men and 1% of women",
    MOST: "Newcomers most; 10% is the rate after 10 years",
    LESS: "Newcomers most; 10% is the average of all Guatemalans there",
}
SHORTER = {
    COUNTED: "As counted",
    MOST: "Newcomers most; 10% after 10 years",
    LESS: "Newcomers most; 10% on average",
}


@pytest.fixture(scope="module")
def tables():
    w, s = m.account.read()
    c = m.census()
    return {
        "comparison": m.comparison(s, c),
        "intervals": m.intervals(s, c),
        "bounds": m.bounds(s, c),
        "marriage": m.marriage(s, w),
    }


@pytest.fixture(scope="module")
def page():
    return " ".join((HERE / "README.md").read_text(encoding="utf-8").split())


def ends(low: float, high: float, places: int = 2) -> str:
    return f"{low:.{places}f} to {high:.{places}f}"


def test_saved_tables_are_what_the_script_makes(tables):
    for name, made in tables.items():
        pd.testing.assert_frame_equal(made.round(4), pd.read_csv(HERE / f"{name}.csv"), check_dtype=False, atol=1.01e-4)


LISTED = ("main", "left 2007-2016", "left 2009-2018", "without 2008", "ages one year lower", "ages one year higher")
BOTH = (*(f"listed, {x}" for x in LISTED), "residents")
ERRORS = ("published margins", "published margins, 1.25 times", *(f"design effect {x}" for x in (1.5, 2.0, 2.5)))
# config/score_tables.json lets the column log_error into these two files, because every row is the 18 departments
# together. So the rows are fixed here: a new one needs a new reason there.
ROWS = {
    "census.csv": [
        *(("26-59", x) for x in BOTH),
        *(("10-59", x) for x in (*BOTH, "listed, at departure, 2008-2017", "listed, no year")),
    ],
    "intervals.csv": [(ages, x) for ages in ("26-59", "10-59") for x in ERRORS],
}
COLUMNS = {
    "census.csv": "age_2018,what,men,women,log_error,boot_lo,boot_hi",
    "intervals.csv": "age_2018,survey_error,interviews,log_error,implied_or,or_lo,or_hi,ratio,ratio_lo,ratio_hi",
}
DIGEST = {
    "census.csv": "ab532f082319b00fb8f214b3cde9768eb9aa786a1eca0e4dbc1910050981092a",
    "intervals.csv": "d3da1f450c3fbc0eafeac46b4e09b71c843c63e9401513b8bf5cb5495c537883",
}


def not_the_rows(name: str, raw: bytes) -> list[str]:
    """What differs from the rows allowed in this file: its columns, its rows in order, or any value."""
    header, *rows = csv.reader(raw.decode("utf-8").splitlines())
    wrong = []
    if ",".join(header) != COLUMNS[name]:
        wrong.append("columns")
    if [tuple(r[:2]) for r in rows] != ROWS[name]:
        wrong.append("rows")
    if hashlib.sha256(raw).hexdigest() != DIGEST[name]:
        wrong.append("values")
    return wrong


@pytest.mark.parametrize("name", ROWS)
def test_the_files_with_an_exception_hold_only_their_rows(name):
    raw = (HERE / name).read_bytes()
    assert not_the_rows(name, raw) == []
    lines = raw.decode("utf-8").splitlines()
    one = ",".join(["26-59", "one department", *["100"] * (lines[0].count(",") - 1)])  # made up
    assert not_the_rows(name, raw + f"{one}\n".encode()) == ["rows", "values"]
    assert not_the_rows(name, raw + f"{lines[-1]}\n".encode()) == ["rows", "values"]  # the same label once more
    # A department's figures under an allowed label: the labels pass, the values do not.
    under = "\n".join([lines[0], lines[1].replace(next(csv.reader([lines[1]]))[2], "100"), *lines[2:], ""])
    assert not_the_rows(name, under.encode()) == ["values"]
    wider = "\n".join([lines[0] + ",department", *(f"{x},1" for x in lines[1:]), ""])
    assert not_the_rows(name, wider.encode()) == ["columns", "values"]


def test_the_main_row_by_hand(tables):
    """The survey's men and women of 26-59 who entered in 2008-2017, added from the copied table with csv alone."""
    there = Counter()
    with (ROOT / "docs/checks/external-validation/sources.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["id"] == "acs2018_26_59" and r["period"] != "2018":
                there[r["sex"]] += int(r["value"])
    assert (there["men"], there["women"]) == (82_978, 69_124)
    row = tables["comparison"].iloc[0]
    assert row["ratio"] == pytest.approx((16_334 / 60_633) / (69_124 / 82_978))
    assert row["implied_or"] == pytest.approx(69_124 / 82_978 * 2_115_745 / 2_438_285)
    assert row["implied_from_model"] == pytest.approx(0.23 / row["ratio"])


def test_the_census_counts_hold_no_small_cell_and_the_published_base_comes_back():
    c = pd.read_csv(HERE / "census.csv")
    assert c[["men", "women"]].min().min() >= m.SMALLEST
    assert not c.columns.str.contains("dep").any()
    at_departure = c.set_index("what").loc["listed, at departure, 2008-2017"]
    assert (at_departure["men"], at_departure["women"]) == m.ext.census_sex()["10-59"]


@pytest.mark.skipif(not RAW.is_file(), reason="needs INE's 2018 files")
def test_a_second_count_from_ine_s_file():
    """Count again without DuckDB or pandas; ages at departure, a planted error, give other counts."""
    right, wrong = Counter(), Counter()
    with RAW.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            year, age = int(r["PEI5"]), int(r["PEI4"])
            if int(r["DEPARTAMENTO"]) in m.ext.SET_ASIDE or not 2008 <= year <= 2017:
                continue
            for group, (low, high) in m.GROUPS.items():
                right[group, int(r["PEI3"])] += low <= age + 2018 - year <= high
                wrong[group, int(r["PEI3"])] += low <= age <= high
    for group in m.GROUPS:
        men, women = m.census().loc[(group, "listed, main"), ["men", "women"]]
        assert (right[group, 1], right[group, 2]) == (men, women)
        assert (wrong[group, 1], wrong[group, 2]) != (men, women)


def test_departments_set_aside_are_refused():
    m.refuse(set(m.DEVELOPMENT))
    with pytest.raises(ValueError, match="not the 18"):
        m.refuse(set(range(1, 23)))


def test_spread_is_nothing_when_departments_are_alike_and_grows_when_not():
    alike = np.tile([400.0, 100.0], (18, 1))
    assert m.spread(alike) == pytest.approx((0, 0.25, 0.25))
    one_apart = alike.copy()
    one_apart[0] = [100, 400]
    assert m.spread(one_apart)[0] > 0.05


def test_each_reading_misses_what_it_says():
    _, s = m.account.read()
    counted = m.survey(s, "10-59")
    numbers = m.true_numbers(s, "10-59")
    assert 1 - counted / numbers[AVERAGE] == pytest.approx(m.MISSED)
    assert (numbers[MOST] > numbers[LESS]).all()
    assert (numbers[LESS] > numbers[AVERAGE]).all()
    rate = m.missed_less(0.10, (100.0, 200.0), 700.0)
    true = 700 / (1 - rate) + 100 / (1 - 2 * rate) + 200 / (1 - 3 * rate)
    assert 1 - 1000 / true == pytest.approx(0.10)


def test_page_gives_both_age_groups_and_every_reading(tables, page):
    t = tables["comparison"].set_index(["age_2018", "reading"])
    for group in m.GROUPS:
        r = t.loc[(group, COUNTED)]
        said = (
            f"| {group.replace('-', '\u2013')} | {r['census_women']:.1%} | {r['survey_women']:.1%} "
            f"| {r['census_or']:.2f} | {r['implied_or']:.2f} ({ends(r['or_lo'], r['or_hi'])}) "
            f"| {r['ratio']:.2f} ({ends(r['ratio_lo'], r['ratio_hi'])}) |"
        )
        assert said in page
    for reading in m.READINGS:
        cells = []
        for group in m.GROUPS:
            r = t.loc[(group, reading)]
            cells += [f"{r['missed_men']:.0%}", f"{r['implied_or']:.2f} ({ends(r['or_lo'], r['or_hi'])})"]
            cells += [f"{r['ratio']:.2f} ({ends(r['ratio_lo'], r['ratio_hi'])})"]
        assert f"| {SAID[reading]} | " + " | ".join(cells) + " |" in page, reading
    model = [f"{t.loc[(g, COUNTED), 'implied_from_model']:.2f}" for g in m.GROUPS]
    assert f"divide the model's 0.23 instead: {model[0]} and {model[1]}." in page
    needed = [[f"{t.loc[(g, x), 'women_needed']:.0%}" for g in m.GROUPS] for x in (COUNTED, MOST)]
    assert f"{needed[0][0]} of them would have to be women at 26\u201359 and {needed[0][1]} at 10\u201359" in page
    assert f"missed most, {needed[1][0]} and {needed[1][1]}." in page


def test_page_gives_what_the_census_would_miss(tables, page):
    t = tables["comparison"].set_index(["age_2018", "reading"])
    for reading in (COUNTED, MOST, LESS):
        r, cells = t.loc[("26-59", reading)], []
        for base in ("dated", "reported"):
            for sex in ("men", "women"):
                low, high = r[f"{base}_{sex}_lo"], r[f"{base}_{sex}_hi"]
                more = f"none: {-high:.0%} to {-low:.0%} more than the survey"
                cells.append(more if high < 0 else f"{low:.0%} to {high:.0%}")
        assert f"| {SHORTER[reading]} | " + " | ".join(cells) + " |" in page, reading


def rows_missing(t: pd.DataFrame, page: str) -> list[str]:
    """Rows of the survey's error that the page does not give under their own name."""
    names = {
        "published margins": "Published margins, as above",
        "published margins, 1.25 times": "The same, 1.25 times",
    }
    names |= {f"design effect {x}": f"Design effect {x:g}" for x in m.DESIGN_EFFECTS}
    t = t.set_index(["survey_error", "age_2018"])
    assert set(names) == set(t.index.unique(0))
    cells = {n: " | ".join(ends(*t.loc[(n, g), ["or_lo", "or_hi"]]) for g in m.GROUPS) for n in names}
    return [n for n, said in names.items() if f"| {said} | {cells[n]} |" not in page]


def test_page_gives_the_survey_s_error_each_way(tables, page):
    assert rows_missing(tables["intervals"], page) == []
    # The error found on 2027-01-01: another row held the same cells, so the page could be wrong in this one.
    planted = page.replace("| Design effect 2.5 | 0.59 to 0.89 |", "| Design effect 2.5 | 0.59 to 0.88 |")
    assert rows_missing(tables["intervals"], planted) == ["design effect 2.5"]
    first = tables["intervals"].groupby("age_2018")["interviews"].first()
    assert f"About {first['26-59']:,.0f} people were interviewed at 26\u201359 and {first['10-59']:,.0f} at" in page


def test_page_gives_the_bounds_and_none_reaches_one(tables, page):
    b = tables["bounds"]
    assert b["ratio"].max() < 1
    rows = {
        "all women, or all men |": b["bound"].str.startswith("11% went"),
        "or only the women |": b["bound"].str.contains("no year added"),
        "22 departments instead of 18 |": b["bound"] == "22 departments",
        "or ages moved by one |": b["bound"].str.contains("^left|^without|^ages"),
        "at the level of its four years |": b["bound"].str.startswith("survey at"),
        "from the United States added to both |": b["bound"].str.startswith("returns"),
        "Several at once, against the survey |": b["bound"].str.startswith("all at once"),
    }
    for name, chosen in rows.items():
        g = b[chosen].groupby("age_2018")["ratio"]
        cells = [f"{x:.2f}" if f"{x:.2f}" == f"{y:.2f}" else ends(x, y) for x, y in zip(g.min(), g.max(), strict=True)]
        assert f"{name} {cells[1]} | {cells[0]} |" in page, name


def test_who_the_people_not_described_would_have_to_be(tables, page):
    """Share of women among them at which the census with several bounds at once meets the survey."""
    a, b, said = m.account, tables["bounds"], {}
    for group in m.GROUPS:
        men, women = m.census().loc[(group, "listed, main"), ["men", "women"]].astype(float)
        silent = (men + women) * a.NOT_DESCRIBED / (a.LISTED - a.NO_YEAR)
        women_all = women + m.census().loc[("10-59", "listed, no year"), "women"]
        men_here = men - (1 - a.US_SHARE[0]) * (men + women)
        ratio = b[(b["age_2018"] == group) & b["bound"].str.startswith("all at once")]["ratio"].iloc[0]
        odds = women_all / men_here / ratio  # the survey's, in that row
        need = odds / (1 + odds) * (women_all + men_here + silent) - women_all
        assert (women_all + need) / (men_here + silent - need) == pytest.approx(odds)
        said[group] = f"{need / silent:.0%}"
    assert f"{said['26-59']} of those people at 26\u201359, or {said['10-59']} at 10\u201359, were women" in page


def test_the_marriage_test_is_disclosed_as_the_rule_words_it(tables, page):
    t = tables["marriage"].pivot(index="reading", columns="men", values="women_share")
    for reading in (COUNTED, MOST, LESS):
        low, high = t.loc[reading, "no husband left out"], t.loc[reading, "all husbands left out"]
        assert f"| {SHORTER[reading]} | {low:.1%} to {high:.1%} |" in page
    assert t.loc[COUNTED].min() >= 0.35  # the rule's letter: "strengthens"
    assert t.loc[MOST].max() < 0.35
    assert 'The rule\'s letter says "strengthens". We do not read it so.' in page
    assert "came in the last commit (015e4a4)" in page


def test_no_page_gives_a_range_without_its_groups():
    for name in ("README.md", "site/src/manifest/ManifestTable.tsx", "docs/results-part4.md"):
        text = " ".join((ROOT / name).read_text(encoding="utf-8").split())
        assert "0.10 to 0.59" not in text
        assert "0.34 to 0.68" not in text
        assert "0.71" in text


def test_rounded_ratio_of_the_planted_swap_turns_over(tables):
    """Sexes swapped in the census would make women the majority: the ratio passes 1."""
    men, women = m.census().loc[("26-59", "listed, main"), ["men", "women"]]
    _, s = m.account.read()
    there = m.survey(s, "26-59")
    assert m.ext.recording_ratio(m.ext.share(women, men), m.ext.share(*there)) > 1 > tables["comparison"]["ratio"].max()
    assert math.isfinite(tables["comparison"]["ratio"].sum())
