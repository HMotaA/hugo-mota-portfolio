"""The intervals of Part 4's rates (docs/checks/rates-coverage): the counting has a known answer and can fail."""

import importlib
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from src.fits import binomial_glm

ROOT = Path(__file__).parents[1]
HERE = ROOT / "docs/checks/rates-coverage"
OURS = ("read", "engine", "simulate", "cover", "fitter")


@pytest.fixture
def ours() -> Iterator[Any]:
    """Import the check's modules by their short names, and leave no trace of them."""
    before = list(sys.path)
    sys.path.insert(0, str(HERE))
    kept = {n: sys.modules.pop(n) for n in OURS if n in sys.modules}
    yield importlib.import_module
    for n in OURS:
        sys.modules.pop(n, None)
    sys.modules.update(kept)
    sys.path[:] = before


def test_known_answer_of_18_equal_departments(ours: Any) -> None:
    """18 equal normal departments: leaving out with t17 covers 95%, 200 resamples about 91.5%, half as wide less."""
    rd = ours("read")
    rng, n, sets = np.random.default_rng(1), 18, 6000
    x = 1 + 0.1 * rng.standard_normal((sets, n))
    pick = rng.integers(0, n, (200, n))
    ends = np.percentile(x[:, pick].mean(axis=2), [2.5, 97.5], axis=1)
    mean = x.mean(axis=1)
    error = rd.jackknife(mean, (x.sum(axis=1, keepdims=True) - x) / (n - 1))
    truth = np.ones(sets)
    t17 = 100 * rd.covers(rd.around(mean, error, stats.t.ppf(0.975, n - 1)), truth).mean()
    # numpy's percentile of 200 sits at 5.975 of 201 places; the bootstrap SD is sqrt(17/18) of the t error
    reach = -stats.norm.ppf(5.975 / 201) * np.sqrt((n - 1) / n)
    expected = 100 * (1 - 2 * stats.t.sf(reach, n - 1))
    boot = 100 * rd.covers(tuple(ends), truth).mean()
    assert 91 < expected < 92
    assert t17 == pytest.approx(95, abs=0.9)
    assert boot == pytest.approx(expected, abs=1.2)
    middle, half = ends.mean(axis=0), (ends[1] - ends[0]) / 4
    assert rd.covers((middle - half, middle + half), truth).mean() < 0.7


def test_verdict_and_stretch(ours: Any) -> None:
    """An interval made half as wide needs twice the width, and the words follow the 93% line."""
    rd = ours("read")
    z = np.random.default_rng(2).standard_normal((40_000, 2))
    right = (np.exp(z - 1.96), np.exp(z + 1.96))
    half = (np.exp(z - 0.98), np.exp(z + 0.98))
    assert rd.stretch(right, np.ones(2)) == pytest.approx([1, 1], abs=0.02)
    assert rd.stretch(half, np.ones(2)) == pytest.approx([2, 2], abs=0.04)
    for ends, word in ((right, "stands"), (half, "too narrow")):
        mean, low, high = rd.share(rd.covers(ends, np.ones(2)))
        assert rd.verdict(low, high, mean) == word
    assert rd.verdict(92.5, 94.5, 93.5) == "near"
    assert rd.verdict(91.5, 93.5, 92.5) == "near, below"


def test_wilson_is_scipys(ours: Any) -> None:
    """The Wilson ends agree with scipy's."""
    low, high = ours("read").wilson(np.array([12.0]), np.array([4000.0]))
    ci = stats.binomtest(12, 4000).proportion_ci(method="wilson")
    assert (low[0], high[0]) == pytest.approx((ci.low, ci.high))


def test_missing_interval_is_a_miss(ours: Any) -> None:
    """A failed fit or a group with no departure never counts as covered."""
    rd = ours("read")
    ends = rd.around(np.array([0.0, np.nan, 1.0]), np.array([1.0, 1.0, 1.0]), 2.0)
    assert rd.covers(ends, np.ones(3)).tolist() == [False, False, True]


def test_the_table_has_every_crossing(ours: Any) -> None:
    """Crossings 1 to 7 together, then each one that has groups; 8 is by department and never joins them."""
    rd = ours("read")
    rng = np.random.default_rng(2)
    rates = np.exp(-6 + 0.1 * rng.standard_normal((50, 4)))
    names = ("new", "old", "seen", "new_sd", "new_jack", "seen_jack", "new_lo", "new_hi", "old_lo", "old_hi")
    got = dict.fromkeys(names, rates) | {"seen": rates * 1e5, "new_lo": rates * 0.8, "new_hi": rates * 1.25}
    got |= {k: np.full((50, 4), 0.1) for k in ("new_sd", "new_jack", "seen_jack")}
    got |= {"old_lo": rates * 0.9, "old_hi": rates * 1.1}
    t = rd.table(got, {"true": np.full(4, np.exp(-6))}, np.full(4, 1e5), np.array([1, 1, 7, 8]), (18, 9.65))
    groups = t[t["interval"] == rd.PUBLISHED].drop_duplicates("crossing").set_index("crossing")["groups"]
    assert {k: int(groups[k]) for k in ("1 to 7", "1", "7", "8")} == {"1 to 7": 3, "1": 2, "7": 1, "8": 1}


@pytest.fixture
def small(ours: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Any, Any]:
    """Return the engine and a made-up design: 6 departments, 5 municipalities each, 60 trait mixes."""
    pytest.importorskip("numba", reason="the study scripts' compiled fitter is installed on the Mac only")
    monkeypatch.chdir(ROOT)
    engine = ours("engine")
    names = pd.read_csv("docs/checks/part4-replication/coefficients.csv", index_col=0).index[1:30].tolist()
    rng = np.random.default_rng(3)
    keys = ("sex", "age_b", "t", "area", "ident", "size_b", "kids_b")
    columns = [[-1, *[i for i, n in enumerate(names) if n.startswith(k)]] for k in keys]
    assert sorted(i for c in columns for i in c if i >= 0) == list(range(29))
    mixes = np.column_stack([rng.choice(c, 60) for c in columns])
    mixes[: len(columns[2]), 2] = columns[2]
    codes = np.tile(mixes, (30, 1)).astype(np.int16)
    muni = np.repeat(np.arange(30), 60).astype(np.int32)
    py = rng.integers(500, 9000, len(muni)).astype(float)
    x = rng.standard_normal((30, 12)) * 0.3
    np.savez(tmp_path / "cells.npz", codes=codes, muni=muni, py=py, ev=rng.binomial(py.astype(int), 0.01).astype(float),
             dep=np.repeat(np.arange(1, 7), 5), x=x, names=np.array(names))  # fmt: skip
    for n in range(1, 9):
        t = pd.DataFrame({"sex": [1, 2], "age_b": [10, 10], "t": [2008, 2008], "dep": [1, 2], "mostrado": [True, True]})
        if n not in (1, 7, 8):
            t["mostrado"] = False
        t.to_csv(tmp_path / f"cruce_{n}.csv", index=False)
    return engine, engine.Design(tmp_path / "cells.npz", tmp_path)


def test_a_department_drawn_twice_is_two_departments(small: tuple[Any, Any]) -> None:
    """Counting a department's products twice gives the fit of a design that really holds it twice."""
    engine, d = small
    c = d.cells
    beta = np.zeros(42)
    work = c.work(c.ev, beta[1:30], np.full(30, -4.6), np.zeros(6))
    counts = np.array([[2, 1, 0, 1, 1, 1]])
    sd, quick = engine.refit(work, counts, 0.8, None)
    where = [0, 0, 1, 3, 4, 5]
    rows = np.concatenate([np.flatnonzero(work.dep == k) for k in where])
    double = engine.Work(
        np.repeat(np.arange(6), 5), work.w[rows], work.c[rows], work.q[rows], work.p_d[where], work.h_d[where]
    )
    keep = np.ones(6, dtype=np.bool_)
    sds = np.array([sd[0], 0.8, 0.0])
    reduced = importlib.import_module("fitter").reduced
    value, slow, _ = reduced(sds, -1, keep, double.dep, double.w, double.c, double.q, double.p_d, double.h_d)
    assert quick[0] == pytest.approx(slow, abs=1e-8)
    near = [double.value(np.array([s, 0.8, 0.0]), -1, keep) for s in np.exp(engine.DEP_GRID)]
    assert value <= min(near) + 1e-3


def test_rates_are_the_mean_mapped_chance(small: tuple[Any, Any]) -> None:
    """The split sum gives the person-year mean of expit(a + b logit p), computed cell by cell."""
    _, d = small
    c, beta = d.cells, np.random.default_rng(4).normal(0, 0.2, 42)
    beta[0] = -5
    eta = beta[0] + c.x[c.muni] @ beta[30:] + np.where(c.codes >= 0, beta[1:30][c.codes], 0).sum(axis=1)
    p = 1 / (1 + np.exp(-(-0.8 + 0.84 * eta)))
    for g, r in d.labels.iterrows():
        men = c.codes[:, 0] < 0
        hit = d.window & (men if r["sex"] == "1" else ~men)
        crossing = d.rows["crossing"][g]
        if crossing == 1:
            hit &= c.codes[:, 1] < 0
        elif crossing == 7:
            hit &= c.codes[:, 2] < 0
        else:
            hit &= c.dep[c.muni] == int(r["dep"]) - 1
        if hit.any():
            got = d.rates(beta[None], np.array([-0.8]), np.array([0.84]))[g, 0]
            assert got == pytest.approx(np.average(p[hit], weights=c.py[hit]), rel=1e-4)


def test_map_is_the_binomial_fit(small: tuple[Any, Any]) -> None:
    """The binned map equals statsmodels' fit on the cells, with all departments and without one."""
    _, d = small
    c, rng = d.cells, np.random.default_rng(5)
    left = rng.normal(0, 0.1, (6, 42))
    left[:, 0] = -4.5
    dep = c.dep[c.muni]
    x = left[dep, 0] + (c.x[c.muni] * left[dep, 30:]).sum(axis=1)
    x += np.where(c.codes >= 0, np.take_along_axis(left[dep, 1:30], np.maximum(c.codes, 0).astype(int), 1), 0).sum(
        axis=1
    )
    a, b = d.maps(c.ev, left)
    for k, at in ((0, np.ones(len(dep), dtype=bool)), (3, dep != 2)):
        want = binomial_glm(c.ev[at], c.py[at], np.column_stack([np.ones(at.sum()), x[at]]))
        assert (a[k], b[k]) == pytest.approx(tuple(want), abs=2e-3)


def test_truth_over_new_places_has_its_known_value(small: tuple[Any, Any], ours: Any) -> None:
    """With normal place effects the average rate is an integral; the mean of the drawn truths agrees with it."""
    _, d = small
    sm = ours("simulate")
    sim = sm.Simulator(d, sm.Arm(77, dep=0.5, muni=0.7))
    drawn = np.mean([sim.here(sim.world(sim.rng(i))) for i in range(3000)], axis=0)
    c, b = d.cells, sim.beta
    eta = b[0] + c.x[c.muni] @ b[30:] + np.where(c.codes >= 0, b[1:30][c.codes], 0).sum(axis=1)
    z, w = np.polynomial.hermite_e.hermegauss(60)
    p = (1 / (1 + np.exp(-(eta[:, None] + np.sqrt(0.5**2 + 0.7**2) * z)))) @ (w / w.sum())
    want = d.collect(c.py * p) / d.py_g
    ok = d.py_g > 0
    assert drawn[ok] == pytest.approx(want[ok], rel=0.06)


def test_readme_prints_the_tables_numbers() -> None:
    """Both coverage tables of the README are the ones of coverage.csv, and the verdict follows the rule."""
    t = pd.read_csv(HERE / "coverage.csv")
    t = t[t["crossing"] == "1 to 7"].set_index(["truth", "interval", "arm"])
    names = {
        "**Published procedure** (200 refits, percentiles)": "refits, percentile (published procedure)",
        "Same, department spread lost in every refit": "same, department spread lost in every refit",
        "Refits' spread, t17": "refits' spread, t",
        "Model, departments left out, t17": "model, departments left out, t",
        "Model, departments left out, t8.6": "model, departments left out, few t",
        "Observed rate, departments left out, t17": "observed rate, departments left out, t",
        "Observed rate, departments left out, t8.6": "observed rate, departments left out, few t",
        "Observed rate, chance only": "observed rate, binomial error only",
        "*Planted: published procedure, half as wide*": "planted: published procedure, half as wide",
    }
    text = (HERE / "README.md").read_text(encoding="utf-8")
    seen = 0
    for truth, title in (
        ("these 18 departments", "**The rate in these 18 departments**"),
        ("departments like them", "**The average rate in departments like them**"),
    ):
        block = text.split(title)[1].split("\n\n")[1].splitlines()
        arms = [c.strip(" `") for c in block[0].strip("|").split("|")][1:]
        for line in block[2:]:
            cells = [c.strip() for c in line.strip("|").split("|")]
            name = names.get(cells[0]) or names[cells[0].strip("*")]
            for arm, shown in zip(arms, cells[1:], strict=True):
                assert float(shown.strip("*")) == t.loc[(truth, name, arm), "coverage"], (truth, name, arm)
                seen += 1
        published = t.xs("refits, percentile (published procedure)", level="interval").loc[truth]
        assert set(published["verdict"]) == {"too narrow"}
    assert seen == 6 * (8 + 8)


def test_no_single_department_is_shown() -> None:
    """Crossing 8 appears only as an average, and the real intervals leave it out."""
    real = pd.read_csv(HERE / "real_intervals.csv")
    assert len(real) == 250
    assert 8 not in set(real["crossing"])
    assert "dep" not in real


CAUTIOUS = "model, departments left out, few t"


def test_the_page_gives_the_cautious_intervals_of_the_table() -> None:
    """The seven rows by sex and age: published interval and rate as published, cautious one from real_intervals.csv."""
    real = pd.read_csv(HERE / "real_intervals.csv").query("crossing == 1").set_index(["sex", "age_b"])
    old = pd.read_csv(ROOT / "reports/probabilidades/cruce_1.csv").set_index(["sex", "age_b"])
    page = (ROOT / "docs/results-part4.md").read_text(encoding="utf-8")
    rows = [("Men", 15), ("Men", 20), ("Men", 30), ("Men", 45), ("Women", 15), ("Women", 20), ("Women", 30)]
    for who, age in rows:
        at = (1 if who == "Men" else 2, age)
        o, r = (
            100 * old.loc[at, ["p_modelo", "ic_inf", "ic_sup"]].astype(float),
            100 * real.loc[at].filter(like=CAUTIOUS),
        )
        want = f"| {o.iloc[0]:.2f}% ({o.iloc[1]:.2f}\u2013{o.iloc[2]:.2f}) | {r.iloc[0]:.2f}\u2013{r.iloc[1]:.2f} |"
        line = next(x for x in page.splitlines() if x.startswith(f"| {who} {age}\u2013{age + 4} | ") and "% (" in x)
        assert line.endswith(want), (line, want)


def test_the_page_sentences_follow_the_tables() -> None:
    """The range, the count of rates outside, the six settings and what the map does come from the check's tables."""
    page = " ".join((ROOT / "docs/results-part4.md").read_text(encoding="utf-8").split())
    t = (
        pd.read_csv(HERE / "coverage.csv")
        .query("crossing == '1 to 7'")
        .set_index(["truth", "interval", "arm"])["coverage"]
    )
    six = ["equal", "low", "high", "alike", "closest", "heavy"]
    like, name = t["departments like them", CAUTIOUS][six], "refits, percentile (published procedure)"
    assert (round(like[:5].min()), round(like[:5].max()), round(like["heavy"])) == (97, 99, 84)
    assert "in 97% to 99% of cases in five of six settings and 84% in the sixth, where a few places are extreme" in page
    again = pd.read_csv(HERE.parent / "rates-intervals/coverage.csv").set_index(["setting", "interval", "truth"])
    row = again.loc[("heavy", "cautious interval", "departments like them")]
    said = f"held in {row['coverage']}% of cases, with the rate above in {row['truth_above']}% and below in"
    assert f"{said} {row['truth_below']}%." in page
    main = pd.concat([t["these 18 departments", name][six], t["departments like them", name][six[:5]]])
    assert 68 <= main.min() < 72
    assert 80 < main.max() <= 82
    assert "about 68% to 82% of the time, not 95%" in page
    g = pd.concat([pd.read_csv(ROOT / f"reports/probabilidades/cruce_{n}.csv").query("mostrado") for n in range(1, 8)])
    outside = (g["tasa_observada"] < g["ic_inf"]) | (g["tasa_observada"] > g["ic_sup"])
    assert (outside.sum(), len(g)) == (70, 250)
    assert "in 70 of the 250 groups" in page
    lift = pd.read_csv(HERE / "map_lift.csv").set_index("what")
    assert round(lift.loc["all departures, 2008-2017", "median"], 2) == 1.13
    assert (round(lift.loc["crossings 1 to 7", "lowest"], 2), round(lift.loc["crossings 1 to 7", "highest"], 1)) == (
        0.93,
        2.5,
    )
    assert "by 1.13 times in total and by 0.93 to 2.5 times in single groups" in page
    before = 118_692 / lift.loc["all departures, 2008-2017", "median"]
    assert f"expects about {round(before, -3):,.0f} departures (118,692 / 1.128)" in page
    assert f"(\u2212{100 * (1 - before / 126_202):.0f}%), and part of what the map corrects" in page


def test_no_table_gives_the_observed_rate_with_departments_left_out() -> None:
    """The observed rate with departments left out stays out of the real-data table."""
    real = pd.read_csv(HERE / "real_intervals.csv")
    assert not [c for c in real if c.startswith("observed rate, departments left out")]
