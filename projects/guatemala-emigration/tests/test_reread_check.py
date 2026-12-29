"""The re-read of the 2002 inputs: the page's figures come from the committed readings (docs/checks/reread)."""

import json

import pytest
from scipy.stats import binom

from tests.test_study_checks import ROOT, load

HERE = ROOT / "docs/checks/reread"


@pytest.fixture
def compare(monkeypatch: pytest.MonkeyPatch):
    """Return the comparison script."""
    return load(monkeypatch, "docs/checks/reread/compare.py")


def test_the_sample_is_the_one_the_seed_draws(monkeypatch: pytest.MonkeyPatch, compare) -> None:
    """The same seed gives the same cells in the same order, from strata of the stated sizes, with none set aside."""
    sample = load(monkeypatch, "docs/checks/reread/sample.py")
    cells = sample.index()
    drawn = sample.draw(cells)
    kept = compare.pd.read_csv(HERE / "sample.csv")
    assert drawn[["slot", "cell_id", "stratum"]].to_numpy().tolist() == (
        kept[["slot", "cell_id", "stratum"]].to_numpy().tolist()
    )
    assert sample.population(cells)["stratum"].value_counts().to_dict() == compare.STRATA
    assert not kept["cell_id"].str.split("|").str[1].isin(sample.SET_ASIDE).any()


def test_the_page_says_what_the_readings_give(compare) -> None:
    """The summary is recomputed from the readings and today's published values, and each figure is on the page."""
    cells = compare.compared()
    found = compare.summary(cells, {})
    assert found == json.loads((HERE / "summary.json").read_text(encoding="utf-8"))
    assert cells["name_agrees"].all()
    assert found["planted"] == {"read": 16, "caught": 16}
    page = (HERE / "README.md").read_text(encoding="utf-8")
    for name in ("twice", "column"):
        row = found[name]
        assert (row["published_wrong"], row["unsettled"]) == (0, 0)
        assert f"| {row['cells']:,} | {row['read']} | 0 | 0 | 0% to {100 * row['high']:.2f}% |" in page
    assert "| 138 | 138 (all) | 0 | 0 |" in page
    every = found["all_inputs"]
    assert f"at most {every['at_most_wrong']} cells, {100 * every['high']:.2f}%" in page


def test_the_exact_interval(compare) -> None:
    """With no error the bound has a closed form; with some, the binomial tails are 2.5% at each end."""
    assert compare.clopper_pearson(0, 500)[1] == pytest.approx(1 - 0.025 ** (1 / 500))
    low, high = compare.clopper_pearson(3, 400)
    assert binom.sf(2, 400, low) == pytest.approx(0.025)
    assert binom.cdf(3, 400, high) == pytest.approx(0.025)


def test_a_wrong_number_or_row_is_counted(compare) -> None:
    """A changed reading, or a name from another row, is a disagreement and counts until it is settled."""
    cells = compare.compared()
    at = cells.index[cells["stratum"] == "twice"][:2]
    cells.loc[at[0], "agrees"] = False
    cells.loc[at[1], "name_agrees"] = False
    row = compare.summary(cells, {cells["cell_id"][at[0]]: "reader_wrong"})["twice"]
    assert (row["differ"], row["reader_wrong"], row["unsettled"]) == (2, 1, 1)
    assert row["high"] == round(compare.clopper_pearson(1, 500)[1], 7)
    names = compare.pd.read_csv(compare.LONG).drop_duplicates(["cuadro", "departamento", "fila"])
    assert compare.closest_row("Mixco", "A1|Guatemala|7|hombres", names)
    assert not compare.closest_row("Mixco", "A1|Guatemala|6|hombres", names)


@pytest.fixture
def table16(monkeypatch: pytest.MonkeyPatch):
    """Return the script that reads table 16."""
    return load(monkeypatch, "docs/checks/reread/table16.py")


def test_table_16_holds_the_18_departments_and_agrees_with_the_readings(table16) -> None:
    """All 72 cells and 12 repeats, none set aside; the reading part of the summary is recomputed."""
    kept = table16.pd.read_csv(HERE / "table16_sample.csv")
    assert table16.sample().equals(kept)
    assert not set(kept["departamento"]) & table16.SET_ASIDE
    assert set(kept["departamento"]) | table16.SET_ASIDE == set(table16.DEPT_CODES)
    found = json.loads((HERE / "table16_summary.json").read_text(encoding="utf-8"))["reading"]
    assert table16.reading() == found
    assert (found["cells"], found["differ"], found["planted_caught"]) == (72, 0, 12)


def test_a_wrong_share_of_table_16_is_counted(table16, monkeypatch: pytest.MonkeyPatch) -> None:
    """One published share changed in its last digit is one disagreement."""
    ours = table16.published()
    ours.iloc[3, 0] += 0.1
    monkeypatch.setattr(table16, "published", lambda: ours)
    assert table16.reading()["differ"] == 1


def test_the_baseline_comes_back_and_a_common_factor_does_not_move_it(table16) -> None:
    """The study's 3.447077 points, also when every rate is multiplied by the same number."""
    data = table16.pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    rates = data.groupby("departamento")[table16.pb.EARLIER].first().to_dict()
    assert round(table16.baseline(data, rates), 6) == 3.447077
    assert table16.baseline(data, {d: 1.1 * r for d, r in rates.items()}) == pytest.approx(3.447077, abs=1e-5)


def test_the_page_shows_the_sizes_that_matter() -> None:
    """Each row of the table of errors comes from the summary."""
    found = json.loads((HERE / "table16_summary.json").read_text(encoding="utf-8"))["matters"]
    page = (HERE / "README.md").read_text(encoding="utf-8")
    for name in ("last_digit", "one_digit", "one_digit_total_still_between_parts", "lost_decimal_point"):
        row = found[name]
        assert f"({row['tried']} " in page
        assert f"| {row['lowest']:+.2f} | {row['highest']:+.2f} |" in page
    sizes = found["smallest_error_in_a_share"]
    assert (sizes["0.05"]["points"], sizes["0.5"]["points"]) == (0.4, 2.6)
    assert found["one_digit"]["at_least_0.5"] == 63
    assert found["one_digit_total_still_between_parts"]["at_least_0.5"] == 0
