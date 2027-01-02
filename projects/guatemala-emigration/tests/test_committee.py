"""The check of a hostile review (docs/checks/committee, exploratory): its code on cases worked out by hand."""

import importlib.util
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

HERE = Path("docs/checks/committee")
MODULES = ("fitter", "common", "run", "simulate")


@pytest.fixture
def code(monkeypatch: pytest.MonkeyPatch) -> Iterator[dict[str, ModuleType]]:
    """Import the scripts of the check without leaving their names to other checks that use the same ones."""
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        monkeypatch.setenv(name, "1")
    monkeypatch.setattr(sys, "path", [str(HERE.resolve()), str(Path.cwd()), *sys.path])
    out = {}
    for name in MODULES:
        spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
        assert spec is not None
        assert spec.loader is not None
        out[name] = importlib.util.module_from_spec(spec)
        monkeypatch.setitem(sys.modules, name, out[name])
        spec.loader.exec_module(out[name])
    with threadpool_limits(1):  # small matrices: more threads only wait for each other
        yield out


def made_up(slope: float, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return input, counts, bases and groups of invented places with a known slope."""
    rng = np.random.default_rng(seed)
    g = np.repeat(np.arange(12), 12)
    x, n = rng.standard_normal(len(g)), rng.integers(2000, 9000, len(g)).astype(float)
    dep = rng.standard_normal(12)
    dep = (dep - dep.mean()) / dep.std(ddof=1)  # so that the SD to find is exactly 0.5 in these 12
    eta = -3 + slope * x + 0.5 * dep[g] + 0.3 * rng.standard_normal(len(g))
    return x, rng.binomial(n.astype(int), 1 / (1 + np.exp(-eta))).astype(float), n, g


def test_the_fitter_finds_a_planted_slope_and_no_other(code: dict[str, ModuleType]) -> None:
    for true in (0.0, -0.4):
        x, y, n, g = made_up(true, 1)
        parts = [code["fitter"].same(g), np.eye(len(g))]
        r = code["fitter"].fit(np.column_stack([np.ones(len(g)), x]), y, n, parts, [0.6, 0.8])
        assert r.ok
        assert abs(r.b[1] - true) < 3 * r.se[1]
        assert 0.01 < r.se[1] < 0.06
        assert r.sd == pytest.approx([0.5, 0.3], abs=0.1)


def test_the_newton_steps_do_not_diverge_from_a_bad_start(code: dict[str, ModuleType]) -> None:
    x, y, n, g = made_up(-0.4, 2)
    k = 0.25 * code["fitter"].same(g) + 0.09 * np.eye(len(g))
    d = np.column_stack([np.ones(len(g)), x])
    good, bad = (code["fitter"].mode(d, y, n, k, np.full(len(g), e)) for e in (-3.0, 6.0))
    assert good[4]
    assert bad[4]
    assert bad[0] == pytest.approx(good[0], abs=1e-6)


def test_the_smooth_term_needs_one_piece(code: dict[str, ModuleType]) -> None:
    a = np.zeros((4, 4))
    a[0, 1] = a[1, 0] = a[2, 3] = a[3, 2] = 1
    with pytest.raises(ValueError, match="one piece"):
        code["fitter"].neighbour(a)
    a[1, 2] = a[2, 1] = 1
    c = code["fitter"].neighbour(a)
    assert np.allclose(c.sum(axis=0), 0)
    assert c[0, 1] > c[0, 3]


def test_moran_on_a_line_of_four(code: dict[str, ModuleType]) -> None:
    line = np.diag(np.ones(3), 1) + np.diag(np.ones(3), -1)
    v = np.array([[-3.0, 1.0], [-1.0, -1.0], [1.0, 1.0], [3.0, -1.0]])
    # smooth: lags -1, -1, 1, 1 give 3 + 1 + 1 + 3 = 8 over 20; alternating: every neighbour is the opposite
    assert code["common"].moran(v, line).tolist() == pytest.approx([0.4, -1.0])


def test_holm_by_hand(code: dict[str, ModuleType]) -> None:
    assert code["common"].holm(np.array([0.04, 0.01, 0.03])).tolist() == pytest.approx([0.06, 0.03, 0.06])


def test_the_corrected_counts_undo_the_gap(code: dict[str, ModuleType]) -> None:
    f = pd.DataFrame({"y": [100.0, 100.0], "n": [1000.0, 1000.0], "urban_points": [0.0, 20.0]})
    y, n = code["run"].corrected(f, 0.08)
    assert y.tolist() == pytest.approx([100, 100 / 0.92])
    odds = y / (n - y)
    assert odds[0] / odds[1] == pytest.approx(0.92)  # the odds that the census shows are 8% lower where nothing differs
    assert code["run"].corrected(f, 0.08, "fixed")[1].tolist() == [1000, 1000]


def test_taking_a_gain_away_leaves_none(code: dict[str, ModuleType]) -> None:
    miss = pd.DataFrame({"b": [4.0, 2.0], "d": [1.0, 3.0], "e": [6.0, 4.0]})
    gain = miss.rsub(miss["b"], axis=0).drop(columns="b")
    ways = code["run"].without_gain(gain, miss)
    assert ways["as published"].mean().tolist() == [1, -2]
    assert ways["mean gain subtracted"].mean().tolist() == pytest.approx([0, 0])
    assert ways["errors scaled"].mean().tolist() == pytest.approx([0, 0])
    assert ways["only gains above 0 subtracted"].mean().tolist() == [0, -2]


@pytest.mark.parametrize("k", [2, 3, 5])
def test_the_missing_condition_is_what_the_rule_asks(code: dict[str, ModuleType], k: int) -> None:
    s, c = code["simulate"], code["common"]
    f = s.base()[0]
    w = s.world(f, k)
    z = s.missing(w, np.random.default_rng(3), 200)
    r, _, kind = s.MISSING[k]
    assert np.abs(c.within(z, w.g) - z).max() < 1e-9
    assert np.mean(z * z, axis=0) == pytest.approx(np.ones(200))
    assert w.u @ z / len(w.u) == pytest.approx(np.full(200, r), abs=1e-6 if kind == "patchy" else 0.04)
    column = f[c.URBAN if kind == "patchy" else c.BORDER].to_numpy()
    target = c.moran(c.within(column, w.g)[:, None], w.links)[0]
    assert c.moran(z, w.links).mean() == pytest.approx(target, abs=0.02)
    assert w.size < 0
    assert w.shrink < 1


def test_wilson_by_hand(code: dict[str, ModuleType]) -> None:
    assert code["simulate"].wilson(5, 10) == pytest.approx((0.2366, 0.7634), abs=1e-4)


def test_an_interval_and_its_p_value_by_hand(code: dict[str, ModuleType]) -> None:
    c = code["common"]
    t, z = c.interval(-0.3, 0.1, c.T17), c.interval(0.3, 0.1, c.Z)
    assert list(t.values()) == pytest.approx([-0.3, 0.1, -0.5110, -0.0890, 0.00805], abs=5e-5)
    assert list(z.values()) == pytest.approx([0.3, 0.1, 0.1040, 0.4960, 0.0027], abs=5e-5)


def words(name: str) -> str:
    """Return a page as one line."""
    return " ".join(Path(name).read_text(encoding="utf-8").split())


def table(name: str) -> pd.DataFrame:
    """Return a table of the check."""
    return pd.read_csv(HERE / name)


def signed(r: pd.Series) -> str:
    """Return an estimate and its interval as the Part 2 page writes them."""
    a, b, c = (f"{r[k]:+.2f}".replace("-", "\u2212").replace("+0.00", "0.00").replace("\u22120.00", "0.00")
               for k in ("estimado", "ic_inf", "ic_sup"))  # fmt: skip
    return f"{a} ({b} to {c})"


def test_the_undercount_figures_are_the_tables() -> None:
    t = table("undercount.csv").query("base == 'grows'").set_index(["gap", "interval"])
    page = words("docs/results-part2.md")
    views = ["published kind", "departments left out", "slope may differ"]
    for gap, label in ((0.0, "the same"), (0.02, "2% fewer"), (0.03, "3% fewer"), (0.08, "8% fewer")):
        assert f"| {label} | {' | '.join(signed(t.loc[(gap, v)]) for v in views)} |" in page
    quote = t.xs("slope may differ", level="interval")
    assert (quote["ic_sup"] > 0).tolist() == [False, True, True, True]
    gaps = json.loads((HERE / "summary.json").read_text(encoding="utf-8"))["smallest_gap_that_reaches_0"]
    said = [f"{100 * gaps[v]:.0f}%" for v in views]
    assert said == ["11%", "3%", "1%"]
    assert "at 11%, 3% and 1% fewer" in page
    assert gaps["slope may differ"] < 0.01  # so a gap of 1% is enough
    assert '20 points more urban meant 1% fewer recorded, the interval would reach "no' in words("README.md")
    assert f"(p = {t.loc[(0.08, 'published kind'), 'holm']:.2f})" in page
    shift = table("undercount.csv")
    assert (shift["ic_sup"] - shift["hi_by_hand"]).abs().max() < 0.01


def test_the_two_models_of_the_undercount_are_both_told() -> None:
    """The gap that brings the leave-one-department-out interval to 0, alone and with half of all departures missing."""
    t = table("tipping.csv")
    main = t.iloc[0]
    alone = json.loads((HERE / "summary.json").read_text(encoding="utf-8"))["smallest_gap_that_reaches_0"]
    both = f"{main['departments_left_out_pct']:.1f}% to {100 * alone['departments left out']:.0f}% is enough"
    assert both == "2.5% to 3% is enough"
    assert words("docs/results-part2.md").count(both) == 2
    assert "2.5% to 3% (corrected" in words("docs/checks/bias-analysis/README.md")
    assert (t["departments_left_out_end_at_2pct"] < 0).all()  # so 2% is not enough under any of its assumptions
    assert f"gives {main['published_kind_pct']:.0f}% and 2.5%" in words("docs/results-part2.md")
    page = words("docs/checks/committee/README.md")
    for col in ("departments_left_out_pct", "published_kind_pct"):
        assert f"{t[col].min()}% to {t[col].max()}%" in page


def test_the_chance_figures_are_the_table() -> None:
    t = table("chance.csv")
    none, seen = t[t["way"] != "as published"], t[t["way"] == "as published"]
    assert len(none) == 16
    low, high = none["questioned"].min(), none["questioned"].max()
    assert low >= 0.2  # RULE.md: confirmed if every way gives 20% or more
    text = f"{100 * low:.0f}% to {100 * high:.0f}%"
    assert words("README.md").count(f"{text} of groups of 4") == 1
    assert f"own gain taken away in several ways, and some model still passed in {text} of those groups" in words(
        "README.md"
    )
    assert f"{text} of groups of 4" in words("docs/model-card.md")
    page = words("docs/results-prediction.md")
    assert f"still reaches 0.5 points in {text}" in page
    assert f"it is {100 * seen['questioned'].min():.0f}% to {100 * seen['questioned'].max():.0f}%" in page
    own = none["boosting_at_0.79"]
    assert f"by chance it reaches that in {100 * own.min():.0f}% to {100 * own.max():.0f}%" in page


def test_the_spatial_figures_are_the_simulation() -> None:
    t = table("simulation.csv").set_index("world")
    assert (t["datasets"] == 400).all()
    assert (t["not_settled"] == 0).all()
    holds = t.loc[[2, 3, 5], "holds_both"]
    text = f"{100 * holds.min():.0f}% to {100 * holds.max():.0f}%"
    assert f"passed the spatial check, with neighbours drawn in two ways, {text} of the time" in words("README.md")
    assert f"in {text} of simulations" in words("docs/model-card.md")
    hits = [
        f"{round(t.loc[k, 'holds_delaunay'] * t.loc[k, 'passed_plain'])} of {t.loc[k, 'passed_plain']}" for k in t.index
    ]
    third = f"{100 * 147 / 248:.0f}%"  # an independent recalculation of 2026-12-29, recorded in this check's README
    assert f"with a third, {third} with the first way." in words("README.md")
    assert f"in {third} with a third" in words("docs/model-card.md")
    one_way = "checked with only one of the two ways of choosing neighbours (computed after)"  # the Delaunay graph
    assert f"in {third} for a third, {one_way}" in words("site/src/findings/FindingsList.tsx")
    assert f"passed in {third} (147 of 248;" in words("docs/checks/committee/README.md")
    assert f"in 147 of 248 ({third})" in words("docs/results-part2.md")
    page = words("docs/results-part2.md")
    assert f"in {hits[1]} and {hits[2]} datasets" in page
    assert f"in {hits[4]} (93%)" in page
    lost = 1 - t.loc[[7, 8], "holds_delaunay"]
    assert f"that graph in {100 * lost[7]:.0f}%, and earlier emigration in {100 * lost[8]:.0f}%" in page
    assert lost[8] < 0.2 < lost[7]  # RULE.md: "losing there is weak evidence" needs both at 20% or more
    m = table("moran.csv").query("graph == 'delaunay' and links == 'all'").set_index("condition")["moran"]
    assert (
        f"(Moran's I {m['Urban__urbana']:.2f}) and the border distance smooth ({m['dist_frontera_mx_km']:.2f})" in page
    )


def test_the_rate_of_false_findings_in_the_readme() -> None:
    page = words("docs/checks/interval-coverage/README.md")
    assert "| None | published | 22.0 (" in page
    assert "| None, hard | published | 45.9 (" in page
    assert "in 22% to 46% of simulations where the average association is zero" in words("README.md")
    assert "with an assumed SD of 0.17 each" in page
    assert "**Slopes of all 11 conditions vary at once,** SD 0.17 each" in words(
        "docs/checks/interval-coverage/PLAN.md"
    )


def test_the_history_figures_are_the_table() -> None:
    t = table("history.csv").set_index(["condition", "version"])
    page = words("docs/results-part2.md")
    names = {
        "Urban__urbana": "Urban share",
        "dist_frontera_mx_km": "Distance to the Mexican border",
        "Education": "Education",
    }
    for term, label in names.items():
        assert (
            f"| {label} | {signed(t.loc[(term, 'as published')])} | {signed(t.loc[(term, 'with history')])} |" in page
        )
    study = pd.read_csv("docs/checks/municipal-history/associations.csv").query("version == 'any'").set_index("termino")
    for term in names:
        assert t.loc[(term, "with history"), "estimado"] == pytest.approx(study.loc[term, "estimate"], abs=1e-3)
    moved = [
        abs(t.loc[(v, "without earlier emigration"), "estimado"] - t.loc[(v, "as published"), "estimado"])
        for v in ("Urban__urbana", "Education")
    ]
    assert max(moved) < 0.001
    d = pd.read_csv("data/derived/dataset_dev.csv")
    sd = (100 * d["a1__urbana"] / d["a1__poblacion_total"]).std(ddof=0)
    odds = 100 * (
        1 - np.exp(t.loc[("Urban__urbana", "with history"), ["estimado", "ic_sup", "ic_inf"]].astype(float) * 20 / sd)
    )
    assert "(20 points more urban: {:.0f}% lower odds, {:.0f}% to {:.0f}%)".format(*odds) in words("README.md")


def test_the_fitter_is_the_study_s() -> None:
    assert len(table("fitter_check.csv")) == 7
    assert table("fitter_check.csv")["largest_difference"].max() < 1e-4
    s = table("second_fitter.csv")
    assert s["settled"].all()
    assert (s["sd"] - s["sd_second"]).abs().max() < 1e-3


def test_part4_names_what_amendment_1_implies() -> None:
    """The lead of the network, from the table of the same page."""
    page = words("docs/results-part4.md")
    raw, mapped, fixed = 1 - 0.010975 / 0.011137, 1 - 0.011174 / 0.011253, 1 - 0.011174 / 0.011217
    for score in ("0.010975", "0.011137", "0.011174", "0.011253", "0.011217"):
        assert score in page
    assert f"the network is {100 * mapped:.1f}% ahead ({100 * fixed:.1f}% against the corrected fit)" in page
    assert f"on the raw ones, {100 * raw:.1f}%" in page
    years = pd.read_csv("docs/checks/municipal-history/years_total.csv").set_index("anio")["emigrantes"]
    assert f"{years[2008]:,} dated departures, against {years[2007]:,} in 2007 and {years[2009]:,} in 2009" in page


def test_the_gap_between_women_and_men_after_the_map() -> None:
    """The published rates come after the map, which raises each odds ratio to its slope: both fits give 0.29."""
    after = []
    for path, slope in (
        (
            "reports/probabilidades/coeficientes.csv",
            json.loads(Path("reports/probabilidades/resumen.json").read_text())["mapa"][1],
        ),
        ("docs/checks/part4-variance/coeficientes_modelo.csv", 0.840),
    ):
        fit = pd.read_csv(path).set_index("termino")
        assert f"{np.exp(fit.loc['sex2', 'estimado']):.2f}" == "0.23"
        after.append(f"{np.exp(slope * fit.loc['sex2', 'estimado']):.2f}")
    assert after == ["0.29", "0.29"]
    assert "b = 0.840, and the model expects" in words("docs/results-part4.md")
    said = f"women's odds are {after[0]} times men's, other listed traits equal; "
    said += "0.23 is the model's coefficient before the map."
    outside = words("docs/checks/external-validation/README.md")  # the README links to it since 2027-01-01
    assert f"The model gives 0.23; the recalibration map moves it to {after[0]}." in outside
    for page in ("docs/model-card.md", "docs/results-part4.md"):
        assert f"which come after the recalibration map, {said}" in words(page)
    for page in ("README.md", "docs/model-card.md", "docs/results-part4.md"):
        assert not re.search(r"0\.29 (?:times men's )?\(", words(page))
    assert "women against men, 0.23 becomes 0.29" in words("docs/results-part4.md")


def test_the_readme_kept_the_limits_it_had() -> None:
    page = words("README.md")
    for said in (
        "a jackknife",
        "not a second confirmation",
        "Destination was never asked",
        "and probably more",
        "0.79 points",
    ):
        assert said in page
