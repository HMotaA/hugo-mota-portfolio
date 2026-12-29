"""Intervals that refit the map in every resample (docs/checks/map-refit): the steps have known answers and can fail."""

import importlib
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from src.fits import binomial_glm

ROOT = Path(__file__).parents[1]
HERE = ROOT / "docs/checks/map-refit"
OURS = ("read", "engine", "simulate", "cover", "fitter", "nested", "count")


@pytest.fixture
def ours(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    """Import the check's modules by their short names, and leave no trace of them."""
    pytest.importorskip("numba", reason="the study scripts' compiled fitter is installed on the Mac only")
    monkeypatch.chdir(ROOT)
    before = list(sys.path)
    sys.path[:0] = [str(HERE), str(HERE.parent / "rates-coverage")]
    kept = {n: sys.modules.pop(n) for n in OURS if n in sys.modules}
    yield importlib.import_module
    for n in OURS:
        sys.modules.pop(n, None)
    sys.modules.update(kept)
    sys.path[:] = before


@pytest.fixture
def small(ours: Any, tmp_path: Path) -> tuple[Any, Any]:
    """Return `nested` and a made-up design: 6 departments, 5 municipalities each, 60 trait mixes."""
    nested = ours("nested")
    names = pd.read_csv("docs/checks/part4-replication/coefficients.csv", index_col=0).index[1:30].tolist()
    rng = np.random.default_rng(3)
    keys = ("sex", "age_b", "t", "area", "ident", "size_b", "kids_b")
    columns = [[-1, *[i for i, n in enumerate(names) if n.startswith(k)]] for k in keys]
    mixes = np.column_stack([rng.choice(c, 60) for c in columns])
    mixes[: len(columns[2]), 2] = columns[2]
    muni = np.repeat(np.arange(30), 60).astype(np.int32)
    mix = rng.permutation(len(muni))  # cells in no order, so that the sorting by municipality matters
    py = rng.integers(500, 9000, len(muni)).astype(float)
    np.savez(tmp_path / "cells.npz", codes=np.tile(mixes, (30, 1)).astype(np.int16)[mix], muni=muni[mix], py=py,
             ev=rng.binomial(py.astype(int), 0.01).astype(float), dep=np.repeat(np.arange(1, 7), 5),
             x=rng.standard_normal((30, 12)) * 0.3, names=np.array(names))  # fmt: skip
    for n in range(1, 9):
        t = pd.DataFrame({"sex": [1, 2], "age_b": [10, 10], "t": [2008, 2008], "dep": [1, 2], "mostrado": n in (1, 8)})
        t.to_csv(tmp_path / f"cruce_{n}.csv", index=False)
    return nested, nested.Design(tmp_path / "cells.npz", tmp_path)


def cell_logits(d: Any, left: np.ndarray) -> np.ndarray:
    """Return each cell's logit p from the coefficients of its department's held-out fit."""
    c = d.cells
    dep = c.dep[c.muni]
    x = left[dep, 0] + (c.x[c.muni] * left[dep, 30:]).sum(axis=1)
    picked = np.take_along_axis(left[dep, 1:30], np.maximum(c.codes, 0).astype(int), 1)
    out: np.ndarray = x + np.where(c.codes >= 0, picked, 0).sum(axis=1)
    return out


def test_every_copy_is_left_out(small: tuple[Any, Any]) -> None:
    """A department drawn three times leaves with its three copies; the others keep their counts."""
    nested, d = small
    inner = nested.Inner(d, np.array([[3, 1, 0, 1, 1, 0], [1, 1, 1, 1, 1, 1]]))
    assert inner.without[:4].tolist() == [
        [0, 1, 0, 1, 1, 0],
        [3, 0, 0, 1, 1, 0],
        [3, 1, 0, 0, 1, 0],
        [3, 1, 0, 1, 0, 0],
    ]
    assert len(inner.without) == 4 + 6


def test_the_map_of_a_resample_is_the_binomial_fit_on_the_copied_cells(small: tuple[Any, Any]) -> None:
    """statsmodels, on cells repeated as often as their department was drawn, gives the same a and b."""
    nested, d = small
    c, counts, rng = d.cells, np.array([[3, 1, 0, 1, 1, 0]]), np.random.default_rng(5)
    inner = nested.Inner(d, counts)
    left = rng.normal(0, 0.1, (6, 42))
    left[:, 0] = [-6.5, -4.5, -4.5, -4.0, -4.2, -4.5]
    chance = 1 / (1 + np.exp(-(cell_logits(d, left) + (c.dep[c.muni] == 0))))  # the first leaves more than predicted
    ev = rng.binomial(c.py.astype(int), chance).astype(float)
    a, b = inner.maps(ev, left[inner.dep])
    rows = np.repeat(np.arange(len(c.muni)), counts[0][c.dep[c.muni]])
    x = cell_logits(d, left)[rows]
    want = binomial_glm(ev[rows], c.py[rows], np.column_stack([np.ones(len(x)), x]))
    assert (a[0], b[0]) == pytest.approx(tuple(want), abs=1e-3)
    once = np.flatnonzero(counts[0][c.dep[c.muni]] > 0)
    x = cell_logits(d, left)[once]
    wrong = binomial_glm(ev[once], c.py[once], np.column_stack([np.ones(len(x)), x]))
    assert abs(wrong[1] - b[0]) > 1e-2  # planted: copies counted once give another map


def test_all_departments_once_give_the_published_steps(small: tuple[Any, Any]) -> None:
    """The resample that is the data itself returns the point and its map."""
    nested, d = small
    c = d.cells
    work = c.work(c.ev, np.zeros(29), np.full(30, -4.6), np.zeros(6))
    one = np.ones((1, 6), dtype=np.int64)
    full = nested.refit(work, one, 0.8, None)[1]
    point = d.publish(c.ev, work, full[0], (0.8, None), one)
    n = nested.Inner(d, one).run(c.ev, work, 0.8, point.ab)
    assert (n.a[0], n.b[0]) == pytest.approx(point.ab, abs=2e-2)  # that map bins departures too
    ok = d.py_g > 0
    assert n.moved[ok, 0] == pytest.approx(point.point[ok], rel=1e-3)


def test_a_fit_that_fails_is_a_gap_not_a_number(small: tuple[Any, Any]) -> None:
    """A held-out fit without an answer leaves its resample without a map, and only that one."""
    nested, d = small
    inner = nested.Inner(d, np.array([[1, 1, 1, 1, 1, 1], [2, 1, 1, 1, 1, 0]]))
    beta = np.zeros((11, 42))
    beta[:, 0] = np.linspace(-4.7, -4.3, 11)
    beta[8] = np.nan
    a, b = inner.maps(d.cells.ev, beta)
    assert np.isnan([a[1], b[1]]).all()
    assert np.isfinite([a[0], b[0]]).all()


def test_intervals_and_words(ours: Any) -> None:
    """A right interval stands, the planted half is too narrow, and a missing one is a miss."""
    ct = ours("count")
    z = np.random.default_rng(6).standard_normal((4000, 3)) * 0.1
    one = np.full(z.shape, 0.1)
    got = {"point": np.exp(z), "lo": np.exp(z - 0.196), "hi": np.exp(z + 0.196), "sd": one * np.sqrt(17 / 18),
           "fixed_lo": np.exp(z - 0.1), "fixed_hi": np.exp(z + 0.1), "jack": one}  # fmt: skip
    t = ct.coverage(got, {"true": np.ones(3)}, np.array([1, 2, 8]), (18, 9.65)).query("crossing == '1 to 7'")
    t = t.set_index("interval")
    assert t["coverage"].to_dict() == pytest.approx(
        {ct.R1: 95, ct.R2: 95, ct.FIXED: 68.3, ct.CAUTIOUS: 95, ct.PLANT: 67.3}, abs=2.5
    )
    assert t.loc[ct.R1, "verdict"] == "stands"
    assert {t.loc[ct.PLANT, "verdict"], t.loc[ct.FIXED, "verdict"]} == {"too narrow"}
    got["lo"][:400] = np.nan
    gaps = ct.coverage(got, {"true": np.ones(3)}, np.array([1, 2, 8]), (18, 9.65)).set_index(["interval", "crossing"])
    assert gaps.loc[(ct.R1, "1 to 7"), "coverage"] == pytest.approx(85.5, abs=1)


def made(ct: Any, heavy: dict[str, float], width: dict[str, float], others: float = 96.0) -> pd.DataFrame:
    """Return a coverage table where only `heavy` differs between intervals."""
    return pd.DataFrame(
        [
            {
                "setting": s, "interval": i, "truth": w, "crossing": "1 to 7", "groups_under_90": 0.0,
                "coverage": heavy[i] if s == "heavy" else others, "mc_high": heavy[i] if s == "heavy" else others,
                "median_upper_over_lower": width[i],
            }
            for s in ct.SETTINGS for i in (ct.R1, ct.R2, ct.CAUTIOUS) for w in ("these", "like")
        ]
    )  # fmt: skip


def test_the_choice_follows_the_rule(ours: Any) -> None:
    """Good in all six wins; else five settings and no worse in `heavy`; else nothing is chosen."""
    ct = ours("count")

    def chosen(*args: Any) -> list[str]:
        c = ct.choice(made(ct, *args))
        return c.loc[c["chosen"], "interval"].tolist()

    width = {ct.R1: 2.0, ct.R2: 2.5, ct.CAUTIOUS: 3.0}
    assert chosen({ct.R1: 85, ct.R2: 94, ct.CAUTIOUS: 95}, width) == [ct.R2]
    assert chosen({ct.R1: 82, ct.R2: 81, ct.CAUTIOUS: 84}, width) == [ct.R1]
    assert chosen({ct.R1: 70, ct.R2: 70, ct.CAUTIOUS: 84}, width) == [ct.CAUTIOUS]
    assert chosen({ct.R1: 95, ct.R2: 95, ct.CAUTIOUS: 95}, width | {ct.R2: 1.99}) == [ct.R1]
    assert chosen({ct.R1: 95, ct.R2: 95, ct.CAUTIOUS: 95}, width, 80.0) == []


def test_readme_prints_the_tables_numbers() -> None:
    """The three coverage tables of the README are coverage.csv's, and the choice is the one it states."""
    t = pd.read_csv(HERE / "coverage.csv").query("crossing == '1 to 7'").set_index(["truth", "interval", "setting"])
    names = {
        "**R1**, map refitted, percentile": "map refitted, percentile",
        "**R2**, map refitted, spread": "map refitted, spread",
        "Published procedure (map fixed)": "published procedure (map fixed)",
        "**Cautious interval**": "cautious interval",
        "*Planted: R1 half as wide*": "planted: map refitted, half as wide",
    }
    text, seen = (HERE / "README.md").read_text(encoding="utf-8"), 0
    for title, truth, column in (
        ("**The rate in these 18 departments**", "these 18 departments", "coverage"),
        ("**The average rate in departments like them**", "departments like them", "coverage"),
        ("**Percent of groups held less than 90% of the time**", "departments like them", "groups_under_90"),
    ):
        block = text.split(title)[1].split("\n\n")[1].splitlines()
        settings = [c.strip(" `") for c in block[0].strip("|").split("|")][1:]
        for line in block[2:]:
            name, *shown = [c.strip() for c in line.strip("|").split("|")]
            for setting, v in zip(settings, shown, strict=True):
                assert float(v) == t.loc[(truth, names[name], setting), column], (truth, name, setting)
                seen += 1
    assert seen == 6 * (5 + 5 + 3)
    c = pd.read_csv(HERE / "choice.csv").set_index("interval")
    assert c.index[c["chosen"]].tolist() == ["cautious interval"]
    assert not c["good_in_all"].any()
    assert set(t["datasets"]) == {1000}


def test_real_intervals_are_the_earlier_ones_and_show_no_department() -> None:
    """The cautious and published columns are those of the earlier check; crossing 8 stays out."""
    real = pd.read_csv(HERE / "real_intervals.csv")
    old = pd.read_csv(HERE.parent / "rates-coverage/real_intervals.csv")
    assert (len(real), 8 in set(real["crossing"]), "dep" in real) == (250, False, False)
    for end in ("low", "high"):
        earlier = old[f"model, departments left out, few t: {end}"].to_numpy()
        assert real[f"cautious interval: {end}"].to_numpy() == pytest.approx(earlier, rel=1e-5)
    assert real["published (R): low"].to_numpy() == pytest.approx(old["ic_inf"].to_numpy(), rel=1e-6)
