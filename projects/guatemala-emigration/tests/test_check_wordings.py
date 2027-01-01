"""The sentences of the checks' pages corrected on 2026-12-31: each figure comes from its table."""

from pathlib import Path

import numpy as np
import pandas as pd
from test_promised_results import CHECKS, LIKE, SIX, THESE, one, signed, spread, table, words

SAFE, OUT = "slope may differ, t17", "departments left out, t17"


def test_design_power_names_its_two_tests() -> None:
    """Point 4 counts intervals above 0; the study's rule is never near 80%. The Gaussian process is not alone."""
    page = words("design-power")
    need = table("design-power/matched_smallest.csv", change="today").set_index("target")["departments_needed"]
    assert round(need["published"]) == 69
    assert np.isnan(need["wide_high"])
    half = table("design-power/matched_designs.csv", change="today", true_gain=0.5)
    assert half["departments"].max() == 240
    assert half["passes"].max() < 65
    assert "no number of departments tried, up to 240, comes near 4 in 5" in page
    zero = table("design-power/matched_folds.csv", true_gain=0, target="published", folds="random")
    zero = zero.set_index("model")["passes"]
    assert zero["any"] == zero["e"]
    said = f"(e) reports a gain in {zero['e']}%, (e-linear) in {zero['el']}% and (d) in {zero['d']}%"
    assert f"of all simulated datasets, {said}" in page
    factor = table("design-power/matched_power.csv", world="closer", target="published")
    factor = factor[factor["model"] != "any"].pivot_table(index="true_gain", columns="model", values="factor")
    steadier = factor < 1
    assert steadier.loc[1:, ["c", "e", "el"]].all(axis=None)
    assert not steadier["d"].any()
    assert not steadier.loc[:0.5, ["c", "e"]].any(axis=None)
    assert steadier["el"].tolist() == [False, True, True, True, True, True]
    assert "makes (c), (e) and (e-linear) steadier than simulated; (e-linear) already from 0.25" in page


def test_interval_coverage() -> None:
    """Every condition that single tests report too often in the hard case, and the power behind the plan's words."""
    t = table(
        "interval-coverage/holm_by_condition.csv", arm="none real, hard", test="recommended", rule="no adjustment"
    )
    often = t.set_index("condition")["rejected"]
    page = words("interval-coverage")
    for name, said in (
        ("dist_frontera_mx_km", "the border distance ({}%)"),
        ("dist_capital_km", "the distance to the capital ({}%)"),
        ("emig_previa_1992_2002_pct", "earlier emigration with the jackknife ({}%)"),
        ("Housing", "housing ({}%)"),
        ("Education", "education ({}%)"),
        ("Urban__urbana", "for the urban share, {}%"),
    ):
        assert said.format(f"{often[name]:.1f}") in page
    assert (often > 6).sum() == 5
    assert "here it is 62%, so this is our reading" in page
    assert "62.2" in page  # the power with four real, in the table of this page
    at = table("interval-coverage/coverage.csv", model="Urban", slope_on="input", slope_sd=0.3)
    at = at[at["true_slope"] < 0].set_index("interval")["cover_mean_of_18"]
    published = at.pop("model-based, z (published)")
    assert f"interval of the urban share still covers only {published:.1f}%" in page
    assert at.min() >= 97


def test_part4_coverage_width() -> None:
    """Leaving out departments is wider for the urban share on the real data, and narrower in every deciding arm."""
    t = pd.read_csv(CHECKS / "part4-coverage/real_intervals.csv").set_index(["term", "interval"])
    wide = np.log(t["high"] / t["low"])
    assert abs(wide["Farm", OUT] / wide["Farm", SAFE] - 1) < 0.02
    assert round(wide["Urban__urbana", OUT] / wide["Urban__urbana", SAFE], 1) == 1.4
    made = table("part4-coverage/coverage.csv", term="Urban__urbana")
    made = made[made["arm"].isin(["a", "b_low", "b_high", "c", "c_two", "d", "c_match", "g_tied"])]
    made = made.pivot_table(index="arm", columns="interval", values="median_half_width")
    assert (made[OUT] < made[SAFE]).all()
    assert "about 40% wider for the urban share, on the log scale" in words("part4-coverage")


def test_theme_gains_over_all_31() -> None:
    """Three of the 31 comparisons stay under 0.05, not two."""
    t = pd.read_csv(CHECKS / "theme-gains/gains.csv")
    assert len(t) == 31
    under = t[t["holm_all"] < 0.05]
    assert set(under["base"]) == {"h", "all-Geography"}
    assert set(under["model"]) == {"h+Education", "h+all", "b+all"}
    drop = under[under["base"] == "all-Geography"].iloc[0]
    error = pd.read_csv(CHECKS / "theme-gains/scores.csv").set_index("modelo")["mae_municipio"]
    full, without = error["b+all"], error["all-Geography"]
    assert without < full  # geography was making the model worse
    assert round(without - full, 2) == drop["gain"] < 0
    said = f"{drop['holm_all']:.2f}, which lowers the error by {full - without:.2f} points, from {full} to {without} "
    assert said in words("theme-gains")


def test_bias_analysis_says_what_was_run() -> None:
    """The leave-one-out rows were run with one assumption and one shape."""
    t = pd.read_csv(CHECKS / "bias-analysis/tipping.csv")
    agrees = t["agrees"].astype(str) == "True"
    left = t[(t["rule"] == "leave-one-out") & t["b_refit"].notna()]
    assert set(left["finding"]) == {"Urban", "Earlier"}
    assert set(zip(left["w"], left["shape"], strict=True)) == {(0.29, "log")}
    assert agrees[left.index].all()
    assert agrees[t["rule"] == "published"].all()
    assert agrees[(t["rule"] == "estimate") & t["finding"].isin(["Urban", "Education"])].all()
    assert set(t.loc[t["shape"] == "logit", "w"]) == {0.29}
    assert "checked with one assumption and one shape" in words("bias-analysis")


def test_committee_maya() -> None:
    """The interval to quote stands beside the published kind."""
    r = table("committee/conditions.csv", added="both Maya variables", interval="slope may differ").iloc[0]
    low = f"{signed(r['estimado'])} ({signed(r['ic_inf'])} to {r['ic_sup']:.2f})"
    assert r["ic_sup"] > 0
    assert f"(random slope) gives {low}, which just includes 0" in words("committee")
    kind = table("committee/conditions.csv", added="both Maya variables", interval="published kind").iloc[0]
    kind = f"{signed(kind['estimado'])} ({signed(kind['ic_inf'])} to {signed(kind['ic_sup'])})"
    part2 = " ".join(Path("docs/results-part2.md").read_text(encoding="utf-8").split())
    said = f"random slope, the interval to quote, is {low}, which just includes 0. The published kind of interval gives"
    assert f"Maya variables the estimate with a {said} {kind}." in part2


def test_municipal_history() -> None:
    """With a true link of 1, the levels that do not fit have 40% of the dates wrong."""
    t = table("municipal-history/map.csv", true_link=1, possible=True)
    misses = t[~t["could_produce_the_data"]]
    assert (misses["version"] == "any").all()
    assert misses["misdated"].tolist() == [0.4, 0.4]
    page = words("municipal-history")
    assert "fits the data when up to 25% of the dates are wrong" in page
    null = pd.read_csv(CHECKS / "municipal-history/beside.csv").groupby("version")["null_extra_hi"].max()
    any_, first = (f"{null[k] + 1e-9:.2f}" for k in ("any", "one"))
    assert f"gain at most {any_} in 97.5% of runs ({first} in the one-period version" in page


def test_part4_replication() -> None:
    """Every standard error beyond the rule's 2% is named."""
    t = pd.read_csv(CHECKS / "part4-replication/comparison.csv").set_index("term")
    gap = 100 * (t["correction_se"] / t["refit_se"] - 1).abs()
    beyond = gap[gap > 2]
    assert set(beyond.index) == {"Labour", "Age", "Education", "Urban__urbana"}
    said = f"labour, age, education and urban share, {spread(beyond, 2)}"
    assert said in words("part4-replication")


def test_rates() -> None:
    """The learned tail is as wide as the cautious interval where it matters; where the published one sits too low."""
    page = words("rates-intervals")
    t = table("rates-intervals/coverage.csv", interval="TL, learned tail", truth=LIKE).set_index("setting")
    five = t.loc[[k for k in SIX if k != "heavy"]]
    assert five["width_over_cautious"].between(0.93, 0.945).all()
    assert f"and holds {spread(five['coverage'])}; in `heavy`" in page
    real = one("rates-intervals/real_widths.csv", "median_width_over_cautious", interval="TL, learned tail")
    assert f"{t.loc['heavy', 'width_over_cautious']:.2f}" == f"{real:.2f}" == "1.01"
    assert "it is as wide (1.01 times)" in page
    assert t.loc["heavy", "verdict"] == "too narrow"
    c = table("rates-coverage/coverage.csv", interval="refits, percentile (published procedure)", crossing="1 to 7")
    c = c[c["arm"].isin(SIX)].set_index(["truth", "arm"])
    low = c[c["truth_above"] > c["truth_below"]]
    low = low[low.index.get_level_values("truth").isin([THESE, LIKE])]
    assert low.index.tolist() == [(LIKE, "heavy")]
    r = low.iloc[0]
    assert f"the truth is above it in {r['truth_above']}% and below it in {r['truth_below']}%" in words(
        "rates-coverage"
    )


def test_people_target() -> None:
    """Distance to the capital was above 0 before the graph entered."""
    before = one("people-target/people_target.csv", "estimado", termino="dist_capital_km")
    assert f"without the graph it is +{before:.2f}" in words("people-target")


def test_whole_households_men_needed() -> None:
    """How many men a counted man must stand for, to go from the survey's share of women to the census's."""

    def needed(census: float, survey: float = 0.415) -> float:
        return ((1 - census) / census) / ((1 - survey) / survey)

    assert f"Needs {needed(0.226):.1f} men for each man counted" in words("whole-households")
    assert f"the {needed(0.207):.1f} of [outside sources]" in words("whole-households")
    other = words("external-validation")
    assert f"have to be {needed(0.207):.1f} men for every man it counted" in other
    assert "declared year, 20.7% women; the [whole-households page]" in other
    assert f"gives {needed(0.226):.1f}, against everyone households declared, 22.6% women" in other
    slope = pd.read_csv(CHECKS / "people-target/addendum_slope.csv").set_index("termino")["sd_pendiente"]
    assert np.isnan(slope["emig_previa_1992_2002_pct"])  # its row is the jackknife again, not a random slope
    assert slope["Urban__urbana"] > 0
    assert "two methods for the urban share and one for earlier emigration" in words("people-target")
