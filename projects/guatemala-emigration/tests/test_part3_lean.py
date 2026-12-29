"""The check of how firm Part 3's headline sentences are (docs/checks/part3-lean/, exploratory)."""

import csv
import itertools
import json
import re
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "docs/checks/part3-lean"
sys.path.insert(0, str(HERE))
import homes  # noqa: E402
import lean  # noqa: E402
import munis  # noqa: E402
import plant  # noqa: E402


def rows(name: str) -> list[dict[str, str]]:
    with (HERE / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_jackknife_of_a_mean_is_the_textbook_interval() -> None:
    x = np.array([1.0, 2.0, 4.0, 9.0])
    left = np.array([np.delete(x, i).mean() for i in range(4)])
    j = lean.jackknife(x.mean(), left)
    half = 3.182446 * x.std(ddof=1) / 2
    assert (j.low, j.high) == pytest.approx((4 - half, 4 + half), abs=1e-5)
    assert j.top_share == pytest.approx(25 / 38)


@pytest.mark.parametrize("order", list(itertools.permutations(range(3))))
def test_matching_undoes_any_renumbering(order: tuple[int, ...]) -> None:
    reference = np.repeat([0, 1, 2], [5, 3, 4])
    assert (lean.matched(np.array(order)[reference], reference, np.ones(12), 3) == reference).all()


def test_verdict_words() -> None:
    assert lean.verdict(True, True, True, None) == "holds"
    assert lean.verdict(True, True, True, False) == "fragile"
    assert lean.verdict(True, False, True, None) == "fragile"
    assert lean.verdict(True, False, False, True) == "does not hold"
    assert lean.verdict(False, True, True, True) == "does not hold"
    assert lean.leans([True] * 17 + [False], 0.1)
    assert not lean.leans([True] * 16 + [False] * 2, 0.4)


def test_a_finding_made_by_one_department_is_flagged_and_a_shared_one_is_not(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(homes, "STARTS", 3)
    alone, shared = plant.judged("one"), plant.judged("every")
    assert alone["leans_on_one_department"]
    assert alone["verdict"] != "holds"
    assert alone["deletions_that_keep_it"] == 17
    assert shared["verdict"] == "holds"
    assert not shared["leans_on_one_department"]


def test_two_types_are_named_by_the_maya_share_whatever_their_number() -> None:
    x = np.zeros((4, len(munis.COLUMNS)))
    x[:2, munis.MAYA] = 1
    for labels in ([0, 0, 1, 1], [1, 1, 0, 0]):
        assert munis.by_maya(np.array(labels), x).tolist() == [1, 1, 0, 0]


def test_every_published_number_came_back() -> None:
    back = rows("proof.csv")
    assert len(back) == 37
    assert {r["comes_back"] for r in back} == {"True"}


def test_the_readme_gives_the_verdicts_of_the_table() -> None:
    text = (HERE / "README.md").read_text(encoding="utf-8")
    words = {r["sentence"]: r["verdict"] for r in rows("verdicts.csv")}
    assert len(words) == 23
    for name, word in words.items():
        line = next(v for v in text.splitlines() if v.startswith(f"| {name} |"))
        assert f"**{word}**" in line, name
    count = [list(words.values()).count(w) for w in ("holds", "fragile", "does not hold")]
    assert f"Of 23 sentences, {count[0]} hold, {count[1]} are fragile and {count[2]} do not hold" in text


# README row -> (number in numbers.csv, count, times, decimals)
KEPT, AGAIN, LEFT = "no add-back, types kept", "no add-back, types refitted", "listed emigrants"
TABLE = {
    "S2": ("log_ratio", "published", 1, 2),
    "S5": ("earlier_gap", "published", 1, 1),
    "S9": ("log_big_all", "main", 1, 2),
    "the same, against the others": ("log_big_others", "main", 1, 2),
    "S10": ("log_big_next", "main", 1, 2),
    "S11": ("log_big_all", KEPT, 1, 2),
    "S12": ("log_second_next", KEPT, 1, 2),
    "S13": ("log_size_part", "main", 1, 2),
    "S15": ("rural_gap", "main", 100, 1),
    "in municipalities with less schooling in 2002 (index)": ("education_gap", "main", 1, 2),
    "S17": ("secondary_gap", "main", 100, 1),
    "S18": ("lookalikes_per_100", "main", 1, 1),
    "S19": ("without_emigrant", "main", 100, 1),
    "Earth floor": ("piso_tierra_gap", "main", 100, 1),
    "Cooking with firewood": ("cocina_lena_gap", "main", 100, 1),
    "Fridge": ("refrigeradora_gap", "main", 100, 1),
    "Internet": ("internet_gap", "main", 100, 1),
    "Regular remittances": ("remesas_gap", "main", 100, 1),
    "S20": ("log_men_18_29_1", LEFT, 1, 2),
    "2013\N{EN DASH}2018": ("log_men_18_29_2", LEFT, 1, 2),
    "S21": ("log_per_year", LEFT, 1, 2),
    "S22": ("log_minors", LEFT, 1, 2),
    "S23": ("log_rural", LEFT, 1, 2),
}
WITH_RANGE = {"S2", "S5", "S13", "S20", "2013\N{EN DASH}2018", "S22"}


def readme_row(name: str) -> list[str]:
    """Cells of a table row, found by its first or its second cell, without the % and the bold marks."""
    for text in (HERE / "README.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip().replace("*", "").replace("%", "") for c in text.strip("|").split("|")]
        if text.startswith("|") and name in cells[:2]:
            return cells
    raise AssertionError(name)


def says(  # noqa: PLR0913 - a cell, and where its numbers are
    cells: list[str], want: list[str], number: str, count: str, times: float, digits: int
) -> bool:
    """Whether a cell holds these columns of numbers.csv; its third decimal allows either rounding of a tie."""
    r = next(r for r in rows("numbers.csv") if (r["number"], r["count"]) == (number, count))
    slack = 0.5 * 10**-digits + 0.0005 * times + 1e-9
    for text in cells:
        got = re.findall(r"-?\d+(?:\.\d+)?", text.split(" with types")[0].replace("\N{MINUS SIGN}", "-"))
        if len(got) == len(want) and all(
            len(g.partition(".")[2]) == digits and abs(float(g) - float(r[c]) * times) <= slack
            for g, c in zip(got, want, strict=True)
        ):
            return True
    return False


@pytest.mark.parametrize("name", TABLE)
def test_every_row_of_the_readme_has_the_numbers_of_the_table(name: str) -> None:
    number, count, times, digits = TABLE[name]
    cells = readme_row(name)[1:]
    more = 2 if name == "S5" else digits  # only its interval has one decimal
    assert says([c for c in cells if " to " not in c], ["full"], number, count, times, more)
    assert says([c for c in cells if c.count(" to ") == 1], ["ic_inf", "ic_sup"], number, count, times, digits)
    if name in WITH_RANGE:
        assert says(cells, ["left_out_min", "left_out_max"], number, count, times, more)
    if count == "main":
        for half, version in ((0, KEPT), (1, AGAIN)):
            assert says(
                [c.split("; ")[half] for c in cells if c.count("; ") == 1], ["full"], number, version, times, digits
            )
    if count == KEPT:
        assert says(cells, ["full", "ic_inf", "ic_sup"], number, AGAIN, times, digits)


def test_the_rows_of_the_readme_that_count_departments() -> None:
    types = json.loads((HERE / "types.json").read_text(encoding="utf-8"))
    assert set(rows("verdicts.csv")[0]) == {"sentence", "shown_in_full", "verdict"}
    kept, again = types["departments_above_without_add_back"]
    assert readme_row("S14")[2:6] == ["18 of 18", "all", "\N{EN DASH}", f"{kept} of 18; {again} of 18"]
    assert f"true in {types['deletions_both_searches_cover_1']} of 18" in readme_row("S3")
    assert readme_row("S18")[3] == "not always within a tenth"
    assert readme_row("S18")[-1].startswith("too strong")
    assert readme_row("S6")[3:6] == ["\N{EN DASH}", "\N{EN DASH}", "fragile"]
    left = [cell("log_ratio", c, "longer", 1, 2) for c in ("left_out_min", "left_out_max")]
    assert (
        readme_row("S4")[3]
        == f"under 0.8 in {18 - types['municipal']['longer']['deletions_two_types_0.8']} of 18; {left[0]} to {left[1]}"
    )
    ends = [cell("log_ratio", c, "longer", 1, 2) for c in ("ic_inf", "ic_sup")]
    assert readme_row("S4")[4] == f"ratio {ends[0]} to {ends[1]}"
    text = (HERE / "README.md").read_text(encoding="utf-8")
    strong = sum(
        1 for v in text.splitlines() if v.startswith("| S") and v.split("|")[-2].strip().startswith("too strong")
    )
    assert strong == 9
    assert "Nine were too strong" in text


def test_the_tables_give_a_range_only_where_it_was_checked() -> None:
    shown = {r["number"] for r in rows("numbers.csv") if r["count"] not in munis.SEARCHES and r["left_out_min"]}
    assert shown == {"log_size_part", "log_men_18_29_1", "log_men_18_29_2", "log_minors"}
    assert all(bool(r["left_out_min"]) == bool(r["left_out_max"]) for r in rows("numbers.csv"))
    ranged = {n for n in TABLE if " to " in readme_row(n)[3] and TABLE[n][1] not in munis.SEARCHES}
    assert {n for n in ranged if n.startswith("S") or n.startswith("2")} == {"S13", "S20", "2013\N{EN DASH}2018", "S22"}


def test_the_answer_gives_no_range_that_the_table_words() -> None:
    """Above the tables, a figure over the refits without one department is in words, as in the table (amendment 1)."""
    answer = " ".join((HERE / "README.md").read_text(encoding="utf-8").split("## Verdicts")[0].split())
    over_refits = r"(?:department left out|without (?:any |one )?department) \(\d[\d.]*%? to \d"
    assert re.search(over_refits, "survives every department left out (1.1 to 9.9)")
    assert not re.search(over_refits, answer)
    assert "survives every department left out (at least 1.5 times the average each time)" in answer
    assert readme_row("S9")[3] == "1.5 or more in all 18"


def test_no_finding_is_marked_as_resting_on_one_department() -> None:
    text = (HERE / "README.md").read_text(encoding="utf-8")
    assert text.count("Some of these findings change noticeably when one department is left out.") == 1
    assert not re.search(r"\bleans\b", text, re.I)
    # A count of departments stands only in the rows about the types as a whole and in the row that counts departments
    counted = {v.split("|")[1].strip() for v in text.splitlines() if v.startswith("|") and re.search(r"\d+ of 18\b", v)}
    assert counted == {"S1", "S3", "S4", "S7", "S8", "S14"}
    assert "one department can change the size noticeably" in text  # the limit of every row that holds
    tables = (HERE / "verdicts.csv").read_text("utf-8") + (HERE / "types.json").read_text("utf-8")
    assert not re.search(r"leans|deletions_that_keep_it", tables)
    allowed = {
        "ari_departments_resampled",
        "ari_left_out_min",
        "deletions_both_searches_cover_1",
        "deletions_with_three_stable",
        "departments_above_without_add_back",
        "household_types_chosen",
        "municipal",
        "without_add_back",
    }
    assert set(json.loads((HERE / "types.json").read_text(encoding="utf-8"))) == allowed


def test_no_table_names_a_department() -> None:
    for name in ("numbers.csv", "verdicts.csv", "proof.csv"):
        assert not {"dep", "departamento", "department", "fuera"} & set(rows(name)[0]), name
    assert "dep" not in json.loads((HERE / "types.json").read_text(encoding="utf-8"))


def page(name: str) -> str:
    text = (ROOT / name).read_text(encoding="utf-8")
    if name == "README.md":  # finding 3 only
        text = text.split("### 3. ")[1].split("### 4. ")[0]
    return " ".join(text.split())


def cell(number: str, col: str, count: str = "main", scale: float = 1, digits: int = 1) -> str:
    r = next(r for r in rows("numbers.csv") if (r["number"], r["count"]) == (number, count))
    return f"{float(r[col]) * scale:.{digits}f}".replace("-", "\N{MINUS SIGN}")


def inside() -> dict[str, Any]:
    got: dict[str, Any] = json.loads((HERE / "inside.json").read_text(encoding="utf-8"))
    return got


HOMES, TOWNS = "docs/results-part3-households.md", "docs/results-part3-municipios.md"


def test_the_pages_give_the_municipal_figures_of_the_tables() -> None:
    types = json.loads((HERE / "types.json").read_text(encoding="utf-8"))
    best = types["municipal"]["longer"]
    other, passes = best["deletions_on_the_other_split"], best["deletions_two_types_0.8"]
    gap = [cell("earlier_gap", c, "published") for c in ("ic_inf", "ic_sup")]

    assert f"in {other} of 18 refits without one department the first is best again" in page("README.md")
    assert "Without some departments, types change: do not read its size" in page("README.md")
    towns = page(TOWNS)
    assert best["deletions_not_stable"] == 18
    assert "no number of types is stable, also when any one department is left out" in towns
    assert (
        f"passes this test in {passes} of 18 refits (10 with other random seeds), "
        f"and in {other} of the 18 the best split is the published" in towns
    )
    assert towns.count("so the size of the gap should not be read") == 2
    kept = [f"{v:.1f}".replace("-", "\N{MINUS SIGN}") for v in inside()["earlier_gap_types_kept"][1:]]
    assert f"from {kept[0]} to {kept[1]} points with these types, and from {gap[0]} to {gap[1]} if the types" in towns
    with (ROOT / "docs/checks/fit-audit/two_types_ratio.csv").open(encoding="utf-8") as f:
        better = next(csv.DictReader(f))
    said = "{:.2f} (95% CI {:.2f} to {:.2f})".format(*(float(better[c]) for c in ("estimado", "ic_inf", "ic_sup")))
    assert f"the ratio is {said}, so the data still cannot rule out no gap" in towns
    assert "is 0.59, under the bar of 0.8. This is fragile. As published" in towns


def test_the_pages_give_the_household_figures_of_the_tables() -> None:
    types = json.loads((HERE / "types.json").read_text(encoding="utf-8"))
    kept = "no add-back, types kept"
    homes_page = page(HOMES)
    above = types["departments_above_without_add_back"][0]
    last = (ROOT / "docs/checks/part3_households/leave_one_department_out.txt").read_text(encoding="utf-8").split()[-2:]
    share = [f"{100 * float(v):.1f}" for v in last]
    second = [cell("log_second_next", c, kept, digits=2) for c in ("full", "ic_inf", "ic_sup")]
    money = [cell("remesas_gap", c, scale=100) for c in ("full", "ic_inf", "ic_sup")]
    web = cell("internet_gap", "full", scale=100)
    none = [cell("without_emigrant", c, scale=100, digits=0) for c in ("full", "ic_inf", "ic_sup")]
    without = cell("without_emigrant", "full", kept, 100, 0)

    assert "own share when emigrants are put back" in homes_page
    assert f"when they are not, in {above} of the 18 (`docs/checks/part3-lean/`)" in homes_page
    assert f"a type-3 share between {share[0]}% and {share[1]}%, above" in homes_page
    assert inside()["no_add_back"]["type_2_highest_share"] == inside()["departments"] == 18
    assert "It is also highest inside each of the 18 departments" in homes_page
    assert f"({second[0]} times; {second[1]} to {second[2]} with departments as the unit" in homes_page
    lead = (
        f"({money[0]} points, {money[1]} to {money[2]}; without the add-back {cell('remesas_gap', 'full', kept, 100)})"
    )
    assert lead in homes_page
    assert {inside()[v]["type_3_least_internet"] for v in ("main", "no_add_back")} == {18}
    assert f"internet is there in each of the 18 departments, but its size is uncertain ({web} points)" in homes_page
    wide = [round(float(cell("lookalikes_per_100", c, digits=3)) * 28_357.95, -3) for c in ("ic_inf", "ic_sup")]
    assert f"it would be far wider: about {wide[0]:,.0f} to {wide[1]:,.0f}" in homes_page
    assert (
        f"the {none[0]}% without an emigrant could be {none[1]}% to {none[2]}%; without the add-back it is {without}%"
        in homes_page
    )
    card = page("docs/ds-audit-part3-households.md")
    assert f"in {above} of the 18 when they are not" in card


def test_type_3_has_less_of_the_goods_the_page_counts() -> None:
    with (ROOT / "reports/tipos_hogares/bienes.csv").open(encoding="utf-8") as f:
        table = list(csv.DictReader(f))
    other = {"remesas", "electricidad_red", "agua_dentro", "cocina_lena", "piso_tierra"}  # services, floor, money
    goods = {r["indicador"] for r in table} - other
    share = {(r["indicador"], r["tipo"]): float(r["cuota"]) for r in table}
    less = {g for g in goods if share[g, "3"] < min(share[g, "1"], share[g, "2"])}
    assert goods - less == {"estufa", "temazcal"}
    assert f"less of {len(less)} of the {len(goods)} goods asked about (not the stove or the temazcal)" in page(HOMES)


@pytest.mark.parametrize(
    ("name", "gone"),
    [
        ("README.md", "even less stable"),
        (TOWNS, "and is firmer"),
        (TOWNS, "about the same in both types"),
        (TOWNS, "therefore not simply"),
        (HOMES, "fewest goods and the most remittances"),
        (HOMES, "above the department's own share ("),
    ],
)
def test_the_sentences_that_were_too_strong_are_gone(name: str, gone: str) -> None:
    assert gone not in page(name)
