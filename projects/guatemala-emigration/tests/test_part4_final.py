"""Acceptance tests for src/part4_final.py (briefs B-037, B-044): resamples, final fit, the map, refits."""

import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit, logit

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


def _folds(folder: Path, n: int = 4) -> pd.DataFrame:
    """Write n fold files of held-out cells: events drawn from a known map of each model's column; returns all rows."""
    rng = np.random.default_rng(7)
    folder.mkdir(parents=True, exist_ok=True)
    parts = []
    for f in range(n):
        py = rng.integers(2000, 9000, 300).astype(float)
        cols = {m: expit(rng.normal(-6 + 0.3 * k, 1.0, 300)) for k, m in enumerate(("logistica", "boosting", "mlp"))}
        ev = rng.binomial(py.astype(int), expit(-0.5 + 0.8 * logit(cols["boosting"]))).astype(float)
        d = pd.DataFrame({"dep": f + 1, "py": py, "ev": ev, **cols, "fold": f})
        d.to_parquet(folder / f"fold_{f:02d}.parquet")
        parts.append(d)
    return pd.concat(parts, ignore_index=True)


def test_pooled_map(tmp_path: Path) -> None:
    """The binomial fit on every fold's held-out column: its score equations hold; close to the planted map."""
    d = _folds(tmp_path / "f")
    a, b = fn.pooled_map("boosting", tmp_path / "f")
    lp = logit(d["boosting"].to_numpy())
    resid = d["ev"].to_numpy() - d["py"].to_numpy() * expit(a + b * lp)
    assert abs(resid.sum()) < 1e-6 * d["ev"].sum() and abs((resid * lp).sum()) < 1e-6 * abs(d["ev"] * lp).sum()
    assert a == pytest.approx(-0.5, abs=0.25) and b == pytest.approx(0.8, abs=0.05)
    assert isinstance(a, float) and isinstance(b, float)
    (tmp_path / "f/fold_03.parquet").unlink()
    a3, _ = fn.pooled_map("boosting", tmp_path / "f")
    assert a3 != a
    with pytest.raises(FileNotFoundError):
        fn.pooled_map("boosting", tmp_path / "empty")


def test_final_map(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Amendment 1: identity unless recalibrated; otherwise the pooled map of FOLDS_DIR; no inner fit."""
    _folds(tmp_path / "f")
    monkeypatch.setattr(fn, "FOLDS_DIR", tmp_path / "f")
    monkeypatch.setattr(pf, "inner_map", lambda *a: pytest.fail("inner map used"))
    assert fn.FOLDS_DIR == tmp_path / "f"
    assert fn.final_map("mlp", _frame(), ["sex"], False, tmp_path) == (0.0, 1.0)
    assert fn.final_map("boosting", _frame(), ["sex"], True, tmp_path) == fn.pooled_map("boosting", tmp_path / "f")
    assert fn.final_map("mlp", _frame(), ["sex"], True, tmp_path) == fn.pooled_map("mlp", tmp_path / "f")
    assert fn.final_map("mlp", _frame(), ["sex"], True, tmp_path) != fn.pooled_map("boosting", tmp_path / "f")


def test_folds_dir_constant() -> None:
    """The bake-off's fold files."""
    assert fn.FOLDS_DIR == Path("sealed/part4/bakeoff")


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
    assert [c[3] for c in calls] == [tmp_path / "r" / "tmp" / f"{b:03d}" for b in range(3)]
    assert got[:, 1] == pytest.approx(pf.apply_map(np.full(4, 0.02), (0.2, 1.1)), rel=1e-6)
    (tmp_path / "r/refit_001.npy").unlink()
    calls.clear()
    again = fn.refits("mlp", f, target, ["sex"], (0.2, 1.1), tmp_path / "r", count=3)
    assert len(calls) == 1 and np.array_equal(again[:, [0, 2]], got[:, [0, 2]])
    calls.clear()
    plain = fn.refits("boosting", f, target, ["sex"], (0.0, 1.0), tmp_path / "b", count=2)
    assert [c[2] for c in calls] == [None, None] and plain[:, 0].tolist() == pytest.approx([0.01] * 4)


def test_refits_parallel_matches_serial(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """3 workers give the same columns as 1, in refit order; two refits run at once; part files never kept."""
    gate = threading.Barrier(2, timeout=10)

    def fake(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
             mlp_seed: int | None = None) -> np.ndarray:
        b = int(workdir.name)
        if b < 2 and workdir.parents[1].name == "par":
            gate.wait()
        return np.full(len(te), 1e-4 * (1 + b) + 1e-6 * tr["py"].sum() / 1e4)

    monkeypatch.setattr(fn, "fit_full", fake)
    f = _frame()
    one = fn.refits("logistica", f, f, ["sex"], (0.1, 0.9), tmp_path / "ser", count=6)
    many = fn.refits("logistica", f, f, ["sex"], (0.1, 0.9), tmp_path / "par", count=6, workers=3)
    assert np.array_equal(one, many) and len(set(one[0].tolist())) == 6
    assert not list((tmp_path / "par").glob("*.part.npy"))
    for bad in (0, -1):
        with pytest.raises(ValueError):
            fn.refits("logistica", f, f, ["sex"], (0.0, 1.0), tmp_path / "x", count=2, workers=bad)


def test_refit_part_file_and_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A leftover part file is not a finished refit; a failing fit leaves no file and stops the run."""
    (tmp_path / "r").mkdir()
    np.save(tmp_path / "r/refit_001.part.npy", np.zeros(2, np.float32))

    def fake(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
             mlp_seed: int | None = None) -> np.ndarray:
        if workdir.name == "002":
            raise RuntimeError("planted")
        return np.full(len(te), 0.01)

    monkeypatch.setattr(fn, "fit_full", fake)
    f = _frame()
    with pytest.raises(RuntimeError, match="planted"):
        fn.refits("logistica", f, f, ["sex"], (0.0, 1.0), tmp_path / "r", count=4, workers=2)
    assert not (tmp_path / "r/refit_002.npy").exists() and not (tmp_path / "r/refit_002.part.npy").exists()
    monkeypatch.setattr(fn, "fit_full", lambda *a, **k: np.full(len(a[2]), 0.01))
    got = fn.refits("logistica", f, f, ["sex"], (0.0, 1.0), tmp_path / "r", count=4, workers=2)
    assert got.shape == (12, 4) and np.load(tmp_path / "r/refit_001.npy").shape == (12,)
    assert not list((tmp_path / "r").glob("*.part.npy"))


def test_refit_removes_its_temp_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """B-046: a finished refit deletes only its own workdir/tmp/{b:03d}; a failed one keeps it; results stay."""
    gate = threading.Barrier(2, timeout=10)

    def fake(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
             mlp_seed: int | None = None) -> np.ndarray:
        workdir.mkdir(parents=True, exist_ok=True)
        tr.to_csv(workdir / "tr.csv", index=False)
        if workdir.name in ("000", "001"):
            gate.wait()
        if workdir.name == "001":  # refit 000 finishes first; refit 001 still needs its files
            time.sleep(0.5)
            if not (workdir / "tr.csv").exists():
                raise RuntimeError("another refit deleted my temp files")
        if workdir.name == "003":
            raise RuntimeError("planted")
        return np.full(len(te), 0.01)

    monkeypatch.setattr(fn, "fit_full", fake)
    f = _frame()
    got = fn.refits("logistica", f, f, ["sex"], (0.0, 1.0), tmp_path / "r", count=3, workers=2)
    assert got.shape == (12, 3)
    assert [(tmp_path / "r" / f"refit_{b:03d}.npy").exists() for b in range(3)] == [True] * 3
    assert not list((tmp_path / "r").rglob("tr.csv"))
    with pytest.raises(RuntimeError, match="planted"):
        fn.refits("logistica", f, f, ["sex"], (0.0, 1.0), tmp_path / "r", count=4)
    assert (tmp_path / "r/tmp/003/tr.csv").exists() and not (tmp_path / "r/refit_003.npy").exists()
