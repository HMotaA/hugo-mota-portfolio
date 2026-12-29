"""Outside sources: the copied figures add up, the methods can fail, and the README says what was computed."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent.parent / "docs/checks/external-validation"
_spec = importlib.util.spec_from_file_location("external_validation", HERE / "validate.py")
v = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v)


@pytest.fixture(scope="module")
def sources():
    return v.read_sources()


@pytest.fixture(scope="module")
def sex(sources):
    return v.sex_table(sources)


@pytest.fixture(scope="module")
def table(sources):
    return v.departments(sources)


def words():
    return " ".join((HERE / "README.md").read_text(encoding="utf-8").split())


def test_copied_figures_add_up_to_the_totals_printed_by_each_source(sources):
    total = lambda i: tuple(v.by_sex(sources, i))  # noqa: E731
    assert total("acs2018_all") == (191_787, 145_152)
    assert total("acs2018_10_59") == (170_300, 120_646)
    assert total("acs2018_26_59") == (88_967, 71_723)
    assert total("acs2019_all") == (231_619, 160_585)
    assert total("acs2017_all") == (158_932, 113_826)
    assert total("trac_year") == total("trac_group") == (915_250, 401_987)
    by_id = sources.groupby("id")["value"].sum()
    assert by_id["iom_returns_sex"] == 67_343 + 94_306
    assert by_id["returns_us_2017"] == 32_833
    assert by_id["returns_all_2018"] == 89_822  # the page prints 94,306: 4,484 have no department
    assert by_id["returns_all_2024"] == 76_768
    assert by_id["senders_2016"] == by_id["iom2016_sex"] == 1_860_287
    assert abs(by_id["remittances_2016"] - 7_164_908_055) <= 1  # the source's own rounding


def test_every_figure_has_its_source_and_every_department_is_there_once(sources):
    assert not sources.isna().any().any()
    assert sources["url"].str.startswith("https://").all()
    d = sources[sources["area"].str.match(r"^\d+ ")]
    assert (d.groupby("id")["area"].nunique() == 22).all()
    assert not d.duplicated(["id", "area"]).any()


def test_recording_ratio_gives_a_planted_loss_back():
    men, women = 1000.0, 700.0
    for loss in (1.0, 0.49, 0.23):
        seen = v.share(men * 0.6, women * 0.6 * loss)
        assert v.recording_ratio(seen, v.share(men, women)) == pytest.approx(loss)


def test_four_surveys_add_up_and_undercount_moves_the_right_way(sources, sex):
    t = v.sensitivity(sources).set_index(["group", "survey"])
    assert t.loc[("everyone", "2018"), "implied_or"] == pytest.approx(sex.iloc[0]["implied_or"])
    assert t.loc[("everyone", "2016-2019 pooled"), "men"] == 125_520 + 143_722 + 170_300 + 226_290
    assert (t["undercount_recent"] < t["undercount_average"]).all()
    assert (t["undercount_average"] < t["implied_or"]).all()
    average, _ = v.undercount_factors(sources)
    assert average == pytest.approx(0.90 / 0.99)
    pd.testing.assert_frame_equal(pd.read_csv(HERE / "sensitivity.csv"), t.reset_index().round(4), check_dtype=False)


def test_the_range_we_state_covers_the_rows_it_comes_from(sources, sex):
    us = sex[sex["source"].str.startswith("ACS")]["implied_or"]
    low = v.sensitivity(sources)["undercount_recent"].min()
    assert (round(low, 1), round(us.max(), 1)) == (0.3, 0.7)
    assert "roughly 0.3 to 0.7, a sensitivity range, not a confidence interval" in words()


def test_no_undercount_leaves_the_odds_as_they_are(sources):
    none = sources.copy()
    none.loc[none["measure"] == "percent missed by the ACS", "value"] = 0
    assert v.undercount_factors(none) == pytest.approx((1, 1))


def test_reading_follows_the_rule_at_its_limits():
    assert v.reading_sex(0.70).startswith("agrees")
    assert "Mexican" in v.reading_sex(0.69)
    assert "more than any loss" in v.reading_sex(0.48)
    assert "not safe" in v.reading_sex(0.31)


def test_departments_set_aside_never_enter(table, tmp_path, monkeypatch, sources):
    assert len(table) == 18
    assert not set(table.index) & v.SET_ASIDE
    assert not table.isna().any().any()
    folder = tmp_path / "data/derived"
    folder.mkdir(parents=True)
    pd.DataFrame({"departamento": [1, 12]}).to_csv(folder / "dataset_dev.csv", index=False)
    monkeypatch.setattr(v, "PROJECT", tmp_path)
    with pytest.raises(ValueError, match="set aside"):
        v.departments(sources)


def test_rank_method_agrees_with_scipy_and_can_say_no(table):
    x = (table["emigrant_households"] / table["households"]).to_numpy()
    y = (table["returns_us_2017"] / table["households"]).to_numpy()
    assert v.spearman(x, y) == pytest.approx(spearmanr(x, y).statistic)
    assert v.reading_rank(v.intervals(x, x + 0.01)) == "ranks alike"
    assert v.reading_rank(v.intervals(x, -x)) == "disagrees"
    shuffled = np.random.default_rng(3).permutation(y)
    assert v.reading_rank(v.intervals(x, shuffled)) in {"no agreement shown", "disagrees"}


def test_written_tables_are_what_the_script_computes(sex, table):
    pd.testing.assert_frame_equal(pd.read_csv(HERE / "sex.csv"), sex.round(4), check_dtype=False)
    pd.testing.assert_frame_equal(
        pd.read_csv(HERE / "departments.csv"), v.rank_table(table).round(3), check_dtype=False
    )


def test_readme_says_what_was_computed(sex, table, sources):
    text, first, r = words(), sex.iloc[0], v.report(sources)
    assert f"{first['women_share']:.1%} ({first['lo']:.1%} to {first['hi']:.1%})" in text
    assert f"record {100 * first['recording_ratio']:.0f} women for every 100 men" in text
    low, high = (r[f"implied OR, verdict row, {k}, both errors"] for k in ("low", "high"))
    assert f"{first['implied_or']:.2f} of the first row" in text
    assert f"{low:.2f} to {high:.2f} with sampling error added" in text
    for row in sex.itertuples():
        assert f"| {row.women_share:.1%} | {row.recording_ratio:.2f} |" in text, row.source
    for row in v.sensitivity(sources).itertuples():
        if row.survey.endswith("pooled"):
            cells = (row.implied_or, row.undercount_average, row.undercount_recent)
            assert f"| {row.women_share:.1%} | " + " | ".join(f"{x:.2f}" for x in cells) + " |" in text, row.group
    ranks = v.rank_table(table)
    main = ranks[(ranks["group"] == "18 departments") & (ranks["version"] == "rate per household")]
    for row in main.itertuples():
        assert f"{row.rho:.2f} ({row.boot_lo:.2f} to {row.boot_hi:.2f}; {row.bw_lo:.2f} to {row.bw_hi:.2f})" in text
    assert f"{r['true men per man counted for the census mix to hold']:.1f} men" in text
    men, women = (r[f"{k} listed per 100 in the US"] for k in ("men", "women"))
    assert f"about {men:.0f} men and {women:.0f} women" in text


VERDICT = (
    "0.23 times men's (0.17 to 0.31)",
    "gap is probably too wide",
    "roughly 0.3 to 0.7, a sensitivity range, not a confidence interval",
    "Households that left whole",
    "may explain part of this, but probably not all",
)
SAYS_IT = (
    "README.md",
    "CHANGELOG.md",
    "docs/results-part2.md",
    "docs/results-part4.md",
    "docs/model-card.md",
    "docs/data-card.md",
    "docs/checks/bias-analysis/README.md",
    "docs/checks/undercount/README.md",
    "docs/checks/external-validation/README.md",
    "site/src/manifest/ManifestTable.tsx",
)


@pytest.mark.parametrize("name", SAYS_IT)
def test_every_page_that_states_the_gap_carries_the_same_verdict(name):
    text = " ".join((HERE.parents[2] / name).read_text(encoding="utf-8").split())
    missing = [part for part in VERDICT if part not in text]
    assert not missing
    assert "too wide, because" not in text
    assert "likely reason is that the census" not in text  # docs/checks/whole-households: probably not the only one
    assert "The gap between men and women is firm" not in text


def test_pages_quote_the_computed_shares(sources):
    t = v.sensitivity(sources).set_index(["group", "survey"])["women_share"]
    pooled, last = (t[("everyone", k)] for k in ("2016-2019 pooled", "2018"))
    for name in ("CHANGELOG.md", "docs/results-part4.md"):
        text = (HERE.parents[2] / name).read_text(encoding="utf-8")
        assert f"{pooled:.1%}" in text
        assert f"{last:.1%}" in text
