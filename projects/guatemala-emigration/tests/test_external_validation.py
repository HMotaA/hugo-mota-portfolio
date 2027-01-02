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
    "Among people whom households listed as having left and still being abroad, women's odds were 0.23 times men's "
    "(0.17 to 0.31) in the model (2008-2018), 0.29 in the published rates (2008-2017). One US survey points to a "
    "narrower gap over 2016-2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-"
    "citizens with no spouse there (groups chosen after the figures were read). But in 2018 people living there "
    "without a spouse, partner, parent or child give about 0.25, close to the census (exploratory, one survey year; "
    "living so may itself select men). Border arrests, returns from Mexico and a remittance survey, each taken whole, "
    "do not clearly: 0.28 to 0.31. Returns from the United States point the other way, to a wider gap: 0.10. If the "
    "US survey is right, the gap is narrower than ours; if not, it may be near ours, or wider. Which "
    "source is right, we cannot tell: the survey counts people living there, arrests and returns count other "
    "people or events, and the remittance survey asks households too. We cannot tell whether households that left "
    "whole explain the difference."
)
# The README and the site give the short form, with a link to the page that has every source.
SHORT_VERDICT = (
    "Among people whom households listed as having left and still being abroad, women's odds were 0.23 times men's "
    "(0.17 to 0.31) in the model (2008-2018). These are odds, not shares: women were 21.5% of those listed with a "
    "year. Outside sources count different people, and disagree: 0.10 for people returned from the US, "
    "0.71 for adults aged 26-59 in the US survey, ages and years matched. Three other sources, and one group in that "
    "survey, lie close to the census (0.25 to 0.31). If the survey is right, the gap is narrower; if not, perhaps near "
    "ours or wider. We cannot tell which. Size and cause stay open (added after the results)."
)
# What the short form leaves out, since 2027-01-01, stays on the page it links to.
ONE_CLICK_AWAY = (
    "0.59 for everyone",
    "0.45 for non-citizens with no spouse there (groups chosen after the figures were read)",
    "give about 0.25, close to the census (exploratory, one survey year; living so may itself select men)",
    "aged 10-59 who had entered since 2008",
    "We cannot tell whether households that left whole explain the difference.",
    "20.7% at ages 10-59, for departures of 2008-2017 (18 departments)",
    "All these are odds, not shares.",
    "the recalibration map moves it to 0.29",
    "40.1% pooled",
    "give 0.71",
)
# The changelog keeps the older sentence, from before each figure had its own years and before the finer group.
TOO_STRONG = "closest to those a household can still list"
DATED_VERDICT = (
    VERDICT.replace("no spouse there (", f"no spouse there, {TOO_STRONG} (")
    .replace(VERDICT[VERDICT.index("But in 2018") : VERDICT.index("Border")], "")
    .replace("left and still", "left in 2008-2017 and still")
    .replace(
        "If the US survey is right, the gap is narrower than ours; if not, it may be near ours, or wider. "
        "Which source is right, we cannot tell: the survey",
        "We lean towards the US survey, a judgement: it",
    )
    .replace("there, arrests", "there, while arrests")
    .replace("model (2008-2018)", "model")
    .replace("rates (2008-2017)", "rates")
)
SHORT = ("README.md", "site/src/manifest/ManifestTable.tsx")
OLD = (
    "narrower gap, 0.59 over",
    "probably too wide",
    "probably not all",
    "Outside sources suggest",
    "sets the verdict)",
    "0.10 to 0.31",
    "can still list (",  # the phrase found too strong on 2027-01-01
    "the group closest to people whom",
    "We lean towards",  # dropped on 2027-01-01, with the two below
    "Preferring the survey",
    "Women may be missed more than men",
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
    dated = DATED_VERDICT if name == "CHANGELOG.md" else VERDICT
    assert (SHORT_VERDICT if name in SHORT else dated) in text
    if name != "CHANGELOG.md":  # it keeps the old sentence, dated
        quoted = 'This page offered "probably not all", which is stronger than its own verdict.'
        assert not [part for part in OLD if part in text.replace(quoted, "")]
    assert "too wide, because" not in text
    assert "likely reason is that the census" not in text
    assert "The gap between men and women is firm" not in text


def test_the_short_verdict_gives_the_figures_of_the_long_one():
    numbers = re.compile(r"\d+\.\d+")
    short, long = numbers.findall(SHORT_VERDICT), [float(n) for n in numbers.findall(VERDICT)]
    matched = pd.read_csv(HERE.parent / "matched-cohort/comparison.csv").iloc[0]  # ages 26-59, as counted
    added = round(matched["implied_from_model"], 2)
    men, women = v.census_sex()["all"]
    share = round(100 * women / (men + women), 1)
    assert f"These are odds, not shares: women were {share}% of those listed with a year." in SHORT_VERDICT
    assert {float(n) for n in short} <= {*long, added, share}
    wider = min(long)
    assert f"{wider:.2f} for people returned from the US, {added:.2f} for adults" in SHORT_VERDICT
    assert wider < 0.23 < added  # a wider gap, and a narrower one


def test_the_short_form_stays_short_and_loses_nothing():
    """At most 125 words on the site and 135 in the README; the rest is one click away."""
    root = HERE.parents[2]
    page = " ".join((root / "docs/checks/external-validation/README.md").read_text(encoding="utf-8").split())
    page = page.replace("\u2013", "-")
    assert not [part for part in ONE_CLICK_AWAY if part not in page]
    site = (root / "site/src/manifest/ManifestTable.tsx").read_text(encoding="utf-8")
    note = re.search(r'SEX_GAP_NOTE =\s*"(.*?)";', site)
    assert note is not None
    assert len(note[1].split()) <= 125
    assert "docs/checks/external-validation/README.md" in site.split("SEX_GAP_SOURCE =")[1].split(";")[0]
    readme = (root / "README.md").read_text(encoding="utf-8")
    bullet = "Fewer women than men left" + readme.split("- **Fewer women than men left")[1].split("\n- **")[0]
    assert "(docs/checks/external-validation/README.md)" in bullet
    assert len(re.sub(r"\]\([^)]*\)", "", bullet).split()) <= 135


def test_pages_quote_the_computed_shares(sources):
    t = v.sensitivity(sources).set_index(["group", "survey"])["women_share"]
    pooled, last = (t[("everyone", k)] for k in ("2016-2019 pooled", "2018"))
    for name in ("CHANGELOG.md", "docs/results-part4.md"):
        text = (HERE.parents[2] / name).read_text(encoding="utf-8")
        assert f"{pooled:.1%}" in text
        assert f"{last:.1%}" in text


def test_the_sentence_gives_the_computed_figures(sources, sex):
    """The pooled survey, the three other sources near our figure, and the one that points the other way."""
    t = v.sensitivity(sources).set_index(["group", "survey"])
    pooled = t.loc[("everyone", "2016-2019 pooled"), "implied_or"]
    closest = t.loc[("noncitizens, no spouse at home", "2016-2019 pooled")]
    whole = sex[~sex["source"].str.startswith("ACS") & ~sex["source"].str.contains("2008-2022")]
    assert len(whole) == 4
    assert f"2016-2019: {pooled:.2f} for everyone" in VERDICT
    assert f"and {closest['implied_or']:.2f} for non-citizens with no spouse there" in VERDICT
    assert v.OR_HI < closest["undercount_recent"] < v.OR_HI + 0.05 < closest["implied_or"]
    odds = whole.set_index("source")["implied_or"]
    wider = odds.pop("Returned from the United States, 2017-2018")
    assert f"do not clearly: {odds.min():.2f} to {odds.max():.2f}." in VERDICT
    assert f"to a wider gap: {wider:.2f}." in VERDICT
    low, high = 0.17, 0.31  # the interval of 0.23
    assert wider < low < odds.min()
    assert round(odds.max(), 2) <= high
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


def test_the_census_of_2002_is_beside_ours_and_no_reading_is_chosen(sources, sex):
    """The 2018 share is recomputed from the published table; the 2002 figures are the copied ones."""
    got = sources[sources["id"].isin(["maguid_2008", "lozano_2005"])].set_index(["id", "sex"])["value"]
    before = got["maguid_2008", "women"]
    assert round(100 * 100 / (100 + got["maguid_2008", "men"]), 1) == before
    men, women = v.census_sex()["all"]
    past = f"{before:.1f}% of the {got['maguid_2008', 'both']:,.0f} emigrants reported"
    ours, listed = f"{women / (men + women):.1%}", f"{men + women:,.0f}"
    root = HERE.parents[2]
    pages = {name: " ".join((root / name).read_text(encoding="utf-8").split()) for name in SAYS_IT}
    for name in ("README.md", "docs/checks/external-validation/README.md"):
        assert past in pages[name]
    beside = ("README.md", "docs/data-card.md", "docs/results-part4.md", "docs/checks/external-validation/README.md")
    for name in (*beside, "CHANGELOG.md"):
        page = pages[name].lower()
        assert ours in page, name
        assert listed in page, name
        assert "after the results, from outside sources" in page, name
        assert "changes no result" in page or "no result changes" in page, name
    for name in ("README.md", "docs/data-card.md", "docs/results-part4.md"):
        assert "Four readings, which can combine, are open and we choose none:" in pages[name]
    both = f"{before:.1f}% (22 departments) against {ours} in our 2018 tables (18 departments)"
    undated = v.census_sex()["undated too"]
    page = pages["docs/checks/external-validation/README.md"]
    assert f"a larger share of women, {both}, but its question was different" in page  # the site links to it
    assert f"{undated[1] / sum(undated):.1%} of {sum(undated):,.0f}" in page
    share = got["lozano_2005", "women"] / got["lozano_2005", "both"]
    assert f"{share:.1%} women among {got['lozano_2005', 'both']:,.0f}" in page
    table = pd.read_csv(HERE / "sensitivity.csv")  # the committed table, and the same figures recomputed
    for t in (table, v.sensitivity(sources)):
        rounds = t[t["group"] == "everyone"].set_index("survey")["women_share"]
        pooled = rounds.pop("2016-2019 pooled")
        assert len(rounds) == 4
        said = f"{pooled:.1%} women over its 2016 to 2019 rounds ({rounds.min():.1%} to {rounds.max():.1%} by year)"
        assert f"**A US survey is nearer the 2002 share:** {said} among Guatemalans aged 10-59" in page
    all_22 = sources[(sources["id"] == "census_22") & (sources["sex"] == "women")]["value"].item()
    for name in beside:
        assert f"{all_22}%" in pages[name], name
    assert not sex["source"].str.contains("Maguid|Lozano").any()


def test_the_answer_gives_the_largest_and_the_smallest_ratio(sex):
    """The rule asks for both in the answer, not only in the table."""
    top, low = (sex.loc[f(sex["recording_ratio"])] for f in (pd.Series.idxmax, pd.Series.idxmin))
    assert top["source"].startswith("Returned from the United States")
    assert low["source"].startswith("Border Patrol arrests, adults in families")
    answer = (HERE / "README.md").read_text(encoding="utf-8").split("## Answer")[1].split("\n## ")[0]
    assert f"{top['recording_ratio']:.2f} for people returned from the United States" in answer
    assert f"{low['recording_ratio']:.2f} for adults arrested at the border in families" in answer
