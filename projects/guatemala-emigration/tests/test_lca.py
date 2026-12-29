"""Acceptance tests for src/lca.py (brief B-022): latent class analysis by EM on answer-pattern counts."""

import itertools
import warnings

import numpy as np
import pytest
from sklearn.metrics import adjusted_rand_score

from src import lca

LEVELS = [2, 3, 4]
X = np.array(list(itertools.product(range(2), range(3), range(4))))
PI = np.array([0.3, 0.7])
THETA = [np.array([[0.9, 0.1], [0.2, 0.8]]),
         np.array([[0.7, 0.2, 0.1], [0.1, 0.1, 0.8]]),
         np.array([[0.6, 0.2, 0.1, 0.1], [0.05, 0.05, 0.3, 0.6]])]


def _probs(pi: np.ndarray, theta: list[np.ndarray]) -> np.ndarray:
    """Exact pattern probabilities of a latent class model, by brute force."""
    out = np.zeros(len(X))
    for c in range(len(pi)):
        out += pi[c] * np.prod([theta[j][c, X[:, j]] for j in range(len(theta))], axis=0)
    return out


def test_constants() -> None:
    """Floor, tolerance and iteration cap from the design note."""
    assert (lca.FLOOR, lca.TOL, lca.MAX_ITER) == (1e-10, 1e-8, 2000)


def test_start_draw_order() -> None:
    """Class sizes first, then one k x L Dirichlet(1) draw per indicator, in order."""
    pi, theta = lca.start(LEVELS, 3, np.random.default_rng(7))
    rng = np.random.default_rng(7)
    assert np.array_equal(pi, rng.dirichlet(np.ones(3)))
    for t, n in zip(theta, LEVELS, strict=True):
        assert np.array_equal(t, rng.dirichlet(np.ones(n), size=3))


def test_log_joint_by_hand() -> None:
    """Pattern (1, 2, 3): log 0.3 + log 0.1 + log 0.1 + log 0.1 for class 0."""
    lj = lca.log_joint(X, PI, THETA)
    assert lj.shape == (24, 2)
    row = X.tolist().index([1, 2, 3])
    assert lj[row, 0] == pytest.approx(np.log(0.3 * 0.1 * 0.1 * 0.1))
    assert lj[row, 1] == pytest.approx(np.log(0.7 * 0.8 * 0.8 * 0.6))


def test_posterior_and_bic() -> None:
    """Posterior is Bayes' rule; BIC counts (k - 1) + k * sum(L - 1) parameters."""
    post = lca.posterior(X, PI, THETA)
    row = X.tolist().index([0, 0, 0])
    a, b = 0.3 * 0.9 * 0.7 * 0.6, 0.7 * 0.2 * 0.1 * 0.05
    assert post[row] == pytest.approx([a / (a + b), b / (a + b)])
    assert np.allclose(post.sum(axis=1), 1)
    assert lca.bic(-100.0, 2, [2, 3], 50) == pytest.approx(200 + 7 * np.log(50))
    assert lca.bic(-100.0, 1, LEVELS, 50) == pytest.approx(200 + 6 * np.log(50))


def test_em_recovers_known_classes() -> None:
    """Exact expected counts of 100,000 households: EM finds the true classes, and the log-likelihood never falls."""
    counts = 100_000 * _probs(PI, THETA)
    res = lca.fit(X, counts, LEVELS, 2, np.random.default_rng(1), 20)
    order = np.argsort(res["pi"])
    assert res["pi"][order] == pytest.approx(PI, abs=1e-3)
    for t, true in zip(res["theta"], THETA, strict=True):
        assert t[order] == pytest.approx(true, abs=1e-3)
    assert res["ll"] == pytest.approx(counts @ np.log(_probs(PI, THETA)), rel=1e-7)
    path = np.array(res["path"])
    assert (np.diff(path) >= -1e-9 * np.abs(path[:-1])).all()


def test_em_stop_rule() -> None:
    """Stops at the first relative change below TOL; the change before it was not below TOL."""
    counts = 1_000 * _probs(PI, THETA)
    res = lca.em(X, counts, *lca.start(LEVELS, 2, np.random.default_rng(3)))
    p = res["path"]
    assert 2 < len(p) < lca.MAX_ITER and res["ll"] == p[-1]
    assert abs(p[-1] - p[-2]) < lca.TOL * abs(p[-2])
    assert abs(p[-2] - p[-3]) >= lca.TOL * abs(p[-3])


def test_em_max_iter(monkeypatch: pytest.MonkeyPatch) -> None:
    """MAX_ITER caps the evaluations of the log-likelihood."""
    monkeypatch.setattr(lca, "MAX_ITER", 5)
    counts = 1_000 * _probs(PI, THETA)
    res = lca.em(X, counts, *lca.start(LEVELS, 2, np.random.default_rng(3)))
    assert len(res["path"]) == 5


def test_floor_keeps_empty_levels_positive() -> None:
    """A level nobody chose gets probability FLOOR-sized, never 0, and rows still sum to 1."""
    counts = 1_000 * _probs(PI, THETA)
    counts[X[:, 2] == 3] = 0
    res = lca.fit(X, counts, LEVELS, 2, np.random.default_rng(5), 3)
    t = res["theta"][2]
    assert (t[:, 3] > 0).all() and (t[:, 3] < 1e-6).all()
    assert np.abs(t.sum(axis=1) - 1).max() < 1e-13 and abs(res["pi"].sum() - 1) < 1e-13
    assert np.isfinite(lca.log_joint(X, res["pi"], res["theta"])).all()


def test_fit_keeps_best_first_on_ties(monkeypatch: pytest.MonkeyPatch) -> None:
    """Best final log-likelihood wins; on a tie the earlier start is kept; one start drawn per run, in order."""
    lls = iter([1.0, 3.0, 3.0, 2.0])
    seen = []

    def fake_em(x: np.ndarray, counts: np.ndarray, pi: np.ndarray, theta: list) -> dict:
        seen.append(pi[0])
        return {"ll": next(lls), "pi": pi, "theta": theta, "path": [], "converged": True}

    monkeypatch.setattr(lca, "em", fake_em)
    res = lca.fit(X, np.ones(24), LEVELS, 2, np.random.default_rng(11), 4)
    rng = np.random.default_rng(11)
    firsts = [lca.start(LEVELS, 2, rng)[0][0] for _ in range(4)]
    assert seen == firsts
    assert res["pi"][0] == firsts[1]


def test_weighted_ari() -> None:
    """Equals sklearn's ARI on the expanded households; 1 for identical or single-cluster labels."""
    rng = np.random.default_rng(2)
    a, b, w = rng.integers(0, 3, 40), rng.integers(0, 4, 40), rng.integers(1, 30, 40)
    assert lca.weighted_ari(a, b, w) == pytest.approx(adjusted_rand_score(np.repeat(a, w), np.repeat(b, w)))
    assert lca.weighted_ari(a, (a + 1) % 3, w) == pytest.approx(1.0)
    assert lca.weighted_ari(np.zeros(5, int), np.zeros(5, int), np.arange(1, 6)) == 1.0
    assert lca.weighted_ari(np.array([0, 1]), np.array([0, 0]), np.array([3, 3])) == pytest.approx(
        adjusted_rand_score([0, 0, 0, 1, 1, 1], [0] * 6))


def test_fit_refuses_no_starts() -> None:
    """Zero starts is an error that names the argument, never a None passed on to the caller (B-116)."""
    with pytest.raises(ValueError, match="starts must be at least 1"):
        lca.fit(X, np.ones(len(X)), LEVELS, 2, np.random.default_rng(0), 0)


def test_a_run_that_hit_its_iteration_limit_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    """EM used to return whatever it had at MAX_ITER as if it had finished."""
    counts = np.round(1e6 * _probs(PI, THETA))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert lca.fit(X, counts, LEVELS, 2, np.random.default_rng(1), 2)["converged"] is True
    monkeypatch.setattr(lca, "MAX_ITER", 3)
    with pytest.warns(RuntimeWarning, match="LCA with 2 classes: the best of 2 EM runs stopped at 3 iterations"):
        assert lca.fit(X, counts, LEVELS, 2, np.random.default_rng(1), 2)["converged"] is False


def _slow() -> tuple[np.ndarray, np.ndarray, list[int]]:
    """Return patterns, counts and levels of overlapping classes, where EM climbs in many small steps."""
    levels = [2] * 6
    x = np.array(list(itertools.product(range(2), repeat=6)))
    rng = np.random.default_rng(3)
    pi = rng.dirichlet(np.full(3, 3.0))
    theta = [rng.dirichlet(np.full(2, 2.0), size=3) for _ in levels]
    p = np.exp(lca.log_joint(x, pi, theta)).sum(axis=1)
    return x, rng.multinomial(300_000, p).astype(float), levels


def test_a_stop_over_many_steps_climbs_on_where_one_step_stops() -> None:
    """The published rule stops when one step gains little; many such steps were left (docs/checks/fit-audit)."""
    x, counts, levels = _slow()
    begin = lca.start(levels, 3, np.random.default_rng(1))
    short = lca.em(x, counts, *begin)
    longer = lca.em(x, counts, *begin, lca.LONG_STOP)
    assert short["converged"]
    assert longer["converged"]
    assert longer["ll"] > short["ll"] + 1
    assert longer["path"][: len(short["path"])] == short["path"]  # the same climb, stopped later
    path, steps = longer["path"], lca.LONG_STOP.steps
    assert path[-1] - path[-1 - steps] < lca.LONG_STOP.gain <= path[-2] - path[-2 - steps]


def test_the_long_stop_is_an_option_with_its_own_limit() -> None:
    """Without it fit gives the published answer; with it, the limit that stops a run is the option's own."""
    rule = lca.LONG_STOP
    assert (rule.steps, rule.gain, rule.max_iter) == (200, 0.001, 20_000)
    x, counts, levels = _slow()
    usual = lca.fit(x, counts, levels, 3, np.random.default_rng(1), 1)
    assert usual["path"] == lca.em(x, counts, *lca.start(levels, 3, np.random.default_rng(1)))["path"]
    assert lca.fit(x, counts, levels, 3, np.random.default_rng(1), 1, lca.LONG_STOP)["ll"] > usual["ll"] + 1
    with pytest.warns(RuntimeWarning, match="the best of 1 EM runs stopped at 250 iterations"):
        cut = lca.fit(x, counts, levels, 3, np.random.default_rng(1), 1, lca.Stop(steps=200, gain=0.001, max_iter=250))
    assert len(cut["path"]) == 250


@pytest.mark.parametrize(
    ("steps", "gain", "max_iter", "problem"),
    [
        (0, 0.001, 100, "steps must be at least 1, got 0"),
        (-1, 0.001, 100, "steps must be at least 1, got -1"),
        (200, 0.0, 1000, "gain must be above 0, got 0.0"),
        (200, float("nan"), 1000, "gain must be above 0, got nan"),
        (200, 0.001, 200, "max_iter must be above steps, got 200 and 200"),
    ],
)
def test_a_stop_rule_that_cannot_judge_is_refused(steps: int, gain: float, max_iter: int, problem: str) -> None:
    """Zero steps compare a value with itself: the run stopped after one iteration and said it had converged."""
    with pytest.raises(ValueError, match=f"^{problem}$"):
        lca.Stop(steps=steps, gain=gain, max_iter=max_iter)
