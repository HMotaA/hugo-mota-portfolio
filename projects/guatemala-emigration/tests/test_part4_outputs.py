"""Acceptance tests for src/part4_outputs.py (brief B-039): the Part 4 final outputs runner."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit

from src import part4_data as p4
from src import part4_final as fn
from src import part4_folds as pf
from src import part4_outputs as po
from src import part4_tables as tb
from src.dataset import DEPT_CODES
from src.predict_base import INPUTS

ROOT = Path(__file__).resolve().parents[1]
DATA = [str(ROOT / "data/derived/dataset_dev.csv"), str(ROOT / "data/derived/geo_2002.csv"),
        str(ROOT / "config/themes.json")]


def _cells() -> pd.DataFrame:
    """Cells in 3 development departments (2 real municipalities each), years 2010 and 2018, plus a test copy."""
    data = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    rows = []
    for d in sorted(data["departamento"].unique())[:3]:
        for m in data.loc[data["departamento"] == d, "muni_2002"].head(2):
            for sex in (1, 2):
                for age in (15, 25):
                    for t in (2010, 2018):
                        for unlisted in (0, 1):
                            rows.append({"dep": d, "muni_2002": m, "sex": sex, "age_b": age, "t": t, "area": 1,
                                         "ident": 3, "size_b": "3-4", "kids_b": "0", "school": 2,
                                         "unlisted": unlisted, "py": 4000 + 1000 * sex, "ev": 20 * sex + age})
    return pd.DataFrame(rows)


def _setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, recal: list[str]) -> tuple[list[str], list]:
    """Write cells (with a test department 99) and a bake-off summary; fake the fits; return CLI args and calls."""
    cells = _cells()
    pd.concat([cells, cells[cells["dep"] == cells["dep"].max()].assign(dep=99)]).to_parquet(tmp_path / "c.parquet")
    monkeypatch.setitem(DEPT_CODES, "Prueba", 99)
    (tmp_path / "t.json").write_text(json.dumps({"test_departments": ["Prueba"]}), encoding="utf-8")
    (tmp_path / "g.json").write_text(json.dumps({"ganador": "boosting", "recalibrados": recal}), encoding="utf-8")
    calls: list = []
    used_workers.clear()

    def fake_fit(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
                 mlp_seed: int | None = None) -> np.ndarray:
        calls.append(("fit", name, len(tr), len(te), keys, workdir))
        return expit(-6 + 0.1 * te["sex"].to_numpy() + 0.01 * te["age_b"].to_numpy())

    def fake_map(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool, workdir: Path) -> tuple:
        calls.append(("map", name, len(frame), recalibrate))
        return (0.2, 0.9) if recalibrate else (0.0, 1.0)

    def fake_refits(name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str], ab: tuple,
                    workdir: Path, count: int = 200, workers: int = 1) -> np.ndarray:
        calls.append(("refits", name, len(frame), len(target), ab, workdir))
        used_workers.append(workers)
        return np.column_stack([np.full(len(target), 0.001 * (b + 1)) for b in range(10)])

    def fake_coef(frame: pd.DataFrame, keys: list[str], workdir: Path) -> tuple:
        calls.append(("coef", len(frame), keys))
        return pd.DataFrame({"termino": ["sex2"], "or": [1.5]}), {"convergio": True}

    monkeypatch.setattr(fn, "fit_full", fake_fit)
    monkeypatch.setattr(fn, "final_map", fake_map)
    monkeypatch.setattr(fn, "refits", fake_refits)
    monkeypatch.setattr(po, "coefficients", fake_coef)
    args = [str(tmp_path / "c.parquet"), *DATA, str(tmp_path / "t.json"), str(tmp_path / "g.json"),
            str(tmp_path / "w"), str(tmp_path / "out")]
    return args, calls


used_workers: list[int] = []


def test_main_workers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An optional 9th argument sets the refit workers (default 1); other argument counts are refused."""
    args, _ = _setup(tmp_path, monkeypatch, ["boosting"])
    po.main(args)
    po.main([*args, "4"])
    assert used_workers == [1, 4]
    for bad in (args[:-1], [*args, "2", "x"]):
        with pytest.raises(ValueError):
            po.main(bad)


def test_dev_frame(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Test departments dropped; collapsed on keys; inputs joined; unlisted households optionally dropped."""
    args, _ = _setup(tmp_path, monkeypatch, [])
    f = po.dev_frame(args[0], *DATA, args[4], p4.CORE, False)
    assert 99 not in set(f["dep"]) and len(f) == 3 * 2 * 2 * 2 * 2
    assert set(INPUTS) <= set(f.columns) and f["py"].sum() == _cells()["py"].sum()
    g = po.dev_frame(args[0], *DATA, args[4], p4.CORE, True)
    assert g["py"].sum() == _cells().query("unlisted == 0")["py"].sum()


def test_main_outputs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Final fit on all cells, map applied, refits, crossings 1-8, coefficients, summary; resume skips the fit."""
    args, calls = _setup(tmp_path, monkeypatch, ["boosting"])
    assert po.main(args) == 0
    work, out = tmp_path / "w", tmp_path / "out"
    n = 48
    assert calls[0] == ("map", "boosting", n, True)
    assert calls[1] == ("fit", "boosting", n, n, p4.CORE, work / "final")
    assert calls[2] == ("refits", "boosting", n, n, (0.2, 0.9), work / "refits")
    assert calls[3] == ("coef", n, p4.CORE)
    frame = po.dev_frame(args[0], *DATA, args[4], p4.CORE, False)
    p = pf.apply_map(expit(-6 + 0.1 * frame["sex"].to_numpy() + 0.01 * frame["age_b"].to_numpy()), (0.2, 0.9))
    assert np.allclose(np.load(work / "final_p.npy"), p)
    w = tb.window(frame)
    refits = np.column_stack([np.full(w.sum(), 0.001 * (b + 1)) for b in range(10)])
    for k in range(1, 9):
        got = pd.read_csv(out / f"cruce_{k}.csv")
        want = tb.table(frame[w], p[w], refits, *tb.CROSSINGS[k])
        assert list(got.columns) == list(want.columns) and len(got) == len(want)
        assert np.allclose(got["p_modelo"], want["p_modelo"], equal_nan=True)
        assert np.allclose(got["ic_sup"], want["ic_sup"], equal_nan=True)
        assert got["mostrado"].tolist() == want["mostrado"].tolist()
    assert pd.read_csv(out / "coeficientes.csv")["termino"].tolist() == ["sex2"]
    summary = json.loads(capsys.readouterr().out)
    assert json.loads((out / "resumen.json").read_text(encoding="utf-8")) == summary
    assert summary == {"ganador": "boosting", "recalibrado": True, "mapa": [0.2, 0.9], "refits": 10, "celdas": n,
                       "persona_anios_ventana": int(frame["py"][w].sum()),
                       "eventos_ventana": int(frame["ev"][w].sum()), "coef_convergio": True}
    calls.clear()
    po.main(args)
    assert [c[0] for c in calls] == ["map", "refits", "coef"]
    cells = pd.read_parquet(args[0])
    cells.loc[cells["dep"] != 99, "py"] += 1
    cells.to_parquet(args[0], index=False)
    with pytest.raises(ValueError, match="frame"):  # F24: a saved prediction from other cells is refused
        po.main(args)


def test_main_not_recalibrated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A winner that passed calibration keeps its raw predictions."""
    args, calls = _setup(tmp_path, monkeypatch, ["logistica"])
    po.main(args)
    frame = po.dev_frame(args[0], *DATA, args[4], p4.CORE, False)
    raw = expit(-6 + 0.1 * frame["sex"].to_numpy() + 0.01 * frame["age_b"].to_numpy())
    assert calls[0][3] is False and np.array_equal(np.load(tmp_path / "w/final_p.npy"), raw)


def test_coefficients(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Runs the R script through run_rscript with the keys; a non-converged fit stops the run."""
    seen = []

    def fake_run(cmd: list[str]) -> None:
        seen.append(cmd)
        Path(cmd[3]).write_text("termino,or\nsex2,1.5\n", encoding="utf-8")
        Path(cmd[4]).write_text(json.dumps({"convergio": len(seen) == 1, "filas": 3}), encoding="utf-8")

    monkeypatch.setattr(po, "run_rscript", fake_run)
    f = pd.DataFrame({"sex": [1, 2, 1], "py": [10, 10, 10], "ev": [1, 2, 3]})
    coef, info = po.coefficients(f, ["sex", "age_b"], tmp_path / "c")
    assert seen[0] == ["Rscript", str(po.COEF_SCRIPT), str(tmp_path / "c/tr.csv"), str(tmp_path / "c/coef.csv"),
                       str(tmp_path / "c/info.json"), "sex,age_b"]
    assert po.COEF_SCRIPT == ROOT / "src/part4_coef.R"
    assert pd.read_csv(tmp_path / "c/tr.csv").equals(f) and coef["or"].tolist() == [1.5] and info["filas"] == 3
    with pytest.raises(RuntimeError, match="did not converge"):
        po.coefficients(f, ["sex"], tmp_path / "c")


def test_crossings_window_and_override() -> None:
    """Only window cells; an override mask replaces the computed one per crossing."""
    cells = _cells().assign(**dict.fromkeys(INPUTS, 0.0))
    p = np.full(len(cells), 0.01)
    got = po.crossings(cells, p, None, [1, 7])
    assert got[7]["t"].tolist() == [2010] * 2 and "ic_inf" not in got[1].columns
    hide = {1: np.zeros(len(got[1]), bool), 7: np.ones(2, bool)}
    over = po.crossings(cells, p, None, [1, 7], show=hide)
    assert not over[1]["mostrado"].any() and over[1]["p_modelo"].isna().all() and over[7]["mostrado"].all()


def test_crossings_keep_each_refit_on_its_own_cell() -> None:
    """Catches refits cut to the window by position: with 2018 first, they would belong to other cells than p."""
    cells = _cells().sort_values("t", ascending=False, ignore_index=True)
    p = np.where(cells["sex"] == 1, 0.01, 0.03) + np.where(cells["t"] == 2018, 0.5, 0.0)
    got = po.crossings(cells, p, np.column_stack([p, p]), [7])[7]
    assert np.allclose(got["ic_inf"], got["p_modelo"])
    assert np.allclose(got["ic_sup"], got["p_modelo"])


def test_dev_frame_standardises_over_every_development_row(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Catches inputs fitted without one department. Compares yes or no only: the municipal inputs are real."""
    args, _ = _setup(tmp_path, monkeypatch, [])
    f = po.dev_frame(args[0], *DATA, args[4], p4.CORE, False)
    data = pd.read_csv(DATA[0])
    inputs = p4.municipal_inputs(data, pd.read_csv(DATA[1]), po.load_config(Path(DATA[2])),
                                 pd.Series(True, index=data.index))
    want = f[["muni_2002"]].merge(inputs, on="muni_2002")
    same = bool(np.allclose(f[INPUTS], want[INPUTS]))
    assert same
