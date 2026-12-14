"""Acceptance tests for src/part4_robust.py (brief B-040): extended model, run (b) and the sensitivity run."""

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit

from src import part4_data as p4
from src import part4_final as fn
from src import part4_folds as pf
from src import part4_outputs as po
from src import part4_robust as rb
from src import part4_tables as tb

ROOT = Path(__file__).resolve().parents[1]
DATA = [str(ROOT / "data/derived/dataset_dev.csv"), str(ROOT / "data/derived/geo_2002.csv"),
        str(ROOT / "config/themes.json")]


def _cells(shift: int) -> pd.DataFrame:
    """Cells in 3 development departments, 2010 and 2018, two schooling levels; events shifted by `shift`."""
    data = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    rows = []
    for d in sorted(data["departamento"].unique())[:3]:
        for m in data.loc[data["departamento"] == d, "muni_2002"].head(2):
            for sex in (1, 2):
                for t in (2010, 2018):
                    for school in (1, 3):
                        for unlisted in (0, 1):
                            rows.append({"dep": d, "muni_2002": m, "sex": sex, "age_b": 25, "t": t, "area": 1,
                                         "ident": 3, "size_b": "3-4", "kids_b": "0", "school": school,
                                         "unlisted": unlisted, "py": 3000 * sex + 100 * unlisted,
                                         "ev": 10 * sex + shift + unlisted})
    return pd.DataFrame(rows)


def _fake_fit(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
              mlp_seed: int | None = None) -> np.ndarray:
    """Deterministic stand-in: depends on the model, sex and the training events."""
    base = {"logistica": -5.0, "boosting": -5.5, "mlp": -6.0}[name]
    return expit(base + 0.2 * te["sex"].to_numpy() + 1e-4 * tr["ev"].sum())


def _setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, winner: str, recal: list[str]) -> tuple[list, list]:
    """Cells for run (a) and 20 imputations, a bake-off summary, run (a) crossings; fakes; return args and calls."""
    cdir = tmp_path / "cells"
    cdir.mkdir()
    _cells(0).to_parquet(cdir / "cells_a.parquet")
    for i in range(20):
        _cells(5 if i == 0 else 0).to_parquet(cdir / f"cells_b_{i:02d}.parquet")
    (tmp_path / "t.json").write_text(json.dumps({"test_departments": []}), encoding="utf-8")
    (tmp_path / "g.json").write_text(json.dumps({"ganador": winner, "recalibrados": recal}), encoding="utf-8")
    calls: list = []

    def fake_map(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool, workdir: Path) -> tuple:
        calls.append(("map", name, keys, recalibrate, int(frame["py"].sum()), workdir))
        return (0.1, 1.0) if recalibrate else (0.0, 1.0)

    def fit(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
            mlp_seed: int | None = None) -> np.ndarray:
        calls.append(("fit", name, keys, workdir))
        return _fake_fit(name, tr, te, keys, workdir)

    monkeypatch.setattr(fn, "final_map", fake_map)
    monkeypatch.setattr(fn, "fit_full", fit)
    adir = tmp_path / "a"
    adir.mkdir()
    frame = po.dev_frame(str(cdir / "cells_a.parquet"), *DATA, str(tmp_path / "t.json"), p4.CORE, False)
    for n, t in po.crossings(frame, np.full(len(frame), 0.01), None, list(range(1, 9))).items():
        t.to_csv(adir / f"cruce_{n}.csv", index=False)
    args = [str(cdir), *DATA, str(tmp_path / "t.json"), str(tmp_path / "g.json"), str(adir), str(tmp_path / "w"),
            str(tmp_path / "out")]
    return args, calls


def test_predict(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Map from final_map on this frame (under workdir/map), fit under workdir/fit, map applied unless identity."""
    _, calls = _setup(tmp_path, monkeypatch, "mlp", [])
    f = pd.DataFrame({"sex": [1, 2], "py": [10, 20], "ev": [1, 2]})
    raw = rb.predict("mlp", f, ["sex"], False, tmp_path / "x")
    assert np.array_equal(raw, _fake_fit("mlp", f, f, ["sex"], tmp_path))
    rec = rb.predict("mlp", f, ["sex"], True, tmp_path / "x")
    assert np.allclose(rec, pf.apply_map(raw, (0.1, 1.0)))
    assert calls[0] == ("map", "mlp", ["sex"], False, 30, tmp_path / "x/map")
    assert calls[1] == ("fit", "mlp", ["sex"], tmp_path / "x/fit")


def test_masked_and_combine() -> None:
    """Run (a)'s mask matched on keys as text; absent groups hidden; mean, min and max over imputations."""
    t = pd.DataFrame({"sex": [1, 1, 2], "kids_b": ["0", "3+", "0"], "p": [0.1, 0.2, 0.3], "mostrado": True})
    base = pd.DataFrame({"sex": [1, 1], "kids_b": [0, "3+"], "mostrado": [True, False]})
    got = rb.masked(t, base, ["sex", "kids_b"])
    assert got["mostrado"].tolist() == [True, False, False] and got["p"].tolist()[0] == 0.1
    assert got["p"].isna().tolist() == [False, True, True] and list(got.columns) == ["sex", "kids_b", "p", "mostrado"]
    a = pd.DataFrame({"sex": [2, 1], "tasa_observada": [0.1, 0.2], "p_modelo": [0.3, 0.4]})
    b = pd.DataFrame({"sex": [1, 2], "tasa_observada": [0.4, 0.3], "p_modelo": [0.6, 0.1]})
    c = rb.combine([a, b], ["sex"])
    assert c["sex"].tolist() == [1, 2] and c["tasa_observada_media"].tolist() == pytest.approx([0.3, 0.2])
    assert np.allclose(c[["p_modelo_media", "p_modelo_min", "p_modelo_max"]].to_numpy(),
                       [[0.5, 0.4, 0.6], [0.2, 0.1, 0.3]])


def test_extendido(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Logistic and the winner with schooling added; crossings 1, 2, 9; recalibration per model."""
    args, calls = _setup(tmp_path, monkeypatch, "boosting", ["boosting"])
    assert rb.main(["extendido", *args]) == 0
    out = tmp_path / "out"
    assert sorted(p.name for p in out.iterdir()) == sorted(
        f"extendido_{m}_cruce_{n}.csv" for m in ("logistica", "boosting") for n in (1, 2, 9))
    maps = [c for c in calls if c[0] == "map"]
    assert [(c[1], c[2], c[3]) for c in maps] == [("logistica", p4.EXTENDED, False), ("boosting", p4.EXTENDED, True)]
    assert maps[1][5] == tmp_path / "w/extendido/boosting/map"
    frame = po.dev_frame(str(tmp_path / "cells/cells_a.parquet"), *DATA, args[4], p4.EXTENDED, False)
    p = pf.apply_map(_fake_fit("boosting", frame, frame, p4.EXTENDED, tmp_path), (0.1, 1.0))
    want = po.crossings(frame, p, None, [9])[9]
    got = pd.read_csv(out / "extendido_boosting_cruce_9.csv")
    assert got["school"].tolist() == want["school"].tolist() == [1, 3, 1, 3]
    assert np.allclose(got["p_modelo"], want["p_modelo"], equal_nan=True)
    (tmp_path / "x").mkdir()
    args2, calls2 = _setup(tmp_path / "x", monkeypatch, "logistica", [])
    rb.main(["extendido", *args2])
    assert [c[1] for c in calls2 if c[0] == "map"] == ["logistica"]


def test_b_combined_masked_and_resumable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The winner on each imputation; crossings 1-8 combined; run (a)'s mask; saved predictions reused."""
    args, calls = _setup(tmp_path, monkeypatch, "mlp", ["mlp"])
    base = pd.read_csv(tmp_path / "a/cruce_2.csv")
    base.loc[0, "mostrado"] = False
    base.to_csv(tmp_path / "a/cruce_2.csv", index=False)
    assert rb.main(["b", *args]) == 0
    fits = [c for c in calls if c[0] == "fit"]
    assert len(fits) == 20 and fits[3][3] == tmp_path / "w/b/imp_03/fit"
    assert sorted(p.name for p in (tmp_path / "w/b").glob("p_*.npy")) == [f"p_{i:02d}.npy" for i in range(20)]
    tables = []
    for i in range(20):
        frame = po.dev_frame(str(tmp_path / f"cells/cells_b_{i:02d}.parquet"), *DATA, args[4], p4.CORE, False)
        p = pf.apply_map(_fake_fit("mlp", frame, frame, p4.CORE, tmp_path), (0.1, 1.0))
        tables.append(po.crossings(frame, p, None, [2])[2])
    obs = np.array([t.loc[1, "tasa_observada"] for t in tables])
    mod = np.array([t.loc[1, "p_modelo"] for t in tables])
    got = pd.read_csv(tmp_path / "out/b_cruce_2.csv")
    assert list(got.columns) == ["sex", "age_g", "area", "tasa_observada_media", "p_modelo_media", "p_modelo_min",
                                 "p_modelo_max", "mostrado"]
    assert got["mostrado"].tolist() == [False, True] and got.loc[0, "p_modelo_media"] != got.loc[0, "p_modelo_media"]
    assert got.loc[1, ["p_modelo_media", "p_modelo_min", "p_modelo_max", "tasa_observada_media"]].tolist() == (
        pytest.approx([mod.mean(), mod.min(), mod.max(), obs.mean()]))
    assert obs.mean() != pytest.approx(np.median(obs))
    assert got.loc[1, "p_modelo_min"] < got.loc[1, "p_modelo_max"]
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == sorted(f"b_cruce_{n}.csv" for n in range(1, 9))
    calls.clear()
    rb.main(["b", *args])
    assert [c for c in calls if c[0] == "fit"] == []


def test_sensibilidad_and_unknown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without unlisted households: crossings 1 and 2 on the smaller frame; an unknown mode stops."""
    args, calls = _setup(tmp_path, monkeypatch, "logistica", [])
    rb.main(["sensibilidad", *args])
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["sensibilidad_cruce_1.csv",
                                                                   "sensibilidad_cruce_2.csv"]
    assert calls[0][4] == int(_cells(0).query("unlisted == 0")["py"].sum())
    got = pd.read_csv(tmp_path / "out/sensibilidad_cruce_1.csv")
    assert got["persona_anios"].sum() == pytest.approx(_cells(0).query("unlisted == 0 and t == 2010")["py"].sum())
    with pytest.raises(ValueError, match="unknown mode"):
        rb.main(["otro", *args])
    assert rb.N_IMP == 20 and tb.CROSSINGS[9][1] == ["school"]


def test_b_parallel_matches_serial(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Run (b) with 3 workers writes the same files, byte for byte, as the serial run; one fit per imputation."""
    out = {}
    for w in ("1", "3"):
        (tmp_path / w).mkdir()
        args, calls = _setup(tmp_path / w, monkeypatch, "logistica", ["logistica"])
        for i in range(20):  # imputations differ in their cells and events, as real ones do
            c = _cells(0).iloc[i:].assign(ev=lambda d, i=i: d["ev"] + i)
            c.to_parquet(tmp_path / w / f"cells/cells_b_{i:02d}.parquet")
        fit = fn.fit_full

        def slow(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
                 mlp_seed: int | None = None, _fit=fit) -> np.ndarray:
            time.sleep(0.05 * (20 - int(workdir.parent.name[-2:])))
            return _fit(name, tr, te, keys, workdir)

        monkeypatch.setattr(fn, "fit_full", slow)
        assert rb.main(["b", *args, w]) == 0
        assert len([c for c in calls if c[0] == "fit"]) == 20
        out[w] = {p.name: p.read_bytes() for p in sorted((tmp_path / w / "out").iterdir())}
        out[w + "p"] = [np.load(tmp_path / w / f"w/b/p_{i:02d}.npy") for i in range(20)]
    assert out["1"] == out["3"] and len(out["1"]) == 8
    assert all(np.array_equal(a, b) for a, b in zip(out["1p"], out["3p"], strict=True))
    assert not list((tmp_path / "3/w/b").glob("*.part.npy"))


def test_b_workers_run_at_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """With 2 workers, two fits are in progress at the same time (a 2-party barrier would time out if serial)."""
    import threading
    args, _ = _setup(tmp_path, monkeypatch, "logistica", [])
    gate = threading.Barrier(2, timeout=10)
    seen: list[int] = []

    def fit(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
            mlp_seed: int | None = None) -> np.ndarray:
        i = int(workdir.parent.name[-2:])
        if i < 2:
            gate.wait()
        seen.append(i)
        return _fake_fit(name, tr, te, keys, workdir)

    monkeypatch.setattr(fn, "fit_full", fit)
    assert rb.main(["b", *args, "2"]) == 0
    assert sorted(seen) == list(range(20))


def test_b_part_files_and_failures(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A leftover part file is not taken as done; a failed fit leaves no finished file and stops the run."""
    args, calls = _setup(tmp_path, monkeypatch, "logistica", [])
    wb = tmp_path / "w/b"
    wb.mkdir(parents=True)
    np.save(wb / "p_04.part.npy", np.zeros(3))

    def fit(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
            mlp_seed: int | None = None) -> np.ndarray:
        if workdir.parent.name == "imp_07":
            raise RuntimeError("planted")
        return _fake_fit(name, tr, te, keys, workdir)

    monkeypatch.setattr(fn, "fit_full", fit)
    with pytest.raises(RuntimeError, match="planted"):
        rb.main(["b", *args, "3"])
    assert not (wb / "p_07.npy").exists() and not (wb / "p_07.part.npy").exists()
    monkeypatch.setattr(fn, "fit_full", lambda *a, **k: _fake_fit(*a[:5]))
    assert rb.main(["b", *args, "3"]) == 0
    assert np.load(wb / "p_04.npy").shape != (3,) and not list(wb.glob("*.part.npy"))


def test_workers_argument(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Workers is a whole number of at least 1; at most 11 arguments; the other modes accept it."""
    args, _ = _setup(tmp_path, monkeypatch, "logistica", [])
    for bad in ("0", "-2"):
        with pytest.raises(ValueError):
            rb.main(["b", *args, bad])
    with pytest.raises(ValueError):
        rb.main(["b", *args, "2", "x"])
    with pytest.raises(ValueError):
        rb.main(["b", *args[:-1]])
    assert rb.main(["sensibilidad", *args, "4"]) == 0


def test_fit_temp_files_removed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """B-046: every mode deletes each fit's temp folder (workdir .../fit) once it has predicted; results unchanged."""
    args, _ = _setup(tmp_path, monkeypatch, "boosting", ["boosting"])
    fit = fn.fit_full
    seen: list[Path] = []

    def writes(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
               mlp_seed: int | None = None, _fit=fit) -> np.ndarray:
        workdir.mkdir(parents=True, exist_ok=True)
        (workdir / "tr.csv").write_text("x", encoding="utf-8")
        seen.append(workdir)
        return _fit(name, tr, te, keys, workdir)

    monkeypatch.setattr(fn, "fit_full", writes)
    for mode, extra in (("b", ["3"]), ("extendido", []), ("sensibilidad", [])):
        assert rb.main([mode, *args, *extra]) == 0
    assert len(seen) == 23 and all(w.name == "fit" for w in seen)
    assert not list((tmp_path / "w").rglob("tr.csv")) and not any(w.exists() for w in seen)
    assert len(list((tmp_path / "w/b").glob("p_*.npy"))) == 20
    assert len(list((tmp_path / "out").glob("*.csv"))) == 8 + 6 + 2
