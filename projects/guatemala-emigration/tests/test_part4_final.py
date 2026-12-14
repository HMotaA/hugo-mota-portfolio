"""Acceptance tests for src/part4_final.py (brief B-037): resamples, final fit, recalibration map, refits."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import part4_final as fn
from src import part4_folds as pf
from src import part4_ml as ml
from src.predict_base import INPUTS


def _frame() -> pd.DataFrame:
    """Three departments (codes 7, 3, 12, unsorted), two municipalities each, two cells per municipality."""
    rows = []
    for d in (7, 3, 12):
        for m in (1, 2):
            for sex in (1, 2):
                rows.append({"dep": d, "muni_2002": d * 100 + m, "sex": sex, "age_b": 20,
                             **dict.fromkeys(INPUTS, float(d + m)), "py": 1000 * d + 10 * m + sex,
                             "ev": d + m + sex})
    return pd.DataFrame(rows)


def test_draw() -> None:
    """Stream 4, child b of 200; integers over the departments."""
    want = np.random.default_rng(pf.seed6(4, 13, 200)).integers(0, 18, 18)
    assert fn.N_REFITS == 200 and np.array_equal(fn.draw(13, 18), want)


def test_resample_distinct_levels() -> None:
    """Sorted departments in draw order; a department drawn twice gets two dep and municipality levels."""
    got = fn.resample(_frame(), np.array([2, 0, 0]))
    assert got["dep"].tolist() == [0] * 4 + [1] * 4 + [2] * 4
    assert got["muni_2002"].tolist() == [120100, 120100, 120200, 120200, 30101, 30101, 30201, 30201,
                                         30102, 30102, 30202, 30202]
    assert got["py"].tolist()[:4] == [12011, 12012, 12021, 12022] and got["py"].tolist()[4] == 3011
    assert got.index.tolist() == list(range(12))


def test_fit_full_routes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a seed every model goes to pf.fit_predict; the MLP with a seed is one network with that seed."""
    calls = []

    def fake(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path) -> tuple:
        calls.append((name, len(tr), len(te), workdir))
        return np.full(len(te), 0.5), [np.zeros(len(te))]

    monkeypatch.setattr(pf, "fit_predict", fake)
    f = _frame()
    for name in ("logistica", "boosting", "mlp"):
        assert fn.fit_full(name, f, f.iloc[:3], ["sex"], tmp_path).tolist() == [0.5] * 3
    assert fn.fit_full("logistica", f, f.iloc[:2], ["sex"], tmp_path, 99).tolist() == [0.5] * 2
    assert [c[0] for c in calls] == ["logistica", "boosting", "mlp", "logistica"] and calls[0][1:] == (12, 3, tmp_path)
    seeds = []
    real = ml.fit_mlp

    def spy(x: np.ndarray, y: np.ndarray, w: np.ndarray, s: list[int]) -> list:
        seeds.append(s)
        return real(x, y, w, s)

    monkeypatch.setattr(ml, "fit_mlp", spy)
    with pytest.warns(Warning):
        p = fn.fit_full("mlp", f, f.iloc[:5], ["sex"], tmp_path, 1234)
    assert seeds == [[1234]] and p.shape == (5,) and len(calls) == 4


def test_final_map(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Identity unless recalibrated; otherwise the inner map with child 18 on all development cells."""
    seen = []

    def fake(name: str, tr: pd.DataFrame, keys: list[str], child: int, workdir: Path) -> tuple:
        seen.append((name, len(tr), child))
        return (0.3, 0.8)

    monkeypatch.setattr(pf, "inner_map", fake)
    assert fn.final_map("mlp", _frame(), ["sex"], False, tmp_path) == (0.0, 1.0) and seen == []
    assert fn.final_map("boosting", _frame(), ["sex"], True, tmp_path) == (0.3, 0.8)
    assert seen == [("boosting", 12, 18)]


def test_refits_seeds_map_and_resume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each refit fits its resample and predicts the target; map applied; stream-5 seeds for the MLP; resumable."""
    calls = []

    def fake(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
             mlp_seed: int | None = None) -> np.ndarray:
        calls.append((name, tr["py"].sum(), mlp_seed, workdir))
        return np.full(len(te), 0.01 * (len(calls)))

    monkeypatch.setattr(fn, "fit_full", fake)
    f = _frame()
    target = f.iloc[:4]
    got = fn.refits("mlp", f, target, ["sex"], (0.2, 1.1), tmp_path / "r", count=3)
    assert got.shape == (4, 3) and got.dtype == np.float32
    want = [fn.resample(f, fn.draw(b, 3))["py"].sum() for b in range(3)]
    assert [c[1] for c in calls] == want and [c[2] for c in calls] == [pf.seed6(5, b, 200) for b in range(3)]
    assert calls[0][3] == tmp_path / "r" / "tmp"
    assert got[:, 1] == pytest.approx(pf.apply_map(np.full(4, 0.02), (0.2, 1.1)), rel=1e-6)
    (tmp_path / "r/refit_001.npy").unlink()
    calls.clear()
    again = fn.refits("mlp", f, target, ["sex"], (0.2, 1.1), tmp_path / "r", count=3)
    assert len(calls) == 1 and np.array_equal(again[:, [0, 2]], got[:, [0, 2]])
    calls.clear()
    plain = fn.refits("boosting", f, target, ["sex"], (0.0, 1.0), tmp_path / "b", count=2)
    assert [c[2] for c in calls] == [None, None] and plain[:, 0].tolist() == pytest.approx([0.01] * 4)
