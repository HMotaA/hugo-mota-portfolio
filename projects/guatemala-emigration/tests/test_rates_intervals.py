"""Three interval methods for Part 4's rates (docs/checks/rates-intervals): known answers, and checks that can fail."""

import importlib
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
from scipy import integrate, stats

ROOT = Path(__file__).parents[1]
HERE = ROOT / "docs/checks/rates-intervals"
OURS = ("read", "engine", "simulate", "cover", "fitter", "nested", "tails", "student", "read_trial")


@pytest.fixture
def ours(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    """Import the check's modules by their short names, and leave no trace of them."""
    monkeypatch.chdir(ROOT)
    before = list(sys.path)
    sys.path[:0] = [str(HERE), str(HERE.parent / "map-refit"), str(HERE.parent / "rates-coverage")]
    kept = {n: sys.modules.pop(n) for n in OURS if n in sys.modules}
    yield importlib.import_module
    for n in OURS:
        sys.modules.pop(n, None)
    sys.modules.update(kept)
    sys.path[:] = before


def test_the_average_chance_is_the_integral(ours: Any) -> None:
    """The grid gives scipy's integral, for one normal, one t with 3 degrees of freedom and two normals together."""
    tl = ours("tails")
    for nu in (3.0, np.inf):
        law, scale = tl.unit(nu)
        table = tl.average(tl.shape(0.8, nu))
        for eta in (-7.013, -4.5, 0.3):
            want = integrate.quad(
                lambda x, e=eta, f=law, s=0.8 * scale: f.pdf(x / s) / s / (1 + np.exp(-e - x)), -60, 60, points=[0, 7],
                limit=400,
            )[0]  # fmt: skip
            assert tl.look_up(table, np.array([eta]))[0] == pytest.approx(want, rel=2e-3)
    two = tl.average(tl.together(tl.shape(0.6), tl.shape(0.8)))
    assert tl.look_up(two, np.array([-6.0]))[0] == pytest.approx(
        tl.look_up(tl.average(tl.shape(1.0)), np.array([-6.0]))[0], rel=1e-3
    )
    low = tl.look_up(tl.average(tl.shape(0.8, 3.0)), np.array([-7.0]))
    assert low[0] > 1.05 * tl.look_up(tl.average(tl.shape(0.8)), np.array([-7.0]))[0]  # the tail raises the average


def test_a_rare_jump_and_a_cut_have_their_known_chance(ours: Any) -> None:
    """A jump moves the mean by its chance times its size; a cut keeps the chance inside it."""
    tl = ours("tails")
    law = tl.shape(0.5)
    assert tl.rare(law) @ tl.X == pytest.approx(0.02 * 2.5, abs=1e-6)
    inside, chance = tl.cut(law, 0.99)
    assert chance == pytest.approx(stats.norm.cdf(0.99, scale=0.5) * 2 - 1, abs=1e-6)
    assert inside.sum() == pytest.approx(1)


def test_the_tail_is_learned_from_many_places(ours: Any) -> None:
    """With 266 places, t effects are mostly read as a heavy tail and normal ones never as t with 3 or 4."""
    tl, rng = ours("tails"), np.random.default_rng(1)
    heavy = [tl.learned(rng.standard_t(3, 266)) for _ in range(60)]
    normal = [tl.learned(rng.standard_normal(266)) for _ in range(60)]
    assert np.mean(np.array(heavy) <= 4) > 0.9
    assert np.mean(np.array(normal) <= 4) == 0


def test_shortest_margins_equal_a_full_search(ours: Any) -> None:
    """The best fixed margins are those of trying every pair, and they hold 95% of each setting."""
    tl, rng = ours("tails"), np.random.default_rng(2)
    gap = np.vstack([rng.standard_normal(60) * 0.3, rng.standard_normal(60) * 0.2 + 0.4])
    low, up = tl.shortest(gap)
    ends = np.append(gap.ravel(), 0)
    full = min(
        max(u, 0) - min(v, 0)
        for v in ends for u in ends
        if u >= v and (((gap >= min(v, 0)) & (gap <= max(u, 0))).mean(axis=1) >= 0.95).all()
    )  # fmt: skip
    assert low + up == pytest.approx(full)
    assert (((gap >= -low) & (gap <= up)).mean(axis=1) >= 0.95).all()


def test_intervals_hold_what_they_should_and_the_planted_one_fails(ours: Any) -> None:
    """A t interval on t errors holds 95%, the cautious one more, half of it is called too narrow, a gap is a miss."""
    rt = ours("read_trial")
    rng, n = np.random.default_rng(3), 4000
    z, chi = rng.standard_normal((n, 3)), np.sqrt(rng.chisquare(17, (n, 3)) / 17)
    got = {"point": np.exp(0.2 * z), "jack": 0.2 * chi, "lift3": np.full((n, 3), 0.3), "lift": np.zeros((n, 3)),
           "q_low": np.full((n, 3), -3.0), "q_high": np.full((n, 3), 1.0), "lo": np.exp(0.2 * z - 0.1),
           "hi": np.exp(0.2 * z + 0.1), "sd": 0.2 * chi}  # fmt: skip
    t = rt.coverage(got, {"true": np.ones(3)}, np.array([True, True, False]), (18, 9.65)).set_index("interval")
    assert t.loc[rt.T17, "coverage"] == pytest.approx(95, abs=0.8)
    assert t.loc[rt.TL, "coverage"] == t.loc[rt.T17, "coverage"] < t.loc[rt.CAUTIOUS, "coverage"]
    assert t.loc[rt.T3, "truth_above"] < t.loc[rt.T17, "truth_above"]
    lo, hi = (v[0, 0] for v in rt.intervals(got, 18, 9.65)[rt.B])
    assert (lo, hi) == pytest.approx(got["point"][0, 0] * np.exp(np.array([-1, 3]) * got["jack"][0, 0]))
    assert t.loc[rt.PLANT, "verdict"] == "too narrow"
    got["point"][:400] = np.nan
    gaps = rt.coverage(got, {"true": np.ones(3)}, np.array([True, True, False]), (18, 9.65)).set_index("interval")
    assert gaps.loc[rt.T17, "coverage"] == pytest.approx(85.5, abs=1)


def table(rt: Any, **change: Any) -> pd.DataFrame:
    """Return a coverage table where all three pass, but for what `change` says of one interval: (column, value)."""
    rows = [
        {"setting": s, "interval": i, "truth": w, "coverage": 96.0, "mc_high": 97.0, "groups_under_90": 0.0,
         "width_over_cautious": 0.9, "median_upper_over_lower": {rt.TL: 5.0, rt.T3: 6.0, rt.B: 4.0}[i]}
        for s in rt.SETTINGS for i in rt.TRIED for w in (rt.HERE_18, rt.LIKE)
    ]  # fmt: skip
    t = pd.DataFrame(rows)
    for name, (setting, column, value) in change.items():
        t.loc[(t["interval"] == getattr(rt, name)) & (t["setting"] == setting), column] = value
    return t


def test_the_choice_follows_the_rule(ours: Any) -> None:
    """The narrowest that passes; ties go to the simpler; the wrong setting, group bar or width stops an interval."""
    rt = ours("read_trial")

    def chosen(**change: Any) -> list[str]:
        c = rt.choice(table(rt, **change))
        return c.loc[c["chosen"], "interval"].tolist()

    assert chosen() == [rt.B]
    assert chosen(B=("closest", "median_upper_over_lower", 4.95)) == [rt.TL]
    assert chosen(B=("heavy", "mc_high", 92.9)) == [rt.TL]
    assert chosen(B=("low", "groups_under_90", 10.4)) == [rt.TL]
    assert chosen(B=("low", "width_over_cautious", 1.01)) == [rt.TL]
    assert chosen(B=("heavy", "width_over_cautious", 1.5)) == [rt.B]
    assert chosen(B=("low", "mc_high", 90), TL=("low", "mc_high", 90), T3=("rare", "mc_high", 90)) == []


@pytest.fixture
def small(ours: Any, tmp_path: Path) -> tuple[Any, Any]:
    """Return the studentised bootstrap and a made-up design: 6 departments, 5 municipalities each, 60 trait mixes."""
    pytest.importorskip("numba", reason="the study scripts' compiled fitter is installed on the Mac only")
    student = ours("student")
    names = pd.read_csv("docs/checks/part4-replication/coefficients.csv", index_col=0).index[1:30].tolist()
    rng = np.random.default_rng(3)
    keys = ("sex", "age_b", "t", "area", "ident", "size_b", "kids_b")
    columns = [[-1, *[i for i, n in enumerate(names) if n.startswith(k)]] for k in keys]
    mixes = np.column_stack([rng.choice(c, 60) for c in columns])
    mixes[: len(columns[2]), 2] = columns[2]
    muni = np.repeat(np.arange(30), 60).astype(np.int32)
    py = rng.integers(500, 9000, len(muni)).astype(float)
    np.savez(tmp_path / "cells.npz", codes=np.tile(mixes, (30, 1)).astype(np.int16), muni=muni, py=py,
             ev=rng.binomial(py.astype(int), 0.005).astype(float), dep=np.repeat(np.arange(1, 7), 5),
             x=rng.standard_normal((30, 12)) * 0.3, names=np.array(names))  # fmt: skip
    for n in range(1, 9):
        t = pd.DataFrame({"sex": [1, 2], "age_b": [10, 10], "t": [2008, 2008], "dep": [1, 2], "mostrado": n in (1, 8)})
        t.to_csv(tmp_path / f"cruce_{n}.csv", index=False)
    return student, student.Design(tmp_path / "cells.npz", tmp_path)


def test_the_error_of_all_departments_once_is_the_published_jackknife(small: tuple[Any, Any], ours: Any) -> None:
    """The resample that is the data itself has the jackknife error of the rate, and copies count as the rule says."""
    student, d = small
    c, one = d.cells, np.ones((1, 6), dtype=np.int64)
    work = c.work(c.ev, np.zeros(29), np.full(30, -5.3), np.zeros(6))
    left = student.careful(work, 1 - np.eye(6), 0.3)[1]
    a, b = d.maps(c.ev, left)  # over all six, then without each
    full = student.careful(work, one, 0.3)[1]
    r = d.rates(np.vstack([full, left]), a, b)
    want = ours("read").jackknife(r[:, 0], r[:, 1:])
    main = (d.rows["crossing"] != 8).to_numpy() & (d.py_g > 0)
    s = student.Student(d, one)
    for exact in (True, False):
        logs, error = s.pivots(c.ev, work, 0.3, main, exact)
        assert np.exp(logs[main, 0]) == pytest.approx(r[main, 0], rel=2e-3)
        assert error[:, 0] == pytest.approx(want[main], rel=0.03)
    twice = student.Student(d, np.array([[2, 1, 1, 1, 1, 0]]))
    gaps = np.arange(1.0, 6.0)[:, None]
    by_hand = np.sqrt((16 / 2 + 25 * (4 + 9 + 16 + 25)) / (6 * 5))
    assert twice.errors(gaps)[0, 0] == pytest.approx(by_hand)


def test_the_curve_is_the_rate_near_its_middle(small: tuple[Any, Any]) -> None:
    """A small move of the coefficients changes the log rate as the full sum over cells does."""
    student, d = small
    main = (d.rows["crossing"] != 8).to_numpy() & (d.py_g > 0)
    rng = np.random.default_rng(4)
    middle = np.r_[-6.5, rng.normal(0, 0.2, 41)]
    at, to = middle + rng.normal(0, 0.05, 42), middle + rng.normal(0, 0.05, (3, 42))
    curve = student.Curve(d, middle, main)
    n = len(to) + 1
    logs = np.log(d.rates(np.vstack([at, to]), np.zeros(n), np.ones(n))[main])
    assert pytest.approx(logs[:, 1:] - logs[:, :1], abs=2e-3) == curve.gap(at, to).T


def test_the_curve_follows_every_trait(small: tuple[Any, Any], tmp_path: Path) -> None:
    """The first trait (women) has code 0 and the reference -1: each sex moves as it should."""
    student, _ = small
    with np.load(tmp_path / "cells.npz") as saved:
        made = dict(saved)
    for mix, woman in ((0, -1), (1, 0)):  # the first two trait mixes: men and women of 10 to 14 in 2008
        made["codes"][mix::60, :3] = [woman, -1, -1]
    np.savez(tmp_path / "cells.npz", **made)
    d = student.Design(tmp_path / "cells.npz", tmp_path)
    main = (d.rows["crossing"] == 1).to_numpy() & (d.py_g > 0)
    assert main.sum() == 2
    middle = np.r_[-6.5, np.zeros(41)]
    to = np.tile(middle, (1, 1))
    to[0, 1] = 0.05
    gap = student.Curve(d, middle, main).gap(middle, to)[0]
    logs = np.log(d.rates(np.vstack([middle, to]), np.zeros(2), np.ones(2))[main])
    assert gap == pytest.approx(logs[:, 1] - logs[:, 0], abs=2e-3)
    assert sorted(gap) == pytest.approx([0, 0.05], abs=2e-3)


def test_readme_prints_the_tables_numbers() -> None:
    """The four tables by setting are coverage.csv's, and the verdict is the one that the rule gives."""
    t = pd.read_csv(HERE / "coverage.csv").set_index(["truth", "interval", "setting"])
    names = {
        "**TL**, learned tail": "TL, learned tail", "**T3**, assumed tail": "T3, assumed tail",
        "**B**, studentised bootstrap": "B, studentised bootstrap", "**Cautious interval**": "cautious interval",
        "Departments left out, t17": "departments left out, t17", "R1, map refitted, percentile": None,
        "R2, map refitted, spread": None, "*Planted: cautious, half as wide*": "planted: cautious, half as wide",
    }  # fmt: skip
    text, seen = (HERE / "README.md").read_text(encoding="utf-8"), 0
    like = "departments like them"
    for title, truth, column in (
        ("**The average rate in departments like them**", like, "coverage"),
        ("**The rate in these 18 departments**", "these 18 departments", "coverage"),
        ("**Percent of groups held less than 90% of the time**", like, "groups_under_90"),
        ("**Width over the cautious interval's**", like, "width_over_cautious"),
    ):
        block = text.split(title)[1].split("\n\n")[1].splitlines()
        settings = [c.strip(" `") for c in block[0].strip("|").split("|")][1:]
        for line in block[2:]:
            name, *shown = [c.strip() for c in line.strip("|").split("|")]
            for setting, v in zip(settings, shown, strict=True):
                assert float(v) == t.loc[(truth, names[name] or name, setting), column], (truth, name, setting)
                seen += 1
    assert seen == 7 * (8 + 5 + 4 + 3)
    c = pd.read_csv(HERE / "choice.csv")
    assert not c["passes"].any()
    assert not c["chosen"].any()


def test_real_intervals_are_the_earlier_ones_and_show_no_department() -> None:
    """The cautious interval is that of the earlier check; crossing 8 stays out."""
    real = pd.read_csv(HERE / "real_intervals.csv")
    old = pd.read_csv(HERE.parent / "map-refit/real_intervals.csv")
    assert (len(real), 8 in set(real["crossing"]), "dep" in real) == (250, False, False)
    for end in ("low", "high"):
        now, before = (x[f"cautious interval: {end}"].to_numpy() for x in (real, old))
        assert now == pytest.approx(before, rel=1e-5)
