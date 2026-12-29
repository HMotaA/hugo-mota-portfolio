"""Acceptance tests for src/spatial.py and src/spatial.R (brief B-011): Moran's I and the spatial sensitivity."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit

from src import spatial as sp

ROOT = Path(__file__).resolve().parents[1]
R_SCRIPT = ROOT / "src/spatial.R"


def test_constants() -> None:
    """Seed, permutations, the 100 km cap, workers."""
    assert (sp.SEED, sp.N_PERM, sp.CAP_KM, sp.WORKERS) == (20261208, 999, 100.0, 6)


def test_weights_cap_symmetry_rows() -> None:
    """Edges over the cap and to unknown ids are dropped; links are symmetric; rows sum to 1; isolated ids fail."""
    e = pd.DataFrame({"muni_a": [1, 2, 3, 1, 4], "muni_b": [2, 3, 1, 3, 9], "km": [10, 20, 30, 150, 5]})
    w = sp.weights(e, [1, 2, 3], 100.0)
    assert (w > 0).tolist() == [[False, True, True], [True, False, True], [True, True, False]]
    assert w.sum(axis=1) == pytest.approx([1, 1, 1])
    e2 = pd.DataFrame({"muni_a": [1, 1], "muni_b": [2, 3], "km": [10, 150]})
    w2 = sp.weights(e2, [1, 2], 100.0)
    assert w2.tolist() == [[0, 1], [1, 0]]
    with pytest.raises(ValueError):
        sp.weights(e2, [1, 2, 3], 100.0)


def test_moran_known_values() -> None:
    """A smooth pattern on a chain gives the hand-computed I; an alternating one gives a negative I."""
    e = pd.DataFrame({"muni_a": [1, 2, 3], "muni_b": [2, 3, 4], "km": [1, 1, 1]})
    w = sp.weights(e, [1, 2, 3, 4], 100.0)
    z = np.array([1.0, 2.0, 3.0, 4.0])
    c = z - 2.5
    expected = 4 / 4 * (c @ w @ c) / (c @ c)
    # by hand: c = (-1.5, -0.5, 0.5, 1.5); c.W.c = 0.75 + 0.25 + 0.25 + 0.75 = 2; c.c = 5; I = 2 / 5
    assert sp.moran(z, w) == pytest.approx(expected) and expected == pytest.approx(0.4)
    assert sp.moran(np.array([1.0, -1.0, 1.0, -1.0]), w) == pytest.approx(-1.0)


def test_moran_test_reproducible_and_bounded() -> None:
    """Permutation p is (1 + count) / (n + 1), at least 1/1000, the same for the same seed; noise is not flagged."""
    rng = np.random.default_rng(2)
    ids = list(range(60))
    e = pd.DataFrame({"muni_a": ids[:-1], "muni_b": ids[1:], "km": 10.0})
    w = sp.weights(e, ids, 100.0)
    smooth = np.sin(np.arange(60) / 5)
    i, p = sp.moran_test(smooth, w, 999, 20261208)
    assert i > 0.8 and p == pytest.approx(0.001)
    noise = rng.normal(size=60)
    a, b = sp.moran_test(noise, w, 999, 20261208), sp.moran_test(noise, w, 999, 20261208)
    assert a == b and b[1] > 0.05 and (b[1] * 1000) == pytest.approx(round(b[1] * 1000))
    assert b == pytest.approx(NOISE_TEST)


def _frame() -> pd.DataFrame:
    """48 municipalities on a line in 6 interleaved departments, a smooth spatial pattern and an x effect."""
    rng = np.random.default_rng(11)
    m = 48
    x = rng.normal(size=m)
    eta = -3.2 + 0.4 * x + 0.6 * np.sin(np.arange(m) / 5) + rng.normal(scale=0.3, size=m)
    n = rng.integers(2000, 20000, m)
    return pd.DataFrame({"muni_2002": np.arange(m) + 101, "departamento": np.tile(np.arange(1, 7), 8), "x": x,
                         "y": rng.binomial(n, expit(eta)), "n": n})


def _neighbours(path: Path) -> Path:
    """Next-two links on the line at 10 km, plus one 150 km link the cap must drop."""
    a = np.arange(101, 149)
    rows = [(i, i + 1, 10.0) for i in a[:-1]] + [(i, i + 2, 10.0) for i in a[:-2]] + [(101, 140, 150.0)]
    pd.DataFrame(rows, columns=["muni_a", "muni_b", "km"]).to_csv(path, index=False)
    return path


@pytest.mark.needs_r
def test_run_r_random_effects_are_spatial(tmp_path: Path) -> None:
    """Mode re: one effect per municipality, in id order; they carry the planted spatial pattern (Moran's I > 0.3)."""
    f = _frame()
    nb = _neighbours(tmp_path / "nb.csv")
    re = sp.run_r(R_SCRIPT, "re", f, nb, ["x"])
    assert list(re.columns) == ["muni_2002", "re"] and re["muni_2002"].tolist() == list(range(101, 149))
    w = sp.weights(pd.read_csv(nb), re["muni_2002"].tolist(), 100.0)
    assert sp.moran(re["re"].to_numpy(), w) > 0.3
    assert re["re"].round(6).tolist()[:4] == pytest.approx(RE_FIRST4, rel=1e-3)


@pytest.mark.needs_r
def test_run_r_sensitivity_pinned(tmp_path: Path) -> None:
    """Mode sens: the model with the spatial term returns its terms' estimate, SE and the spatial edf; pinned."""
    out = sp.run_r(R_SCRIPT, "sens", _frame(), _neighbours(tmp_path / "nb.csv"), ["x"], "M")
    assert list(out.columns) == ["modelo", "termino", "estimado", "ee", "edf_espacial"]
    assert out.iloc[0][["modelo", "termino"]].tolist() == ["M", "x"]
    assert out.iloc[0][["estimado", "ee", "edf_espacial"]].astype(float).tolist() == pytest.approx(SENS, rel=1e-3)


NOISE_TEST = (-0.074735, 0.699)
RE_FIRST4 = [-0.089926, -0.492672, 0.275998, 0.432438]
SENS = [0.489464, 0.059985, 15.831058]
