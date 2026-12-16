"""Acceptance tests for src/part4_locked.py (brief B-041): the locked departments, opened once."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit

from src import part4_data as p4
from src import part4_final as fn
from src import part4_folds as pf
from src import part4_locked as lk
from src import part4_outputs as po
from src import part4_score as sc
from src.dataset import DEPT_CODES
from src.predict_base import INPUTS
from src.themes import load_config

ROOT = Path(__file__).resolve().parents[1]
DEV, GEO, CFG = (str(ROOT / p) for p in ("data/derived/dataset_dev.csv", "data/derived/geo_2002.csv",
                                         "config/themes.json"))


def _setup(tmp_path: Path) -> tuple[pd.DataFrame, int, Path]:
    """Cells in 4 real development departments; the 4th plays the locked one (named in the test JSON)."""
    data = pd.read_csv(DEV)
    deps = sorted(data["departamento"].unique())[:4]
    rows = []
    for d in deps:
        for m in data.loc[data["departamento"] == d, "muni_2002"].head(2):
            for sex in (1, 2):
                for t in (2010, 2018):
                    rows.append({"dep": d, "muni_2002": m, "sex": sex, "age_b": 25, "t": t, "area": 1, "ident": 3,
                                 "size_b": "3-4", "kids_b": "0", "school": 2, "unlisted": 0, "py": 5000 * sex,
                                 "ev": 15 * sex + d})
    cells = pd.DataFrame(rows)
    cells.to_parquet(tmp_path / "c.parquet")
    name = {v: k for k, v in DEPT_CODES.items()}[deps[3]]
    (tmp_path / "t.json").write_text(json.dumps({"test_departments": [name]}), encoding="utf-8")
    return cells, int(deps[3]), tmp_path / "t.json"


def test_locked_frame(tmp_path: Path) -> None:
    """Only the locked department's cells; inputs from the PCA and z-scores fitted on the other rows."""
    cells, locked, tj = _setup(tmp_path)
    got = lk.locked_frame(str(tmp_path / "c.parquet"), DEV, GEO, CFG, str(tj), p4.CORE)
    assert set(got["dep"]) == {locked} and got["py"].sum() == cells.query("dep == @locked")["py"].sum()
    data = pd.read_csv(DEV)
    want = p4.municipal_inputs(data, pd.read_csv(GEO), load_config(Path(CFG)), data["departamento"] != locked)
    pooled = p4.municipal_inputs(data, pd.read_csv(GEO), load_config(Path(CFG)), pd.Series(True, index=data.index))
    m = got["muni_2002"].iloc[0]
    assert np.allclose(got.loc[got["muni_2002"] == m, INPUTS].iloc[0], want.set_index("muni_2002").loc[m, INPUTS])
    assert not np.allclose(want.set_index("muni_2002").loc[m, INPUTS], pooled.set_index("muni_2002").loc[m, INPUTS])


def test_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Winner fitted on development cells predicts the locked ones; map; scores; crossing 1; opened once."""
    cells, locked, tj = _setup(tmp_path)
    (tmp_path / "g.json").write_text(json.dumps({"ganador": "mlp", "recalibrados": ["mlp"]}), encoding="utf-8")
    calls = []

    def fake_map(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool, workdir: Path) -> tuple:
        calls.append(("map", name, sorted(frame["dep"].unique()), recalibrate, workdir))
        return (0.1, 0.9)

    def fake_fit(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], workdir: Path,
                 mlp_seed: int | None = None) -> np.ndarray:
        calls.append(("fit", name, sorted(tr["dep"].unique()), sorted(te["dep"].unique()), keys, workdir))
        return expit(-5 + 0.3 * te["sex"].to_numpy())

    monkeypatch.setattr(fn, "final_map", fake_map)
    monkeypatch.setattr(fn, "fit_full", fake_fit)
    args = [str(tmp_path / "c.parquet"), DEV, DEV, GEO, CFG, str(tj), str(tmp_path / "g.json"), str(tmp_path / "w"),
            str(tmp_path / "out")]
    assert lk.main(args) == 0
    devs = sorted(d for d in cells["dep"].unique() if d != locked)
    assert calls == [("map", "mlp", devs, True, tmp_path / "w/map"),
                     ("fit", "mlp", devs, [locked], p4.CORE, tmp_path / "w/fit")]
    frame = lk.locked_frame(args[0], DEV, GEO, CFG, str(tj), p4.CORE)
    p = pf.apply_map(expit(-5 + 0.3 * frame["sex"].to_numpy()), (0.1, 0.9))
    summary = json.loads(capsys.readouterr().out)
    assert json.loads((tmp_path / "out/bloqueados.json").read_text(encoding="utf-8")) == summary
    py, ev = frame["py"].to_numpy(float), frame["ev"].to_numpy(float)
    assert summary == {"modelo": "mlp", "departamentos": [locked], "celdas": len(frame), "persona_anios": int(py.sum()),
                       "eventos": int(ev.sum()), **sc.scores(p, py, ev)}
    got = pd.read_csv(tmp_path / "out/bloqueados_cruce_1.csv")
    want = po.crossings(frame, p, None, [1])[1]
    assert np.allclose(got["p_modelo"], want["p_modelo"], equal_nan=True) and len(got) == 2
    assert got["persona_anios"].tolist() == [10000.0, 20000.0]
    with pytest.raises(RuntimeError, match="already opened"):
        lk.main(args)


def test_main_not_recalibrated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Identity map: raw predictions are scored."""
    _, _, tj = _setup(tmp_path)
    (tmp_path / "g.json").write_text(json.dumps({"ganador": "logistica", "recalibrados": []}), encoding="utf-8")
    flags = []
    monkeypatch.setattr(fn, "final_map", lambda n, f, k, r, w: flags.append(r) or (0.0, 1.0))
    monkeypatch.setattr(fn, "fit_full", lambda n, tr, te, k, w, s=None: 0.002 * te["sex"].to_numpy())
    args = [str(tmp_path / "c.parquet"), DEV, DEV, GEO, CFG, str(tj), str(tmp_path / "g.json"), str(tmp_path / "w"),
            str(tmp_path / "out")]
    lk.main(args)
    summary = json.loads((tmp_path / "out/bloqueados.json").read_text(encoding="utf-8"))
    frame = lk.locked_frame(args[0], DEV, GEO, CFG, str(tj), p4.CORE)
    assert flags == [False]
    want = sc.scores(0.002 * frame["sex"].to_numpy(), frame["py"].to_numpy(float), frame["ev"].to_numpy(float))
    assert summary["log_loss"] == pytest.approx(want["log_loss"]) and summary["pendiente"] == pytest.approx(
        want["pendiente"])
