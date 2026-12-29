"""The search of docs/checks/gp-starts: its likelihood, its choice of the best, and whether it can catch a poor fit."""

import csv
import re
import sys
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import check_grad
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
from threadpoolctl import threadpool_limits

sys.path.insert(0, "docs/checks/gp-starts")
import fast

LIMIT = 0.1


@pytest.fixture(autouse=True)
def one_thread() -> Iterator[None]:
    """Small matrices on many threads take minutes on a busy computer."""
    with threadpool_limits(1):
        yield


@pytest.fixture(scope="module")
def made_up() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return inputs, a target that bends with the first input, and a known noise."""
    rng = np.random.default_rng(5)
    x = rng.normal(size=(60, 3))
    return x, np.sin(2 * x[:, 0]) + 0.1 * rng.normal(size=60), rng.uniform(0.001, 0.02, 60)


def test_the_likelihood_is_scikit_learns(made_up: tuple[np.ndarray, np.ndarray, np.ndarray]) -> None:
    x, r, alpha = made_up
    like = fast.Likelihood(x, r, alpha)
    kernel = ConstantKernel(1.0) * RBF(np.ones(3), (0.01, 1000.0)) + WhiteKernel(0.1, (1e-6, 10.0))
    gp = GaussianProcessRegressor(kernel, alpha=alpha, normalize_y=True, optimizer=None).fit(x, r)
    for theta in np.random.default_rng(1).uniform(-2, 1, (5, 5)):
        value, grad = like.value(theta)
        lml, sk = gp.log_marginal_likelihood(theta, eval_gradient=True)
        assert -value == pytest.approx(lml, abs=1e-8)
        assert -grad == pytest.approx(sk, abs=1e-6)
        assert check_grad(lambda t: like.value(t)[0], lambda t: like.value(t)[1], theta) < 1e-3


def test_a_poor_fit_is_caught_and_a_good_one_is_not(made_up: tuple[np.ndarray, np.ndarray, np.ndarray]) -> None:
    """Section 8 of RULE.md: "all noise" is a real answer of this likelihood, and a poor one."""
    like = fast.Likelihood(*made_up)
    rng = np.random.default_rng(2)
    best = max((like.climb(s) for s in rng.uniform(np.log(0.05), np.log(20), (20, 5))), key=lambda f: f[0])
    poor = like.climb(np.log([1e-5, 1000.0, 1000.0, 1000.0, 1.0]))
    good = like.climb(best[1] + 0.05)
    assert best[0] - poor[0] > LIMIT
    assert best[0] - good[0] < LIMIT


def test_a_start_outside_the_bounds_is_brought_inside(made_up: tuple[np.ndarray, np.ndarray, np.ndarray]) -> None:
    like = fast.Likelihood(*made_up)
    theta = like.climb(np.full(5, 50.0))[1]
    assert (theta >= like.low).all()
    assert (theta <= like.high).all()


def rows(name: str) -> list[dict[str, str]]:
    """Return a table of the check."""
    with (Path("docs/checks/gp-starts") / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_the_verdicts_that_the_page_gives() -> None:
    """The same count passes with every search, half of the starts included."""
    got = {(r["search"], r["model"]): (r["passes_in"], r["weak_in"], r["beats_all"]) for r in rows("verdicts.csv")}
    assert len(got) == 8
    assert {v for (_, m), v in got.items() if m == "e"} == {("1", "1", "False")}
    assert {v for (_, m), v in got.items() if m == "e_lineal"} == {("0", "0", "False")}
    short = {(r["model"], r["set"]): (r["fits"], r["stopped_short"], r["not_sure"]) for r in rows("search.csv")}
    assert short["e", "without one department"] == short["e_lineal", "without one department"] == ("153", "19", "0")


def test_the_tables_hold_counts_and_full_data_gains_only() -> None:
    """RULE.md, amendment 1; one decimal, as in finding3."""
    names = [p.name for p in Path("docs/checks/gp-starts").glob("*.csv")]
    assert sorted(names) == ["challengers.csv", "search.csv", "verdicts.csv"]
    for name in names:
        for r in rows(name):
            assert not [
                k for k in r if re.search(r"dept|depart|without|lowest|highest|smallest|largest|above|below", k)
            ]
            assert all(
                re.fullmatch(r"-?\d+(\.\d)?|True|False|[A-Za-z][\w ]*|all 18 departments", v) for v in r.values()
            ), r
