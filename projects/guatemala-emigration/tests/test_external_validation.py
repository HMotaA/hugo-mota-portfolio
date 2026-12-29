"""Outside sources: the copied figures add up, the methods can fail, and the README says what was computed."""

import importlib.util
import re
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
    assert "### Where 0.3 to 0.7 comes from" in words()
    assert "all within one survey" in words()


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
    "Among people whom households listed as having left in 2008-2017 and still being abroad, women's odds were 0.23 "
    "times men's (0.17 to 0.31) in the model, 0.29 in the published rates. One US survey points to a narrower gap "
    "over 2016-2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with "
    "no spouse there, closest to those a household can still list (groups chosen after the figures were read). "
    "Border arrests, returns and a remittance survey, each taken whole, do not clearly: 0.10 to 0.31. We lean "
    "towards the US survey, a judgement: it counts people living there, while arrests and returns count other "
    "people or events, and the remittance survey asks households too. We cannot tell whether households that left "
    "whole explain the difference."
)
# The site says the same for a reader who has only the paragraph: what each figure counts, and no clause left hanging.
SITE_VERDICT = (
    "Among people whom households listed as having left in 2008-2017 and still being abroad, women's odds were 0.23 "
    "times men's (0.17 to 0.31) in the model, 0.29 in the published rates. That 0.23 takes the 18 departments "
    "together, so those with more departures weigh more; in the average department the model's odds were 0.25 times "
    "(0.19 to 0.34). One US survey points to a narrower gap over 2016-2019: 0.59 for everyone, even families with "
    "nobody left to list them, and 0.45 for non-citizens with no spouse there, closest to those a household can still "
    "list (groups chosen after the figures were read). Border arrests, returns and a remittance survey do not clearly "
    "point to a narrower gap: counting everyone that each of them covers, they give 0.10 to 0.31. We lean towards the "
    "US survey, a judgement: it counts people living there, while arrests and returns count other people or events, "
    "and the remittance survey asks households too. We cannot tell whether households that left whole explain the "
    "difference."
)
SITE_NOTE = "site/src/manifest/ManifestTable.tsx"
OLD = (
    "narrower gap, 0.59 over",
    "probably too wide",
    "probably not all",
    "Outside sources suggest",
    "sets the verdict)",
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
    "docs/checks/whole-households/README.md",
    "site/src/manifest/ManifestTable.tsx",
)


@pytest.mark.parametrize("name", SAYS_IT)
def test_every_page_that_states_the_gap_carries_the_same_verdict(name):
    text = " ".join((HERE.parents[2] / name).read_text(encoding="utf-8").split()).replace("\u2013", "-")
    assert (SITE_VERDICT if name == SITE_NOTE else VERDICT) in text
    if name != "CHANGELOG.md":  # it keeps the old sentence, dated
        quoted = 'This page offered "probably not all", which is stronger than its own verdict.'
        assert not [part for part in OLD if part in text.replace(quoted, "")]
    assert "too wide, because" not in text
    assert "likely reason is that the census" not in text
    assert "The gap between men and women is firm" not in text


def test_the_site_gives_the_figures_of_the_other_pages_and_leaves_no_clause_hanging():
    numbers = re.compile(r"\d+\.\d+|\d{4}")
    average = ["0.25", "0.19", "0.34"]
    site = [n for n in numbers.findall(SITE_VERDICT) if n not in average]
    assert sorted(site) == sorted([*numbers.findall(VERDICT), "0.23"])  # 0.23 is named again beside the average
    assert "do not clearly:" not in SITE_VERDICT


def test_pages_quote_the_computed_shares(sources):
    t = v.sensitivity(sources).set_index(["group", "survey"])["women_share"]
    pooled, last = (t[("everyone", k)] for k in ("2016-2019 pooled", "2018"))
    for name in ("CHANGELOG.md", "docs/results-part4.md"):
        text = (HERE.parents[2] / name).read_text(encoding="utf-8")
        assert f"{pooled:.1%}" in text
        assert f"{last:.1%}" in text


def test_the_sentence_gives_the_computed_figures(sources, sex):
    """The pooled survey, and the lowest and highest of the four other sources taken whole."""
    t = v.sensitivity(sources).set_index(["group", "survey"])
    pooled = t.loc[("everyone", "2016-2019 pooled"), "implied_or"]
    closest = t.loc[("noncitizens, no spouse at home", "2016-2019 pooled")]
    whole = sex[~sex["source"].str.startswith("ACS") & ~sex["source"].str.contains("2008-2022")]
    assert len(whole) == 4
    assert f"2016-2019: {pooled:.2f} for everyone" in VERDICT
    assert f"and {closest['implied_or']:.2f} for non-citizens with no spouse there" in VERDICT
    assert v.OR_HI < closest["undercount_recent"] < v.OR_HI + 0.05 < closest["implied_or"]
    assert f"{whole['implied_or'].min():.2f} to {whole['implied_or'].max():.2f}." in VERDICT
    assert v.reading_sex(v.OR / pooled) == sex.iloc[0]["reading"]


def test_each_row_of_the_table_names_its_census_base(sex):
    lines = (HERE / "README.md").read_text(encoding="utf-8").splitlines()
    for row in sex.itertuples():
        line = next(x for x in lines if x.startswith(f"| {row.source} |"))
        assert line.split(" | ")[4].startswith(f"{row.census_share:.1%}, "), row.source
        assert ("not read" in line) == ("2008-2022" in row.source)


def test_the_earlier_comparison_is_credited_and_not_counted_as_a_source(sources, sex):
    listed, arrived = sources.loc[sources["id"] == "wb_2022", "value"]
    said = f"women are {listed:.0f}% of the emigrants listed and {arrived:.0f}% of those who arrived in 2017-2019."
    for name in ("docs/checks/external-validation/README.md", "docs/results-part4.md", "docs/model-card.md"):
        text = (HERE.parents[2] / name).read_text(encoding="utf-8").replace("\u2013", "-")
        assert said + " It uses the same US survey, so it is not another independent source." in text
    assert not sex["source"].str.contains("World Bank").any()


def test_the_reading_by_group_is_the_rule_s(sources):
    t = v.sensitivity(sources).set_index(["group", "survey"])
    row = t.loc[("noncitizens, no spouse at home", "2016-2019 pooled")]
    first = v.OR / t.loc[("noncitizens, no spouse at home", "2016"), "undercount_recent"]
    everyone = v.OR / t.loc[("everyone", "2016-2019 pooled"), "implied_or"]
    ratio = v.OR / row["implied_or"]
    assert f"R is {ratio:.2f}, not {everyone:.2f} as for everyone" in words()
    assert f"R is {v.OR / row['undercount_recent']:.2f}, and in the survey of 2016 alone {first:.2f}" in words()
    assert "Mexican" in v.reading_sex(ratio)
    assert v.reading_sex(first).startswith("agrees")


def test_order_of_departments_per_person_and_with_two_bases(table):
    ranks = v.rank_table(table)
    r = ranks[(ranks["group"] == "18 departments") & (ranks["version"] == "rate per person of 2002")]
    r = r[r["source"].str.contains("2024")].iloc[0]
    said = f"{r['rho']:.2f} ({r['boot_lo']:.2f} to {r['boot_hi']:.2f}; {r['bw_lo']:.2f} to {r['bw_hi']:.2f})"
    assert f'per person of 2002 it is {said}, "{r["reading"]}"' in words()
    study = table["emigrant_households"] / table["households"], table["emigrants"] / table["people2002"]
    back = table["returns_us_2017"] / table["people2002"], table["returns_us_2017"] / table["households"]
    one, two = (v.spearman(x.to_numpy(), y.to_numpy()) for x, y in zip(study, back, strict=True))
    assert f"2017 gives {one:.2f} or {two:.2f}" in words()
