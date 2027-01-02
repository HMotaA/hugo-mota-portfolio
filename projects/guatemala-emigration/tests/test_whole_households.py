"""Households that left whole: copied figures add up, the test can come out either way, the README matches."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent.parent / "docs/checks/whole-households"
_spec = importlib.util.spec_from_file_location("whole_households", HERE / "account.py")
a = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(a)


@pytest.fixture(scope="module")
def data():
    return a.read()


@pytest.fixture(scope="module")
def table(data):
    return pd.DataFrame(
        [dict(survey=v, base=b) | a.try_whole(a.draws(*data, v, b)) for b in a.BASES for v in a.SURVEYS]
    )


def words():
    return " ".join((HERE / "README.md").read_text(encoding="utf-8").split())


def test_copied_figures_add_up_to_totals_printed_elsewhere(data):
    s, _ = data
    total = lambda i, x: a.pick(s, i, x)["value"].sum()  # noqa: E731
    assert (total("relation", "men"), total("relation", "women")) == (170_300, 120_646)
    assert a.pick(s, "wives", "women", "own child")["value"].sum() == 37_540
    assert total("mothers_no_spouse", "women") == 7_299 + 7_269 + 4_451
    assert (total("married_since_2008", "women"), total("married_since_2008", "men")) == (29_016, 19_764)
    assert a.pick(s, "minors", "women")["value"].sum() == 18_289
    assert a.pick(s, "minors", "men")["value"].sum() == 26_125
    year = s[s["id"] == "trac_family_year"].groupby("measure")["value"].sum()
    assert year.to_dict() == {"family_adult": 194_479, "family_child": 224_794, "child_alone": 253_384}
    d = s[s["id"] == "dwellings_department"]
    empty = d["measure"].str.startswith("empty")
    assert (d.loc[~empty, "value"].sum(), d.loc[empty, "value"].sum()) == (3_942_042, 628_281)
    assert not s.isna().any().any()
    assert s["url"].str.startswith("https://").all()


def test_families_partition_the_survey_and_the_middle_never_passes_the_most(data):
    f = a.families(*data)
    assert f.groupby("sex")["most"].sum().to_dict() == {"men": 170_300, "women": 120_646}
    assert (f["middle"] <= f["most"]).all()
    assert (f["most"] > 0).all()


def test_a_child_under_6_only_cannot_have_been_born_before_an_entry_in_2012():
    t = pd.DataFrame(dict(period=["2012", "2013", "2010", "2015"], value=[1, 10, 100, 1000],
                          measure=["under 6 only", "under 6 only", "both ages", "no own child"]))  # fmt: skip
    assert a.child_before(t) == 110


def world(whole_women, whole_men, extra_women=0.0):
    """A made-up country where the census misses whole households, and perhaps also women not reported."""
    one = np.ones(100)
    d = {("listed", "men"): 160 * one, ("listed", "women"): 40 * one}
    d |= {(k, x): v * one for k in ("middle", "most") for x, v in (("women", whole_women), ("men", whole_men))}
    d |= {("abroad", "women"): (40 + whole_women + extra_women) * one, ("abroad", "men"): (160 + whole_men) * one}
    return d


def test_the_test_finds_a_planted_answer_and_its_opposite():
    yes, no = (pd.DataFrame([a.try_whole(world(100, 60, x))]) for x in (0, 60))
    assert a.verdict(yes) == "enough alone"
    assert a.verdict(no) == "not enough alone"
    assert a.verdict(pd.concat([yes, no])) == "cannot tell"


def test_too_many_men_is_not_enough():
    d = world(100, 60)
    d["middle", "men"] = d["middle", "men"] + 1
    d["middle", "women"] = d["middle", "women"] + 50
    assert a.try_whole(d)["p_middle_reaches"] == 0


def test_saved_tables_are_what_the_script_makes(data, table):
    saved = pd.read_csv(HERE / "account.csv")
    pd.testing.assert_frame_equal(saved, table.round(4), check_dtype=False, atol=2e-4, rtol=1e-6)
    pd.testing.assert_frame_equal(pd.read_csv(HERE / "reasons.csv"), a.reasons(*data).round(4), atol=2e-4)
    pd.testing.assert_frame_equal(pd.read_csv(HERE / "timing.csv"), a.timing(data[1]).round(4), atol=2e-4)


def test_the_gap_by_hand(table):
    row = table[(table["survey"] == "average undercount") & (table["base"] == "everyone declared")].iloc[0]
    in_us = (991_516 / 1_118_115 + 0.971) / 2
    assert row["gap_women"] == pytest.approx(120_646 / 0.99 - row["listed_women"], rel=0.01)
    assert row["listed_men"] + row["listed_women"] == pytest.approx(
        180_356 * 301_069 / 229_835 * in_us * 0.9686, rel=0.01
    )


def test_readme_states_the_computed_numbers(data, table):
    s, e = data
    text = words()
    assert a.verdict(table) == "cannot tell"
    assert 'the verdict is "cannot tell"' in text
    for _, r in table.iterrows():
        assert f"{r['share_middle']:.1%}" in text
        assert f"{r['share_most']:.1%}; {r['p_most_reaches']:.0%}" in text
    need = [a.mix_check(s, r["target"], r["share_listed"])["needed"] for _, r in table.iterrows()]
    assert f"{min(need):.0%} to {max(need):.0%} of all emigrants" in text
    old = [a.mix_check(s, r["target"], r["share_listed"])["needed_15"] for _, r in table.iterrows()]
    assert f"{min(old):.0%} to {max(old):.0%}** would be needed" in text
    for v in a.families(s, e)[["most", "middle"]].to_numpy().ravel():
        assert f"{v:,.0f}" in text
    d, r = a.dwellings(s), a.arrests(s, e)
    assert f"{d['rho']:.2f}, {d['bw_lo']:.2f} to {d['bw_hi']:.2f}" in text
    assert round(d["excess"], -3) == 185_000
    assert f"at most {r['early_most']:.0%}" in text
    assert f"{r['women_in_families']:.0%} [C]" in text


PAGES = (
    "docs/results-part4.md",
    "docs/data-card.md",
    "docs/model-card.md",
    "docs/checks/external-validation/README.md",
    "README.md",
    "CHANGELOG.md",
    "docs/results-part2.md",
    "docs/checks/bias-analysis/README.md",
    "docs/checks/undercount/README.md",
    "site/src/manifest/ManifestTable.tsx",
)


@pytest.mark.parametrize("name", PAGES)
def test_every_page_carries_the_verdict_of_the_rule(name, table):
    """The rule says "cannot tell", so no page may say more."""
    text = " ".join((HERE.parents[2] / name).read_text(encoding="utf-8").split())
    said = f"We {a.verdict(table)} whether households that left whole explain the difference."
    short = name in ("README.md", "site/src/manifest/ManifestTable.tsx")  # shortened on 2027-01-01
    assert ("Size and cause stay open (added after the results)." if short else said) in text
    assert not short or "left whole" not in text
    assert said in words()
    assert name.startswith("site/") or "whole-households" in text


def test_the_page_gives_the_draws_that_reach_the_survey(table):
    recent = table["target"].round(3) == table["target"].round(3).min()
    assert recent.sum() == 2
    draws = table[["p_middle_reaches", "p_most_reaches"]]
    yes, no = draws[recent].to_numpy(), draws[~recent].to_numpy()
    assert f"in {yes.min():.0%} to {yes.max():.0%} of draws" in words()
    assert f"In the other two readings, in {no.min():.0%} to {no.max():.0%}." in words()


@pytest.fixture(scope="module")
def pooled(data):
    """The run with the survey years 2016 to 2019: RULE.md, amendment 3."""
    return a.pooled_tables(*data)


def main_rows(pooled):
    return pooled[0][pooled[0]["years"] == a.POOLED].reset_index(drop=True)


def test_saved_pooled_tables_are_what_the_script_makes(pooled):
    for name, t in zip(("pooled.csv", "pooled_reasons.csv"), pooled, strict=True):
        pd.testing.assert_frame_equal(pd.read_csv(HERE / name), t.round(4), check_dtype=False, atol=2e-4, rtol=1e-6)


def test_pooling_a_year_with_itself_changes_nothing_and_more_people_shrink_the_error():
    most, rng = np.array([300.0, 100.0, 500.0]), np.random.default_rng(1)
    x = most + rng.normal(size=(20_000, 3)) * np.sqrt(most)
    counts = np.array([300.0, 600.0])
    np.testing.assert_allclose(a.pool(x, most, 1.0, counts, 1.0), x)
    four = a.pool(x, most, 1.0, 4 * counts, 0.25)
    assert four.sum(axis=1).std() == pytest.approx(x.sum(axis=1).std() / 2, rel=1e-6)
    np.testing.assert_allclose(four[:, 1] / four[:, 2], x[:, 1] / x[:, 2])
    fewer_wives = a.pool(x, most, 1.0, np.array([100.0, 800.0]), 1.0)
    assert fewer_wives[:, 0].mean() == pytest.approx(100, rel=0.01)
    assert fewer_wives[:, 1:].sum(axis=1).mean() == pytest.approx(800, rel=0.01)


def test_the_pooled_share_by_hand(data, pooled):
    """The four years add up as in the external check, and the interval is that of the four surveys together."""
    m, w = 665_832, 445_963
    four = a.four_years(data[1])
    assert {k: v.sum() for k, v in four.items()} == {"men": m, "women": w}
    se = a.ext.share_error(data[1], m + w)
    for _, r in pooled[0][pooled[0]["survey"] == "as counted"].iterrows():
        assert r["target"] == pytest.approx(w / (m + w), abs=5e-4)
        assert r["target_hi"] - r["target_lo"] == pytest.approx(2 * 1.96 * se, rel=0.05)
    r = main_rows(pooled).iloc[1]
    assert r["abroad_men"] == pytest.approx(290_946 * m / (m + w) / 0.9, rel=0.002)
    assert r["abroad_women"] == pytest.approx(290_946 * w / (m + w) / 0.99, rel=0.002)


def test_the_pooled_verdicts(table, pooled):
    """No verdict changes: the rule's words for whole households, and its limits for the other reasons."""
    t, r = main_rows(pooled), pooled[1].set_index("reason")
    average = pooled[0][pooled[0]["years"] == a.AVERAGE]
    assert a.verdict(t) == a.verdict(average) == a.verdict(table) == "cannot tell"
    assert '**Verdict: "cannot tell", as with 2018 alone.**' in words()
    lowest = t["target_lo"].min()
    for name in (
        "survey misses men, average",
        "survey misses men, newcomers more",
        "other destinations, if no listed woman went there",
        "left whole, as many and as mixed as from Mexico",
    ):
        assert r.loc[name, "women_share"] < lowest  # not enough alone, or not enough at that size
        assert r.loc[name, "of_distance"] > 0.1
    assert r.loc["22 departments instead of 18", "of_distance"] < 0.1  # ruled out
    un = r.loc["declared but not described, if all were women", "women_share"]
    assert t["target"].min() < un < t["target"].max()  # cannot tell


def percent(v):
    return "over 99%" if 0.995 <= v < 1 else f"{v:.0%}"


def test_readme_states_the_pooled_run(data, table, pooled):
    text, t = words(), main_rows(pooled)
    for (_, x), (_, y) in zip(table.iterrows(), t.iterrows(), strict=True):
        assert (x["survey"], x["base"]) == (y["survey"], y["base"])
        cells = [y["survey"].capitalize(), y["base"].capitalize(), f"{x['target']:.1%}", f"{y['target']:.1%}"]
        for c in ("p_middle_reaches", "p_most_reaches"):
            cells += [percent(x[c]), percent(y[c])]
        k = "needed_among_missing"
        cells += [f"{x[k]:.0%}", f"{y[k]:.0%} ({y[k + '_lo']:.0%} to {min(1, y[k + '_hi']):.0%})"]
        assert "| " + " | ".join(cells) + " |" in text
    log = " ".join((HERE.parents[2] / "CHANGELOG.md").read_text(encoding="utf-8").split())
    y, z = t.iloc[1], pooled[0][pooled[0]["years"] == a.AVERAGE].iloc[1]
    said = lambda r: tuple(round(r[c], -3) for c in ("gap_women", "gap_men"))  # noqa: E731
    range_of = lambda r: f"({r['needed_among_missing_lo']:.0%} to {r['needed_among_missing_hi']:.0%})"  # noqa: E731
    women, men = said(y)
    for page in (text, log):
        assert f"{women:,.0f} women and {men:,.0f} men are missing" in page
        assert f"{y['needed_among_missing']:.0%} women {range_of(y)}" in page
    women, men = said(z)
    assert f"{women:,.0f} women and {men:,.0f} men are missing with the average undercount" in text
    assert f"{z['needed_among_missing']:.0%} women {range_of(z)}" in text
    need = t["needed_among_missing"]
    others = f"{need[0]:.0%}, {need[2]:.0%}, and {need[5]:.0%} to {need[3]:.0%}"
    assert f"In the same other readings: {others}." in text
    assert (need > 0.5).sum() == (table["needed_among_missing"] > 0.5).sum() == 5
    draws = t[["p_middle_reaches", "p_most_reaches"]].to_numpy()
    assert f"in {draws[[2, 5]].min():.0%} to more than 99% of draws" in text
    assert draws[[2, 5]].max() > 0.99
    assert f"in 0% to {draws[[0, 1, 3, 4]].max():.0%} (0% to 15%)" in text
    mixes = [a.mix_check(data[0], r["target"], r["share_listed"]) for _, r in t.iterrows()]
    n, o = ([m[k] for m in mixes] for k in ("needed", "needed_15"))
    assert f"{min(n):.0%} to {max(n):.0%} of all emigrants, or {min(o):.0%} to {max(o):.0%} at ages 15 and over" in text
    assert f"pooled, {min(o):.0%} to {max(n):.0%}." in text


def test_the_undescribed_women_needed(data, pooled):
    """What share of the people declared but not described must be women, if newcomers are missed more often."""
    c, us = a.listed(), sum(a.US_SHARE) / 2
    r = pooled[1].set_index("reason")["women_share"]
    total = (c["dated"] + c["undated"] + c["undescribed"]) * us
    part = c["undescribed"] * us / total
    none = r["declared but not described, if all were women"] - part
    saved = pd.read_csv(HERE / "account.csv")["target"]
    now, before = ((v - none) / part for v in (main_rows(pooled)["target"].min(), saved.min()))
    assert f"if about {now:.0%} of them were women ({before:.0%} with 2018)" in words()


def test_the_page_says_the_run_was_missed():
    text = words()
    for part in ("**Promised, missed and done late.**", "We did not run it and did not say so", "Still 2018"):
        assert part in text
    assert "## Amendment 3 (2026-12-31" in (HERE / "RULE.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def size(data):
    """The pooled run with the survey's size drawn: RULE.md, amendment 4."""
    return a.size_table(*data)


def test_saved_size_tables_are_what_the_script_makes(data, size):
    same = dict(check_dtype=False, atol=2e-4, rtol=1e-6)
    pd.testing.assert_frame_equal(pd.read_csv(HERE / "size.csv"), size.round(4), **same)
    pd.testing.assert_frame_equal(pd.read_csv(HERE / "same_arrivals.csv"), a.same_arrivals(data[1]).round(4), **same)


def test_a_drawn_size_keeps_the_mix_and_hits_the_size():
    one = np.ones(50_000)
    d = {("abroad", "men"): 200.0 * one, ("abroad", "women"): 90.0 * one, ("listed", "men"): 7.0 * one}
    r = a.resize(d, {"men": 2.0, "women": 1.0}, 380.0, 10.0)  # 190 counted before the undercount
    total = r["abroad", "men"] / 2 + r["abroad", "women"]
    assert total.mean() == pytest.approx(380, rel=1e-3)
    assert total.std() == pytest.approx(10, rel=0.02)
    np.testing.assert_allclose(r["abroad", "men"] / r["abroad", "women"], 200 / 90)
    np.testing.assert_array_equal(r["listed", "men"], d["listed", "men"])


def test_the_sizes_by_hand(data, size):
    """Total, standard error, and the missing at each size, from the copied figures alone."""
    got = a.sizes(data[1])
    error = np.sqrt((18_092 / 1.645) ** 2 / 463_256 * 170_300 + (17_122 / 1.645) ** 2 / 420_279 * 120_646)
    assert got[a.SIZE_2018] == pytest.approx((290_946, error))
    assert got[a.SIZE_2019][0] == pytest.approx(290_946 * 344_173 / 305_979)
    w = 445_963 / 1_111_795
    for name, (people, _) in got.items():
        r = size[(size["size"] == name) & (size["base"] == "everyone declared")].iloc[1]
        assert r["gap_women"] == pytest.approx(people * w / 0.99 - 48_027, abs=300)
        assert r["gap_men"] == pytest.approx(people * (1 - w) / 0.9 - 164_432, abs=300)


def test_the_error_of_the_size_widens_the_interval(pooled, size):
    k = "needed_among_missing"
    width = lambda r: r[k + "_hi"] - r[k + "_lo"]  # noqa: E731
    for i, r in main_rows(pooled).iterrows():
        assert width(size.iloc[i]) > width(r)


def test_readme_states_the_size_run(size):
    text, k = words(), "needed_among_missing"
    log = " ".join((HERE.parents[2] / "CHANGELOG.md").read_text(encoding="utf-8").split())
    parts = [size[size["size"] == n].reset_index(drop=True) for n in (a.SIZE_2018, a.SIZE_2019)]

    def cells(r):
        people = [f"{round(r[c], -3):,.0f}" for c in ("gap_women", "gap_men")]
        return [*people, f"{r[k]:.0%} ({r[k + '_lo']:.0%} to {min(1, r[k + '_hi']):.0%})"]

    for (_, x), (_, y) in zip(parts[0].iterrows(), parts[1].iterrows(), strict=True):
        row = [x["survey"].capitalize(), x["base"].capitalize(), *cells(x), *cells(y)]
        assert "| " + " | ".join(row) + " |" in text
    old, new = (p.iloc[1] for p in parts)
    women, men, among = cells(new)
    for page in (text, log):
        assert f"With the error of the size it is {old[k + '_lo']:.0%} to {old[k + '_hi']:.0%}." in page
        assert f"{women} women and {men} men are missing, {among.replace(' (', ' women (')}" in page
    assert [int((p[k] > 0.5).sum()) for p in parts] == [5, 4]
    assert f"in four (one only {parts[1][k][parts[1][k] > 0.5].min():.0%})" in text
    low, high = ([round(r[c], -3) for c in ("gap_men_lo", "gap_men_hi")] for r in (old, new))
    assert f"from {low[0]:,.0f} to {low[1]:,.0f} at the first and from {high[0]:,.0f} to {high[1]:,.0f} at" in text
    reach = parts[1][["p_middle_reaches", "p_most_reaches"]].to_numpy()
    assert f"in {reach[[2, 5]].min():.0%} to {reach[[2, 5]].max():.0%} of draws if newcomers" in text
    assert f"and in 0% to {reach[[0, 1, 3, 4]].max():.0%} in the other two readings" in text
    assert f"in up to {reach[[0, 1, 3, 4]].max():.0%} of draws even in the other two readings" in text
    assert a.verdict(parts[0]) == a.verdict(parts[1]) == "cannot tell"


def test_the_page_says_whom_each_survey_covers(data):
    """Until 2026-12-31 the page said that pooling does not change who is asked."""
    text, e = words(), data[1]
    assert "changes the share of women, not who is asked" not in text
    people = {y: sum(a.ext.by_sex(e, f"acs{y}_everyone", measure="persons aged 10-59, total")) for y in a.ext.SURVEYS}
    spans = [e[e["id"] == f"acs{y}_everyone"]["period"].unique().item() for y in a.ext.SURVEYS]
    assert f"who entered in {', '.join(spans[:3])} and {spans[3]}. The last" in text
    assert f"{people[2019] / sum(people.values()):.0%} of the pooled people, includes arrivals after the census" in text
    late = sum(a.ext.by_sex(e, "acs2018_10_59", (2017, 2018))) / people[2018]
    assert f"the arrivals of 2017 and 2018, {late:.1%} of the 2018 group" in text
    t = a.same_arrivals(e).set_index("survey")
    x, y, z = (f"{v:.1%}" for v in t["women_share"])
    assert f"women are {x}, {y} and {z} in the surveys of 2017, 2018 and 2019" in text
    assert f"{t.loc[2018, 'both']:,.0f} in the survey of 2018 and {t.loc[2019, 'both']:,.0f} in that of 2019" in text
    assert f"{t.loc[2019, 'both'] / t.loc[2018, 'both'] - 1:.0%} more" in text


def test_the_page_limits_still_abroad_to_2018():
    external = (HERE.parent / "external-validation/README.md").read_text(encoding="utf-8")
    assert "There, both sides count only people still abroad. The pooled years do not" in words()
    assert "With the survey of 2018, both sides count people still abroad" in external
    for part in ("**Returns, in the pooled years.**", "**Deaths and moves on to a third country** are not handled"):
        assert part in words()


def test_the_page_says_what_its_ranges_span():
    text = words()
    assert "Each range runs from the middle count of such families to the most, over both census bases" in text
    assert "from the middle on everyone declared to the most on dated only" in text


def test_the_two_choices_stated(data, pooled, monkeypatch):
    """People who entered in 2008 are missed twice as often, not once; ages come from the 18 departments."""
    s, e = data
    missed = e[e["id"] == "vanhook"].set_index("sex")["value"] / 100
    groups = [a.ext.by_sex(e, "acs2018_10_59", y) for y in ((2008,), range(2009, 2014), range(2014, 2019))]
    k = {
        x: sum(n[i] / (1 - t * missed[x]) for t, n in zip((1, 2, 3), groups, strict=True)) / sum(n[i] for n in groups)
        for i, x in enumerate(a.SEXES)
    }
    monkeypatch.setattr(a, "undercount", lambda _: {"newcomers missed more": k})
    was = main_rows(pooled)[lambda t: t["survey"] == "newcomers missed more"]
    c = ["p_middle_reaches", "p_most_reaches"]
    now = pd.DataFrame([a.try_whole(a.draws(s, e, "newcomers missed more", b, years=a.POOLED)) for b in a.BASES])
    falls = was[c].to_numpy() - now[c].to_numpy()
    assert (falls >= 0).all()
    assert f"the draws that reach fall by up to {100 * falls.max():.0f} points" in words()
    here = pd.read_csv(a.PROJECT / "reports/emigrantes/emigrantes_departamento_anio.csv")
    here = here[~here["departamento"].isin(a.ext.SET_ASIDE) & here["anio"].isin([str(y) for y in range(2008, 2018)])]
    assert f"aged 10-59, {sum(a.ext.census_sex()['10-59']) / here['emigrantes'].sum():.1%}, comes from" in words()
