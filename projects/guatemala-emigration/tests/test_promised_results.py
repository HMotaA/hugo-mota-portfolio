"""The results that a rule asked for and only a table had (2026-12-31): each added sentence is filled from its table."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

CHECKS = Path(__file__).parents[1] / "docs/checks"
SIX = ["equal", "low", "high", "heavy", "alike", "closest"]
THESE, LIKE = "these 18 departments", "departments like them"
SAFE = "slope may differ, t17"


def words(check: str) -> str:
    """Return a check's page in one line, without bold marks."""
    return " ".join((CHECKS / check / "README.md").read_text(encoding="utf-8").replace("**", "").split())


def table(path: str, **where: object) -> pd.DataFrame:
    """Return the rows of a check's table that match."""
    t = pd.read_csv(CHECKS / path)
    for column, value in where.items():
        t = t[t[column] == value]
    assert len(t) > 0
    return t


def one(path: str, column: str, **where: object) -> float:
    """Return one cell."""
    t = table(path, **where)
    assert len(t) == 1
    return float(t[column].iloc[0])


def signed(x: float, places: int = 2) -> str:
    """Return a number with a true minus sign."""
    return f"{x:.{places}f}".replace("-", "\N{MINUS SIGN}")


def estimate(row: pd.Series, columns: str, places: int = 2) -> str:
    """Return an estimate with its interval."""
    mid, low, high = (signed(row[c], places) for c in columns.split())
    return f"{mid} ({low} to {high})"


def spread(values: pd.Series, places: int = 1, unit: str = "%") -> str:
    """Return the lowest and the highest value."""
    return f"{values.min():.{places}f}{unit} to {values.max():.{places}f}{unit}"


def test_the_two_things_that_were_not_done_are_said() -> None:
    """Neither has a result, so the sentence has to stay until one exists."""
    assert "the product of two single conditions (`replica/RULE-replica.md`). It was never run" in words("design-power")
    assert "every fiftieth subset, for the 10 models and 2 graphs. Only six fits were repeated." in words("fit-audit")
    notes = (CHECKS / "fit-audit/fits.csv").read_text(encoding="utf-8")
    assert "6 of 4,000 refits repeated" in notes
    assert "pair" not in (CHECKS / "design-power/replica/results.csv").read_text(encoding="utf-8")


def test_committee() -> None:
    """The chance for any model, the urban share with everything else, and Moran's I under shuffles."""
    page = words("committee")
    t = pd.read_csv(CHECKS / "committee/chance.csv")
    none = t[t["way"] != "as published"]
    assert len(none) == 16
    assert f"Some model reaches it in {spread(100 * none['best_at_0.79'], 0)}, over the same 16" in page
    assert (none["best_at_0.79"] >= none["boosting_at_0.79"]).all()
    c = table("committee/conditions.csv", added="all other conditions").set_index("interval")
    kind, out = (c.loc[k] for k in ("published kind", "departments left out"))
    quote = c.loc["slope may differ"]
    assert f"to quote (random slope): {estimate(quote, 'estimado ic_inf ic_sup')}" in page
    assert f"The published kind gives {estimate(kind, 'estimado ic_inf ic_sup')}" in page
    assert f"{signed(out['estimado'])} ({signed(out['ic_inf'])} to +{out['ic_sup']:.2f}), which includes 0" in page
    part2 = " ".join(Path("docs/results-part2.md").read_text(encoding="utf-8").split())
    assert f"random slope, the interval to quote, is {estimate(quote, 'estimado ic_inf ic_sup')}" in part2
    m = pd.read_csv(CHECKS / "committee/moran.csv")
    every, inside = (m[m["links"] == k] for k in ("all", "inside departments"))
    low, high = every["shuffled_mean"].max(), every["shuffled_mean"].min()
    assert f"the average is {signed(low)} to {signed(high)}" in page
    pairs = [
        "; ".join(
            f"{one('committee/moran.csv', 'moran', graph=g, links='inside departments', condition=c):.2f}"
            for g in ("delaunay", "knn5")
        )
        for c in ("Urban__urbana", "Education", "dist_frontera_mx_km")
    ]
    assert f"inside departments only, {pairs[0]}, {pairs[1]} and {pairs[2]}, against {signed(-0.07)}" in page
    assert (inside["shuffled_mean"].round(2) == -0.07).all()


def test_design_power() -> None:
    """The designs, gains and folds of the first worlds that stood only in tables."""
    page = words("design-power")

    def design(measure: str, changes: tuple[str, str], departments: int) -> str:
        where = {"departments": departments, "true_gain": 0.5}
        x, y = (one("design-power/designs.csv", measure, change=k, **where) for k in changes)
        return f"{x:.0f}% and {y:.0f}%"

    form = ("step", "no size pattern")
    above = design("above_zero", form, 40).split(" and ")
    assert f"above 0 in {above[0]} of datasets if the gain comes as a step, and in {above[1]} without" in page
    assert f"0.5-point bar is passed in {design('passes', form, 40)}" in page
    noise = ("listing noise removed", "half the noise removed")
    above_40, above_18 = (design("above_zero", noise, n) for n in (40, 18))
    assert f"above 0 in {above_40} at 40 departments, and in {above_18} at 18" in page
    bar_40, bar_18 = (design("passes", noise, n) for n in (40, 18))
    assert f"The bar is passed in {bar_40}, and in {bar_18}" in page

    def power(world: str, gain: float) -> str:
        return f"{one('design-power/power.csv', 'passes', world=world, true_gain=gain, model='any'):.0f}%"

    assert f"a step is reported in {power('step', 0.5)} at 0.5 points and {power('step', 1.5)} at 1.5" in page
    assert f"a combination in {power('combination', 0.5)} and {power('combination', 1.5)}." in page
    assert f"pattern {power('no size pattern', 0.5)} report 0.5 points, and {power('no size pattern', 0)} a" in page
    zero = {"true_gain": 0, "folds": "random"}
    own = one("design-power/folds.csv", "passes", model="cre", **zero)
    places = one("design-power/folds.csv", "passes_interval_by_place", model="any", **zero)
    assert f"{own:.0f}% for (c) with the department's own effect, and {places:.0f}% for any model" in page
    same = table("design-power/folds_same_false_finds.csv", model="best of the five", true_gain=0.5).iloc[0]
    assert f"in random folds: {same['random']}% against {same['department']}%." in page
    alone = table("design-power/folds_same_false_finds.csv", model="c", true_gain=0.5).iloc[0]
    assert f"the other way: {alone['random']}% against {alone['department']}%" in page
    assert alone["random"] > alone["department"]
    assert same["random"] < same["department"]


def test_part4_coverage() -> None:
    """The arm that was left out, the four conditions one by one, and the near things."""
    page = words("part4-coverage")

    def passes(arm: str, term: str) -> str:
        found = table("part4-coverage/holm_by_condition.csv", arm=arm, interval=SAFE, term=term)
        return f"{found['percent_passing_holm'].iloc[0]:.0f}%"

    four = ("Farm", "Urban__urbana", "emig_previa_1992_2002_pct", "Education")
    a, c = ([passes(arm, k) for k in four] for arm in "ac")
    assert f"farm work {a[0]}, urban share {a[1]}, earlier emigration {a[2]}, education {a[3]}, all four 7%" in page
    assert f"(`c`): {', '.join(c)}, and never all four" in page
    every = {"interval": SAFE, "what": "all of the published four"}
    assert round(one("part4-coverage/holm.csv", "percent", arm="a", **every)) == 7
    assert one("part4-coverage/holm.csv", "percent", arm="c", **every) == 0
    false = [
        f"{one('part4-coverage/holm.csv', 'percent', arm='f_four', what='a false finding', interval=i)}%"
        for i in (SAFE, "departments left out, t17", "model, normal")
    ]
    said = f"passes in {false[0]} of datasets with the recommended interval, {false[1]} with departments left out"
    assert f"{said} and {false[2]} with the model's own" in page
    t = table("part4-coverage/coverage.csv", interval=SAFE)
    deciding = t[t["arm"].isin(["a", "b_low", "b_high", "c", "c_two", "d", "c_match", "g_tied"])]
    near = deciding[(deciding["mc_low"] < 93) & (deciding["mc_high"] >= 93)]
    got = {(r["arm"], r["term"], r["coverage"]) for _, r in near.iterrows()}
    assert got == {
        ("c", "Identity__maya", 94.0),
        ("c_two", "Identity__maya", 93.0),
        ("c_match", "Identity__maya", 93.4),
        ("g_tied", "Identity__maya", 93.0),
        ("g_tied", "Education", 93.0),
        ("g_tied", "Housing", 93.6),
        ("c_match", "emig_previa_1992_2002_pct", 94.0),
    }
    assert "housing in `g_tied` (93.6%), earlier emigration in `c_match` (94.0%)" in page
    assert "Mayan identity in `c_match` (93.4%) and `c` (94.0%)" in page


def test_rates_coverage() -> None:
    """The worst group and a typical place, over the six arms that decide."""
    page = words("rates-coverage")
    t = table("rates-coverage/coverage.csv", interval="refits, percentile (published procedure)", crossing="1 to 7")
    t = t[t["arm"].isin(SIX)]
    assert (t.groupby("truth")["arm"].count() == 6).all()
    worst = {k: spread(v, 1, "") for k, v in t.groupby("truth")["times_wider_most"]}
    assert f"In the worst group, {worst[THESE]} times for these departments and {worst[LIKE]} times" in page
    typical = t.loc[t["truth"] == "a typical place", "coverage"]
    assert f"holds a typical place's rate in {spread(typical)} of cases" in page


def test_map_refit() -> None:
    """Crossing 8 as one average, and the word for intervals above 97.5%."""
    page = words("map-refit")
    t = table("map-refit/coverage.csv", crossing="8")
    safe = t[t["interval"] == "cautious interval"].set_index(["truth", "setting"])["coverage"]
    assert f"holds the truth {spread(safe[THESE])} of the time for these 18 departments, too narrow in all six" in page
    five = safe[LIKE].drop("heavy")
    assert f"{spread(five)} in five and {safe[LIKE]['heavy']}% in `heavy`" in page
    rest = t[(t["truth"] == THESE) & (t["interval"] != "cautious interval")]
    assert (rest["coverage"] < rest["setting"].map(safe[THESE])).all()
    verdicts = t[(t["truth"] == THESE) & (t["interval"] == "cautious interval")]["verdict"]
    assert set(verdicts) == {"too narrow"}


def test_part4_variance() -> None:
    """The widths with the spread held at other values; what the table says about the 200 refits, and no more."""
    page = words("part4-variance")
    held = json.loads((CHECKS / "part4-variance/intervalos_fijo.json").read_text(encoding="utf-8"))["sensibilidad"]
    low, high = (f"{held[k]['ancho_min']} to {held[k]['ancho_max']} times" for k in ("0.36", "0.66"))
    assert f"held at 0.36 the intervals are {low} as wide as at 0.60" in page
    assert f"at 0.66 they are {high} as wide" in page
    assert {v["remuestreos"] for v in held.values()} == {40}
    final = json.loads((CHECKS / "part4-variance/intervalos.json").read_text(encoding="utf-8"))
    assert set(final) == {"remuestreos", "sd_departamento", "no_convexos", "en_el_limite"}  # no flag of convergence
    assert (final["remuestreos"], final["no_convexos"]) == (200, 0)
    assert "all 200 were used. Whether each one converged was not recorded." in page
    assert "refits converged" not in page
    assert final["sd_departamento"][0] == 0.05
    assert final["sd_departamento"][-1] < 2  # so every refit at a limit is at the lower one
    assert f"{final['en_el_limite']} stopped at the lowest spread allowed" in page


def test_municipal_history() -> None:
    """The slope with an instrument, and the two reliabilities beside those in the table."""
    page = words("municipal-history")
    t = pd.read_csv(CHECKS / "municipal-history/halves.csv").set_index("version")
    any_, first = (
        estimate(t.loc[k], "slope_instrument_mean slope_instrument_lo slope_instrument_hi", 3) for k in ("any", "one")
    )
    assert f"the slope of history is {any_}, and {first} in the one-period version. These ranges are the spread" in page
    assert "across the 200 random splits, not 95% intervals" in page
    noise = table("municipal-history/noise.csv", term="Urban__urbana").set_index("method")
    nine, five = (estimate(noise.loc[f"linear, reliability {k}"], "estimate lo hi", 3) for k in ("0.9", "0.5"))
    assert f"90% reliable, {nine}; if 50% reliable, {five}" in page


def test_finding_3() -> None:
    """The milder word, and the other levels of error."""
    page = words("finding3")
    shaken = pd.read_csv(CHECKS / "finding3/influence_whole.csv").set_index("model")["above_0_jack"]
    assert shaken.to_dict() == {"a": 0, "d": 1, "e": 0, "e_lineal": 0, "H": 3}  # (c) has no row
    assert "for H in 3 of 18 deletions and for (d) in 1, and for none of (a), (e) and (e-linear). For (c) it is" in page
    more = pd.read_csv(CHECKS / "finding3/error_added.csv").set_index("added_sd").loc[[0.1, 0.3, 0.5]]
    gains = (more["b"] - more["H"]).round(1)
    b, g = ([f"{x:.1f}" for x in v] for v in (more["b"], gains))
    assert f"take (b) to {b[0]}, {b[1]} and {b[2]} points, and H's gain is {g[0]}, {g[1]} and {g[2]}" in page
    less = pd.read_csv(CHECKS / "finding3/error_removed.csv").set_index("error_now").loc[[0.1, 0.3]]
    b, g = ([f"{x:.1f}" for x in less[k]] for k in ("b", "H_over_b"))
    assert f"gives (b) {b[0]} or {b[1]} and H's gain {g[0]} or {g[1]}" in page


def test_holm_spread() -> None:
    """The recommended intervals, on straight lines at the estimate and over both intervals of the spread."""
    spreads = pd.read_csv(CHECKS / "holm-spread/real_spread.csv").set_index("interval")
    main, alike = (spreads.loc[k] for k in ("by simulation (main)", "by simulation, neighbours alike (added after)"))

    def over(setting: str, row: pd.Series) -> tuple[str, str]:
        t = table("holm-spread/rates.csv", setting=setting, intervals="recommended")
        inside = t.loc[t["spread"].between(row["low"], row["high"]), "spread"]
        at = np.interp([row["estimate"], row["low"], row["high"], *inside], t["spread"], t["any_false_percent"])
        return f"{at[0]:.1f}%", f"{at.min():.1f}% to {at.max():.1f}%"

    page = words("holm-spread")
    estimate_, range_ = over("plain", main)
    assert f"{estimate_} at the estimate ({range_}) in the plain setting" in page
    estimate_, range_ = over("hard", alike)
    assert f"In the hard one {estimate_}, and {range_} over the interval that allows alike neighbours" in page
    assert f"the other one gives {over('hard', main)[1]}." in page


def test_fold_graph_and_part4_replication() -> None:
    """The slopes of the other three runs, and the errors that carry the uncertainty of the SDs."""
    t = pd.read_csv(CHECKS / "fold-graph/audit_intervals.csv")
    rest = t[t["figure"].str.startswith("calibration slope") & (t["run"] != "base")]
    assert len(rest) == 3
    said = f"{spread(rest['estimate'], 2, '')}, with intervals from {rest['low'].min()} to {rest['high'].max()}"
    assert said in words("fold-graph")
    c = pd.read_csv(CHECKS / "part4-replication/coefficients.csv")
    c = c[c["p_holm"].notna()].set_index("term")
    wider = 100 * (c["se_with_sd_uncertainty"] / c["se"] - 1)
    page = words("part4-replication")
    assert wider.idxmax() == "dist_frontera_mx_km"
    assert f"at most {wider.max():.1f}% larger for an input (distance to the Mexican border)" in page
    assert f"at most {wider.drop('dist_frontera_mx_km').max():.1f}% for the others" in page
    passing = [set(c.index[c[k] < 0.05]) for k in ("p_holm", "p_holm_with_sd_uncertainty")]
    assert passing[0] == passing[1]
    assert len(passing[0]) == 4


def test_reread() -> None:
    """Round two by itself."""
    s = json.loads((CHECKS / "reread/summary2.json").read_text(encoding="utf-8"))
    alone, twice = s["this_round_alone"], s["read_twice"]
    page = words("reread")
    assert f"bounds them at {alone['at_most_wrong']} of the {alone['cells']:,} values it drew from" in page
    assert twice["unlike"] == 0
    assert (
        f"Of its {twice['cells']} cells read twice none differed, so at most {100 * twice['high']:.1f}% would" in page
    )


# Added 2027-01-01: what the rules promised and the pages did not say.


def test_the_2024_copy_without_the_capital() -> None:
    def said(group: str) -> tuple[pd.Series, str]:
        t = table("external-validation/departments.csv", group=group, version="rate per household")
        r = t[t["source"].str.contains("2024")].iloc[0]
        return r, f"{r['boot_lo']:.2f} to {r['boot_hi']:.2f}; {r['bw_lo']:.2f} to {r['bw_hi']:.2f}"

    (whole, _), (less, ends) = said("18 departments"), said("without the capital's")
    assert (
        f"it falls from {whole['rho']:.2f} to {less['rho']:.2f} ({ends}), and its reading from "
        f'"{whole["reading"]}" to "{less["reading"]}".'
    ) in words("external-validation")


def test_no_other_source_changes_its_reading_without_the_capital() -> None:
    t = table("external-validation/departments.csv", version="rate per household")
    read = t.pivot_table(index="source", columns="group", values="reading", aggfunc="first").dropna()
    moved = read[read["18 departments"] != read["without the capital's"]]
    assert len(read) > 1
    assert [name for name in moved.index if "2024" not in name] == []
    assert len(moved) == 1


def test_three_models_lean_inside_departments_and_none_passes() -> None:
    """The printed ends are rounded to 0.0, so only the order and the verdict of Holm can be tied to the table."""
    t = table("finding3/measures.csv", measure="rank inside departments").set_index("model")
    three = t.loc[["c", "e", "e_lineal"]]
    assert (three["jack_lo"] >= 0).all()
    assert (three["gain"] > 0).all()
    assert not three["holm_under_0.05"].any()
    others = table("finding3/measures.csv").query("measure != 'rank inside departments' and gain > 0")
    assert (others["jack_lo"] < 0).all()
    assert "By the rule's word the other three are leans" in words("finding3")


def test_the_missing_women_have_their_intervals() -> None:
    def ends(size: str, who: str) -> str:
        r = table("whole-households/size.csv", survey="average undercount", base="everyone declared", size=size).iloc[0]
        return f"{round(r[f'gap_{who}_lo'], -3):,.0f} to {round(r[f'gap_{who}_hi'], -3):,.0f}"

    first, second = "size of 2018, with its error", "size of the 2019 survey"
    assert (
        f"missing men run from {ends(first, 'men')} at the first and from {ends(second, 'men')} at the second; "
        f"missing women from {ends(first, 'women')} and from {ends(second, 'women')}."
    ) in words("whole-households")


def test_page_89_is_given_apart() -> None:
    sys.path.insert(0, str(CHECKS / "reread"))
    import compare5  # noqa: PLC0415 - the check's own reader of its files

    new = compare5.slots_read().query("role == 'new'")
    blurred = new["cell_id"].str.startswith("A3|")

    def counts(t: pd.DataFrame) -> tuple[int, int, int, int]:
        cells = t.groupby("cell_id")["reading"].nunique()
        return int(t["asked"].sum()), len(t), int((cells > 1).sum()), len(cells)

    asked, answers, unlike, cells = counts(new[blurred])
    assert json.loads((CHECKS / "reread/summary5.json").read_text())["first_readings"]["another_number"] == 0
    text = words("reread")
    assert f"{asked} of its {answers} first answers were `?`, none was a number other than ours" in text
    assert f"in {unlike} of its {cells} cells one reader gave a number and the other a `?`." in text
    asked, answers, unlike, cells = counts(new[~blurred])
    assert (asked, unlike) == (1, 1)
    assert f"On the other two pages 1 of {answers} first answers was `?`, in one of {cells} cells." in text


def test_the_test_errors_by_household() -> None:
    root = CHECKS.parents[1]
    t = pd.read_csv(root / "reports/prueba/puntajes.csv").set_index("modelo")["mae_hogar"]
    a, b, c, d, e, linear = (f"{t[m]:.1f}" for m in ("a", "b", "c", "d", "e", "e_lineal"))
    said = f"the test errors are {a} (a), {b} (b), {c} (c), {d} (d), {e} (e) and {linear} (e, linear) points."
    assert said in (root / "docs/results-prediction.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("page", "sentence"),
    [
        ("whole-households", "no prediction was tested."),
        ("whole-households", "so count them as not tried."),
        ("reread", "Nothing here shows that it was done, and no verdict rests on it"),
        ("part3-lean", "S6 fails with a department left out, the only one of the three tests that applies to it"),
    ],
)
def test_what_was_not_done_is_said(page: str, sentence: str) -> None:
    assert sentence in words(page)


# Added 2027-01-01: whom a sentence counts (the whole study read once more for what its sentences claim).


def test_who_is_missing_when_everyone_reported_is_counted() -> None:
    rows = table("whole-households/account.csv", base="everyone declared").set_index("survey")

    def missing(survey: str, sex: str) -> str:
        return f"{100 * (1 - rows.at[survey, f'listed_{sex}'] / rows.at[survey, f'abroad_{sex}']):.0f}%"

    w, m = (
        [missing(s, x) for s in ("as counted", "average undercount", "newcomers missed more")] for x in ("women", "men")
    )
    said = (
        f"f the US survey is right as counted, about {w[0]} of the women and {m[0]} of the men are still missing; "
        f"if it misses people at the average rate, {w[1]} and {m[1]}; if it misses newcomers most, {w[2]} and {m[2]}."
    )
    assert said in words("external-validation")
    assert said in " ".join((CHECKS.parents[1] / "CHANGELOG.md").read_text(encoding="utf-8").split())


def test_women_s_coverage_is_given_by_whether_the_gap_differs() -> None:
    t = table("part4-coverage/coverage.csv", term="sex2", interval="departments left out, t17").set_index("arm")
    same, differs = (t.loc[arms] for arms in (["a", "b_low", "b_high", "d"], ["c_match", "g_tied", "c", "c_two"]))

    def ends(rows: pd.DataFrame, column: str) -> str:
        return f"{rows[column].min():.0f}% to {rows[column].max():.0f}%"

    text = words("part4-coverage")
    assert f"holds the average department's gap {ends(differs, 'coverage')} of the time" in text
    assert "in the four deciding runs where the gap differs by department" in text
    assert f"in the four where it does not, {ends(same, 'coverage')}." in text
    own = ends(differs, "coverage_of_own_mean")
    assert (
        f"In the first four it is also short: it holds the average of its own estimates only {own} of the time" in text
    )
