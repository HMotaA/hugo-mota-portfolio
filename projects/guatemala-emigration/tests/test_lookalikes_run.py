"""Acceptance tests for src/lookalikes_run.py (brief B-027): the step 3.6 run and its aggregate outputs."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import gmm_types as gt
from src import household_types as ht
from src import lca
from src import lookalikes as la
from src import lookalikes_run as run

# k = 2: raw class 0 mostly rural, raw class 1 mostly urban (so numbering must swap them); other answers uniform
FIT_SWAP = {"pi": np.array([0.5, 0.5]), "ll": 0.0,
            "theta": [np.array([[0.1, 0.9], [0.9, 0.1]])] + [np.full((2, n), 1 / n) for n in ht.LEVELS[1:]]}
BASE = {"ident": 3, "size_b": "3-4", "kids_b": "0", "old_b": "0", "school": 2, "unlisted": 0}
EDU = {101: 1.0, 102: -1.0, 103: 0.0, 201: 5.0}


def _df() -> pd.DataFrame:
    """Development department 1 (munis 101-103) and test department 2; a 2018 row and a size-0 row to ignore."""
    rows = [
        {**BASE, "version": "2008", "muni_2002": 101, "dep": 1, "area": 1, "any08": 1, "upper": 1, "hogares": 100},
        {**BASE, "version": "2008", "muni_2002": 101, "dep": 1, "area": 1, "any08": 0, "upper": 0, "hogares": 300},
        {**BASE, "version": "2008", "muni_2002": 102, "dep": 1, "area": 2, "any08": 1, "upper": 1, "hogares": 200},
        {**BASE, "version": "2008", "muni_2002": 102, "dep": 1, "area": 2, "any08": 0, "upper": 0, "hogares": 400},
        {**BASE, "version": "2008", "muni_2002": 102, "dep": 1, "area": 2, "any08": 0, "upper": 1, "hogares": 50,
         "unlisted": 1},
        {**BASE, "version": "2008", "muni_2002": 102, "dep": 1, "area": 2, "any08": 0, "upper": 0, "hogares": 70,
         "size_b": "0"},
        {**BASE, "version": "2008", "muni_2002": 103, "dep": 1, "area": 2, "any08": 0, "upper": 0, "hogares": 300},
        {**BASE, "version": "2008", "muni_2002": 201, "dep": 2, "area": 2, "any08": 0, "upper": 0, "hogares": 500},
        {**BASE, "version": "2018", "muni_2002": 101, "dep": 1, "area": 2, "any08": 0, "upper": 0, "hogares": 999},
    ]
    return pd.DataFrame(rows)


def test_type_posterior() -> None:
    """Columns follow the type numbering (urban type first), whatever the raw class order."""
    post = run.type_posterior(FIT_SWAP, np.ones(192), 2)
    urban = ht.X[:, 0] == 0
    assert np.allclose(post[urban, 0], 0.9) and np.allclose(post[~urban, 1], 0.9)
    assert np.allclose(post.sum(axis=1), 1.0)


def test_profile() -> None:
    """Development 2008 households (size '0', 2018 and test rows out); rural share; household-weighted Education."""
    types = np.where(ht.X[:, 0] == 0, 1, 2)
    p = run.profile(_df(), types, {1}, pd.Series(EDU))
    assert list(p.columns) == ["tipo", "hogares", "rural", "educacion_2002"]
    assert p["tipo"].tolist() == [1, 2] and p["hogares"].tolist() == [400, 950]
    assert p["rural"].tolist() == [0.0, 1.0]
    assert p["educacion_2002"].tolist() == pytest.approx([1.0, -650 / 950])


def test_label() -> None:
    """Only high types qualify, and only if rural share is above and Education below (strictly) the national."""
    prof = pd.DataFrame({"tipo": [1, 2, 3, 4], "hogares": [1, 1, 1, 1], "rural": [0.9, 0.9, 0.5, 0.9],
                         "educacion_2002": [-1.0, -1.0, -1.0, 0.0]})
    lab = run.label(prof, [2, 3, 4], 0.5, 0.0)
    assert lab["alta"].tolist() == [False, True, True, True]
    assert lab["califica"].tolist() == [False, True, False, False]
    assert "alta" not in prof.columns


def test_table() -> None:
    """Wide municipalities x [high types, total], zeros for missing, percentile intervals, then suppression."""
    point = pd.DataFrame({"muni_2002": [101, 102, 102, 103], "tipo": [2, 2, 3, 3],
                          "parecidos": [30.0, 360.0, 100.0, 270.0]})
    refits = [point.assign(parecidos=point["parecidos"] * f) for f in (0.8, 1.0, 1.2)]
    tab = run.table(point, refits, [2, 3], [101, 102, 103, 104])
    assert list(tab.columns) == ["muni_2002", "tipo", "parecidos", "ic_inf", "ic_sup"]
    assert tab[["muni_2002", "tipo"]].values.tolist() == [[m, t] for m in (101, 102, 103, 104)
                                                          for t in ("2", "3", "total")]
    got = tab.set_index(["muni_2002", "tipo"])
    assert got.loc[(102, "total"), "parecidos"] == 460.0
    assert got.loc[(102, "2"), "ic_inf"] == pytest.approx(np.percentile([288.0, 360.0, 432.0], 2.5))
    assert got.loc[(102, "2"), "ic_sup"] == pytest.approx(np.percentile([288.0, 360.0, 432.0], 97.5))
    wide = pd.DataFrame({"2": [30.0, 360.0, 0.0, 0.0], "3": [0.0, 100.0, 270.0, 0.0]}, index=[101, 102, 103, 104])
    shown = la.suppress(wide.assign(total=wide.sum(axis=1)), la.MIN_SHOWN).notna().stack()
    for (m, t), ok in shown.items():
        row = got.loc[(m, t)]
        assert row.notna().all() if ok else row.isna().all()
    assert got["parecidos"].notna().sum() == shown.sum()


def _files(tmp_path: Path, cuota_inf: list[float]) -> list[str]:
    """Write the inputs main reads; types summary says k = 2."""
    pat = tmp_path / "p.csv"
    _df().to_csv(pat, index=False)
    data = tmp_path / "d.csv"
    pd.DataFrame({"muni_2002": list(EDU)}).to_csv(data, index=False)
    tj = tmp_path / "t.json"
    tj.write_text(json.dumps({"test_departments": ["El Progreso"]}), encoding="utf-8")
    types = tmp_path / "types"
    types.mkdir()
    (types / "resumen.json").write_text(json.dumps({"k": 2}), encoding="utf-8")
    pd.DataFrame({"corrida": "principal", "muestra": "desarrollo", "tipo": [1, 2],
                  "ic_inf": cuota_inf}).to_csv(types / "cuotas.csv", index=False)
    return [str(pat), str(data), str(tmp_path / "themes.json"), str(tj), str(types), str(tmp_path / "out")]


def test_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Fit seeds, the refits' arguments, the type labels, the look-alike table and the summary."""
    calls: list = []

    def fake_fit(x: np.ndarray, counts: np.ndarray, levels: list[int], k: int, rng: np.random.Generator,
                 starts: int) -> dict:
        calls.append(("fit", counts.sum(), k, starts, rng.random()))
        return FIT_SWAP

    post = run.type_posterior(FIT_SWAP, np.ones(192), 2)
    refit = [post * 0 + np.where(ht.X[:, [0]] == 0, [1.0, 0.0], [1 - f, f]) for f in (0.8, 0.9, 1.0)]

    def fake_refits(counts: np.ndarray, k: int, orig: np.ndarray) -> list[np.ndarray]:
        calls.append(("refits", counts.sum(), k, orig.tolist()))
        return refit

    monkeypatch.setattr(lca, "fit", fake_fit)
    monkeypatch.setattr(la, "refit_posteriors", fake_refits)
    monkeypatch.setattr(run, "load_config", lambda path: {})
    monkeypatch.setattr(run, "build_indices", lambda data, config, rows: (
        pd.DataFrame({"muni_2002": list(EDU), "Education": list(EDU.values())}), {}))
    args = _files(tmp_path, [0.1, 0.3])
    assert run.main(args) == 0
    rng = np.random.default_rng(gt.child_seed(3, 1, len(gt.KS)))
    urban = (ht.X[:, 0] == 0)
    assert calls == [("fit", 1350.0, 2, gt.N_INIT, rng.random()), ("refits", 1350.0, 2, np.where(urban, 0, 1).tolist())]
    summary = json.loads(capsys.readouterr().out)
    out = Path(args[-1])
    assert json.loads((out / "resumen.json").read_text(encoding="utf-8")) == summary
    assert summary["k"] == 2 and summary["tipos_alta"] == [2] and summary["tipos_califican"] == [2]
    assert summary["cuota_nacional"] == pytest.approx(300 / 1350)
    assert summary["rural_nacional"] == pytest.approx(950 / 1350)
    assert summary["educacion_nacional"] == pytest.approx(-250 / 1350)
    assert summary["parecidos_total"] == pytest.approx(300 * 0.1 + 400 * 0.9 + 300 * 0.9)
    tot = [400 * f + 300 * f for f in (0.8, 0.9, 1.0)]
    assert summary["parecidos_total_ic"] == pytest.approx([np.percentile(tot, 2.5), np.percentile(tot, 97.5)])
    assert (summary["municipios"], summary["celdas_mostradas"], summary["celdas_ocultas"]) == (3, 2, 4)
    lab = pd.read_csv(out / "tipos_alta.csv")
    assert lab.columns.tolist() == ["tipo", "hogares", "rural", "educacion_2002", "alta", "califica"]
    assert lab["hogares"].tolist() == [400, 950] and lab["alta"].tolist() == [False, True]
    tab = pd.read_csv(out / "parecidos_municipio.csv", dtype={"tipo": str})
    shown = tab.dropna(subset=["parecidos"])
    assert shown[["muni_2002", "tipo"]].values.tolist() == [[102, "2"], [102, "total"]]
    assert shown["parecidos"].tolist() == pytest.approx([360.0, 360.0])
    assert shown["ic_inf"].tolist() == pytest.approx([np.percentile([320, 360, 400], 2.5)] * 2)


def test_main_no_high_type(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                           capsys: pytest.CaptureFixture[str]) -> None:
    """No type above the national share: no refits, an empty table, zero look-alikes, nothing qualifies."""
    monkeypatch.setattr(lca, "fit", lambda *a: FIT_SWAP)
    monkeypatch.setattr(la, "refit_posteriors", lambda *a: pytest.fail("refits run without a high type"))
    monkeypatch.setattr(run, "load_config", lambda path: {})
    monkeypatch.setattr(run, "build_indices", lambda data, config, rows: (
        pd.DataFrame({"muni_2002": list(EDU), "Education": list(EDU.values())}), {}))
    args = _files(tmp_path, [0.1, 0.2])
    assert run.main(args) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["tipos_alta"] == [] and summary["tipos_califican"] == []
    assert summary["parecidos_total"] == 0.0 and summary["parecidos_total_ic"] == [0.0, 0.0]
    assert pd.read_csv(Path(args[-1]) / "parecidos_municipio.csv").empty
