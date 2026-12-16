"""Acceptance tests for src/household_types.py (brief B-023): LCA household types and the plan's rule for k."""

import numpy as np
import pandas as pd
import pytest

from src import gmm_types as gt
from src import household_types as ht
from src import lca


def test_constants() -> None:
    """Indicators, codes, levels and the 192-row pattern grid in lexicographic order."""
    assert ht.INDICATORS == ["area", "ident", "size_b", "kids_b", "old_b"]
    assert ht.LEVELS == [2, 4, 4, 3, 2]
    assert ht.CODES["size_b"] == ["1-2", "3-4", "5-6", "7+"] and ht.CODES["kids_b"] == ["0", "1-2", "3+"]
    assert ht.X.shape == (192, 5) and ht.X[0].tolist() == [0] * 5 and ht.X[1].tolist() == [0, 0, 0, 0, 1]
    assert (ht.MIN_HOUSEHOLDS, ht.N_SHARE) == (1000, 2000)


def test_pattern_index() -> None:
    """Rural, Ladino, 5-6, 3+ children, 1+ older adults is row 161."""
    df = pd.DataFrame({"area": [2, 1], "ident": [3, 1], "size_b": ["5-6", "1-2"], "kids_b": ["3+", "0"],
                       "old_b": ["1+", "0"]})
    idx = ht.pattern_index(df)
    assert idx.tolist() == [161, 0] and ht.X[161].tolist() == [1, 2, 2, 2, 1]


def _rows() -> pd.DataFrame:
    """Six rows that test each filter of pattern_counts."""
    base = {"area": 1, "ident": 1, "size_b": "1-2", "kids_b": "0", "old_b": "0"}
    rows = [
        {**base, "version": "2008", "dep": 1, "unlisted": 0, "hogares": 5},
        {**base, "version": "2008", "dep": 1, "unlisted": 1, "hogares": 7},
        {**base, "version": "2018", "dep": 1, "unlisted": 0, "hogares": 11},
        {**base, "version": "2008", "dep": 2, "unlisted": 0, "hogares": 13},
        {**base, "version": "2008", "dep": 1, "unlisted": 0, "hogares": 17, "size_b": "0"},
        {**base, "version": "2008", "dep": 3, "unlisted": 0, "hogares": 19, "old_b": "1+"},
    ]
    return pd.DataFrame(rows)


def test_pattern_counts() -> None:
    """Version, departments, size band '0' and the unlisted filter."""
    df = _rows()
    c = ht.pattern_counts(df, "2008", {1, 3}, False)
    assert c.shape == (192,) and c.dtype == float
    assert c[0] == 12 and c[1] == 19 and c.sum() == 31
    assert ht.pattern_counts(df, "2008", {1, 3}, True)[0] == 5
    assert ht.pattern_counts(df, "2018", {1, 2, 3}, False).sum() == 11


def test_stability_spy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each refit: child b of stream 4, a multinomial resample, N_INIT_BOOT starts on the same rng.

    All 192 patterns are reassigned; the result is the median of the household-weighted ARIs.
    """
    monkeypatch.setattr(gt, "N_BOOT", 3)
    counts = np.arange(192, dtype=float)
    labels = (np.arange(192) % 2).astype(int)
    calls = []

    def fake_fit(x: np.ndarray, boot: np.ndarray, levels: list[int], k: int, rng: np.random.Generator,
                 starts: int) -> dict:
        calls.append((boot.copy(), k, starts, rng.random()))
        return {"pi": np.full(2, 0.5), "theta": [np.full((2, n), 1 / n) for n in levels], "ll": 0.0}

    split96, split50 = (np.arange(192) >= 96).astype(int), (np.arange(192) >= 50).astype(int)
    flips = iter([split96, labels, split50])
    monkeypatch.setattr(lca, "fit", fake_fit)
    monkeypatch.setattr(lca, "posterior", lambda x, pi, theta: np.eye(2)[next(flips)])
    got = ht.stability(counts, 2, labels)
    for b, (boot, k, starts, nxt) in enumerate(calls):
        rng = np.random.default_rng(gt.child_seed(4, b, 3))
        assert np.array_equal(boot, rng.multinomial(int(counts.sum()), counts / counts.sum()))
        assert (k, starts) == (2, gt.N_INIT_BOOT) and nxt == rng.random()
    aris = [lca.weighted_ari(labels, f, counts.astype(int)) for f in (split96, labels, split50)]
    assert len(calls) == 3 and got == pytest.approx(np.median(aris)) and got not in (1.0, min(aris))


def test_select_spy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fits k = 1..9 (child k-1 of stream 3, N_INIT starts); BIC with n = households; ARI and smallest type for 2..8.

    The smallest type counts households by modal class; the plan's choose_k picks k.
    """
    counts = np.full(192, 10.0)
    seen = {}

    def fake_fit(x: np.ndarray, c: np.ndarray, levels: list[int], k: int, rng: np.random.Generator,
                 starts: int) -> dict:
        seen[k] = (starts, rng.random(), c.sum())
        return {"pi": np.full(k, 1 / k), "theta": [], "ll": -1000.0 * (10 - k)}

    def fake_post(x: np.ndarray, pi: np.ndarray, theta: list) -> np.ndarray:
        k = len(pi)
        lab = np.where(np.arange(192) < 150, 0, np.arange(192) % k)
        return np.eye(k)[lab]

    got_ari: dict = {}
    monkeypatch.setattr(lca, "fit", fake_fit)
    monkeypatch.setattr(lca, "posterior", fake_post)
    monkeypatch.setattr(ht, "stability", lambda c, k, labels: got_ari.setdefault(k, 0.9 if k >= 4 else 0.5))
    res = ht.select(counts)
    for k in gt.KS:
        rng = np.random.default_rng(gt.child_seed(3, k - 1, len(gt.KS)))
        assert seen[k] == (gt.N_INIT, rng.random(), 1920.0)
    rows = {r["k"]: r for r in res["choice"]["filas"]}
    assert rows[2]["bic"] == pytest.approx(lca.bic(-8000.0, 2, ht.LEVELS, 1920.0))
    lab4 = np.where(np.arange(192) < 150, 0, np.arange(192) % 4)
    assert rows[4]["tamano_min"] == int(np.bincount(lab4, weights=counts, minlength=4).min())
    assert sorted(got_ari) == gt.CANDIDATES
    assert rows[4]["pasa_ari"] and not rows[3]["pasa_ari"]
    assert res["choice"]["k"] == 2 and not res["choice"]["estable"]
    assert set(res["fits"]) == set(gt.KS)


def test_select_floor(monkeypatch: pytest.MonkeyPatch) -> None:
    """The size floor is MIN_HOUSEHOLDS: a smallest type of exactly 1,000 households passes, 999 does not."""
    captured = {}
    monkeypatch.setattr(lca, "fit", lambda x, c, levels, k, rng, starts: {"pi": np.full(k, 1 / k), "theta": [],
                                                                          "ll": 0.0})
    monkeypatch.setattr(lca, "posterior", lambda x, pi, theta: np.eye(len(pi))[np.arange(192) % len(pi)])
    monkeypatch.setattr(ht, "stability", lambda c, k, labels: 1.0)
    monkeypatch.setattr(gt, "choose_k", lambda bic, ari, sizes, floor: captured.setdefault("floor", floor) and {})
    ht.select(np.ones(192))
    assert captured["floor"] == 1000


def test_numbering() -> None:
    """Descending household-weighted urban share; an empty class last; a tie broken by the raw label."""
    labels = np.zeros(192, int)
    rural = ht.X[:, 0] == 1
    labels[rural] = 1
    labels[np.flatnonzero(rural)[:10]] = 0
    labels[:4] = 2
    counts = np.ones(192)
    num = ht.numbering(labels, counts, 4)
    assert num == {2: 1, 0: 2, 1: 3, 3: 4}
    tie = ht.numbering(np.arange(192) % 2, counts, 2)
    assert tie == {0: 1, 1: 2}


def test_shares() -> None:
    """Point shares, households, municipalities, and intervals from the stated seeds, groups in sorted order."""
    n8 = [100, 300, 50, 70, 90, 120, 40, 200]
    y8 = [10, 6, 5, 1, 9, 2, 8, 30]
    frame = pd.DataFrame({
        "corrida": ["a"] * 10 + ["b"] * 2, "tipo": [2] * 8 + [1, 1, 1, 1],
        "muestra": ["d"] * 9 + ["t", "d", "d"], "muni_2002": list(range(101, 109)) + [101, 201, 101, 102],
        "hogares": n8 + [50, 80, 40, 60], "any08": y8 + [5, 8, 4, 3],
        "upper": [y + 1 + i % 3 for i, y in enumerate(y8)] + [6, 9, 5, 4],
    })
    out = ht.shares(frame)
    assert out[["corrida", "tipo", "muestra"]].values.tolist() == [["a", 1, "d"], ["a", 1, "t"], ["a", 2, "d"],
                                                                   ["b", 1, "d"]]
    r = out.iloc[2]
    assert (r["municipios"], r["hogares"]) == (8, 970)
    assert r["cuota"] == pytest.approx(71 / 970) and r["cuota_sup"] == pytest.approx(86 / 970)
    g = frame.iloc[:8]
    rng = np.random.default_rng(gt.child_seed(5, 2, 4))
    lo, up = [], []
    for _ in range(ht.N_SHARE):
        idx = rng.integers(0, 8, 8)
        n = g["hogares"].to_numpy()[idx].sum()
        lo.append(g["any08"].to_numpy()[idx].sum() / n)
        up.append(g["upper"].to_numpy()[idx].sum() / n)
    assert [r["ic_inf"], r["ic_sup"]] == pytest.approx(np.quantile(lo, [0.025, 0.975]).tolist())
    assert [r["ic_sup_inf"], r["ic_sup_sup"]] == pytest.approx(np.quantile(up, [0.025, 0.975]).tolist())
    assert out.iloc[1]["ic_inf"] == out.iloc[1]["ic_sup"] == pytest.approx(0.1)
