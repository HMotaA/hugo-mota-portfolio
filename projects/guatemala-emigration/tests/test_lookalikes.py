"""Acceptance tests for src/lookalikes.py (brief B-026): high-emigration types and expected look-alike counts."""

import numpy as np
import pandas as pd
import pytest

from src import gmm_types as gt
from src import household_types as ht
from src import lca
from src import lookalikes as la

BASE = {"ident": 3, "size_b": "3-4", "kids_b": "0", "old_b": "0", "school": 2, "unlisted": 0}


def _df() -> pd.DataFrame:
    """Development (1) and test (2) rows; version 2018 and size-0 rows that must be ignored."""
    rows = [
        {**BASE, "version": "2008", "muni_2002": 101, "dep": 1, "area": 1, "any08": 1, "upper": 1, "hogares": 10},
        {**BASE, "version": "2008", "muni_2002": 101, "dep": 1, "area": 1, "any08": 0, "upper": 0, "hogares": 60},
        {**BASE, "version": "2008", "muni_2002": 102, "dep": 1, "area": 2, "any08": 0, "upper": 1, "hogares": 30},
        {**BASE, "version": "2008", "muni_2002": 102, "dep": 1, "area": 2, "any08": 1, "upper": 1, "hogares": 5,
         "size_b": "0"},
        {**BASE, "version": "2018", "muni_2002": 102, "dep": 1, "area": 2, "any08": 1, "upper": 1, "hogares": 7},
        {**BASE, "version": "2008", "muni_2002": 201, "dep": 2, "area": 2, "any08": 1, "upper": 1, "hogares": 9},
        {**BASE, "version": "2008", "muni_2002": 201, "dep": 2, "area": 2, "any08": 0, "upper": 0, "hogares": 40,
         "ident": 1},
    ]
    return pd.DataFrame(rows)


def test_constant() -> None:
    """A municipality's look-alike count is shown from 50 households."""
    assert la.MIN_SHOWN == 50


def test_national() -> None:
    """Development 2008 households only: 10 of 100 with an emigrant, 30 of 100 rural."""
    got = la.national(_df(), {1})
    assert got == {"cuota": pytest.approx(0.10), "rural": pytest.approx(0.30)}


def test_high_types() -> None:
    """Main run, development rows only; strictly above the national share."""
    c = pd.DataFrame({"corrida": ["principal"] * 4 + ["sin_reconstruccion", "principal"],
                      "muestra": ["desarrollo"] * 5 + ["prueba"], "tipo": [1, 2, 3, 4, 1, 1],
                      "ic_inf": [0.03, 0.0383, 0.0384, 0.2, 0.9, 0.9]})
    assert la.high_types(c, 0.0383) == [3, 4]


def test_match_permutation_and_weights() -> None:
    """A relabelled refit maps back; the match follows household weights, not pattern counts."""
    assert la.match(np.array([0, 0, 1, 1]), np.array([1, 1, 0, 0]), np.ones(4), 2).tolist() == [1, 0]
    orig, new = np.array([0, 1, 0, 1]), np.array([0, 0, 1, 1])
    assert la.match(orig, new, np.array([10.0, 1, 1, 10]), 2).tolist() == [0, 1]
    assert la.match(orig, new, np.array([1.0, 10, 10, 1]), 2).tolist() == [1, 0]
    three = la.match(np.array([0, 1, 2, 2]), np.array([2, 0, 1, 1]), np.array([5.0, 5, 5, 5]), 3)
    assert three.tolist() == [1, 2, 0]


def test_refit_posteriors_spy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Same seeds, resamples and starts as household_types.stability; columns put back in original class order."""
    monkeypatch.setattr(gt, "N_BOOT", 2)
    counts = np.arange(1, 193, dtype=float)
    orig = (ht.X[:, 0] == 1).astype(int)
    seen = []

    def fake_fit(x: np.ndarray, boot: np.ndarray, levels: list[int], k: int, rng: np.random.Generator,
                 starts: int) -> dict:
        seen.append((boot.copy(), k, starts, rng.random()))
        return {"pi": np.array([0.5, 0.5]), "theta": [], "ll": 0.0}

    swapped = np.column_stack([orig, 1 - orig]).astype(float) * 0.8 + 0.1
    monkeypatch.setattr(lca, "fit", fake_fit)
    monkeypatch.setattr(lca, "posterior", lambda x, pi, theta: swapped)
    out = la.refit_posteriors(counts, 2, orig)
    for b, (boot, k, starts, nxt) in enumerate(seen):
        rng = np.random.default_rng(gt.child_seed(4, b, 2))
        assert np.array_equal(boot, rng.multinomial(int(counts.sum()), counts / counts.sum()))
        assert (k, starts, nxt) == (2, gt.N_INIT_BOOT, rng.random())
    assert len(out) == 2
    assert np.array_equal(out[0], swapped[:, ::-1]) and np.array_equal(out[0].argmax(axis=1), orig)


def test_expected() -> None:
    """Only 2008 households with upper == 0 count, weighted by their pattern's probability of each high type."""
    post = np.zeros((192, 3))
    post[:, 0], post[:, 1], post[:, 2] = 0.5, 0.3, 0.2
    maya_rural = ht.pattern_index(_df().iloc[[6]])[0]
    post[maya_rural] = [0.1, 0.1, 0.8]
    got = la.expected(_df(), post, [2, 3], ["muni_2002"])
    assert list(got.columns) == ["muni_2002", "tipo", "parecidos"]
    want = [[101, 2, 60 * 0.3], [101, 3, 60 * 0.2], [201, 2, 40 * 0.1], [201, 3, 40 * 0.8]]
    assert np.allclose(got.to_numpy(float), want)


def test_suppress_minimum() -> None:
    """Under the minimum hidden (exactly the minimum shown), then complementary cells."""
    t = pd.DataFrame({"a": [49.9, 400.0, 450.0], "b": [200.0, 500.0, 800.0], "c": [300.0, 600.0, 50.0]},
                     index=["x", "y", "z"])
    out = la.suppress(t, 50)
    hidden = {(r, c) for r in out.index for c in out.columns if pd.isna(out.loc[r, c])}
    assert hidden == {("x", "a"), ("x", "b"), ("y", "a"), ("y", "b")}
    assert out.loc["z", "c"] == 50.0
