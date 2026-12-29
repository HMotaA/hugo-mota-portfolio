"""The entry points that no test ran before 2026-12-26: compare, part2 and spatial, with their fits replaced."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import compare as cp
from src import part2, spatial

DATA, GEO, THEMES = "data/derived/dataset_dev.csv", "data/derived/geo_2002.csv", "config/themes.json"
NEIGHBOURS = "data/derived/vecinos_2002.csv"
PUBLISHED = Path("reports/prediccion")


def published() -> pd.DataFrame:
    return pd.read_csv(PUBLISHED / "predicciones.csv")


def one_model(dept: int, model: str) -> pd.DataFrame:
    rows = published().query("departamento == @dept and modelo == @model")
    return rows[["pred", "lo", "hi"]].reset_index(drop=True)


def test_run_fold_gives_the_published_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    """Models (a) and (b) are really refitted; the slow ones return their published rows."""
    dept, calls = 19, []
    monkeypatch.setattr(cp, "model_c", lambda tr, te, script, nb: one_model(dept, "c"))
    monkeypatch.setattr(cp, "model_d", lambda tr, te: (one_model(dept, "d"), {"arboles": 1}))

    def model_e(tr: pd.DataFrame, te: pd.DataFrame, seed: int, linear: bool) -> tuple[pd.DataFrame, dict[str, int]]:
        calls.append((len(tr) + len(te), dept in set(tr["departamento"]), seed, linear))
        return one_model(dept, "e_lineal" if linear else "e"), {"semilla": seed}

    monkeypatch.setattr(cp, "model_e", model_e)
    rows, notes = cp.run_fold((DATA, GEO, THEMES, "none.R", NEIGHBOURS, dept, 7))
    want = published().query("departamento == @dept")
    key = ["modelo", "muni_2002"]
    got = rows.sort_values(key).reset_index(drop=True)
    want = want.sort_values(key).reset_index(drop=True)
    pd.testing.assert_frame_equal(got[want.columns], want, check_dtype=False, rtol=1e-6)
    assert notes == {"19": {"d": {"arboles": 1}, "e": {"semilla": 7}, "e_lineal": {"semilla": 7}}}
    assert calls == [(266, False, 7, False), (266, False, 7, True)]


def test_compare_main_joins_the_folds_and_scores_them(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """One job per department, each with its own seed; the files hold the scores of all the folds together.

    The published predictions hide some counts, so a made-up count fills them: the scores here are not the study's.
    """
    pred, jobs = published(), []
    pred["n"] = pred["n"].fillna(5000.0)
    pred["y"] = pred["y"].fillna(200.0)

    def fold(job: tuple[object, ...]) -> tuple[pd.DataFrame, dict[str, dict[str, int]]]:
        jobs.append(job)
        return pred[pred["departamento"] == job[5]], {str(job[5]): {"semilla": 1}}

    monkeypatch.setattr(cp, "ProcessPoolExecutor", ThreadPoolExecutor)
    monkeypatch.setattr(cp, "run_fold", fold)
    for name in cp.THREAD_VARS:
        monkeypatch.setenv(name, "1")
    assert cp.main([DATA, GEO, THEMES, "none.R", NEIGHBOURS, str(tmp_path)]) == 0
    assert sorted(j[5] for j in jobs) == sorted(pred["departamento"].unique())
    assert len({j[6] for j in jobs}) == len(jobs) == 18
    for i, job in enumerate(sorted(jobs, key=lambda j: j[5])):  # seed stream 3, one child per department in code order
        assert job[6] == np.random.SeedSequence(20261208, spawn_key=(3, i)).generate_state(1)[0]
    joined = pd.read_csv(tmp_path / "predicciones.csv")
    assert len(joined) == len(pred) == 266 * len(cp.MODELS)
    for name, want in (("puntajes", cp.scores(joined)), ("comparacion", cp.compare(joined, cp.pb.SEED))):
        pd.testing.assert_frame_equal(pd.read_csv(tmp_path / f"{name}.csv"), want)
    assert set(json.loads((tmp_path / "ajustes.json").read_text(encoding="utf-8"))) == {str(j[5]) for j in jobs}


def test_part2_main_drops_whole_departments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """One main fit on every row, then N_SUB refits without DROP departments; a term that flips is not stable."""
    sizes = []

    def fit(frame: pd.DataFrame, specs: list[tuple[str, list[str]]], script: Path, engine: str) -> pd.DataFrame:
        sizes.append((engine, len(frame), frame["departamento"].nunique()))
        sign = -1 if engine == "bam" else 1
        rows = [{"modelo": m, "termino": t, "estimado": 1.0, "ee": 0.1} for m, terms in specs for t in terms]
        out = pd.DataFrame(rows)
        out.loc[out["termino"] == "Education", "estimado"] = float(sign)
        return out.assign(ic_inf=out["estimado"] - 0.2, ic_sup=out["estimado"] + 0.2)

    monkeypatch.setattr(part2, "fit", fit)
    assert part2.main([DATA, GEO, THEMES, "none.R", str(tmp_path / "o.csv")]) == 0
    assert sizes[0] == ("gam", 266, 18)
    assert len(sizes) == part2.N_SUB + 1
    assert {(e, d) for e, _, d in sizes[1:]} == {("bam", 18 - part2.DROP)}
    out = pd.read_csv(tmp_path / "o.csv")
    assert len(out) == 16
    assert set(out.loc[~out["estable"], "termino"]) == {"Education"}


def test_spatial_main_reports_a_planted_pattern(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Residuals that follow distance to Mexico fire the test; shuffled ones do not."""
    modes = []

    def run(shuffle: bool) -> dict[str, float]:
        def run_r(  # noqa: PLR0913 - the signature it replaces
            script: Path, mode: str, frame: pd.DataFrame, neighbours: Path, terms: list[str], name: str = ""
        ) -> pd.DataFrame:
            modes.append((mode, name))
            if mode == "sens":
                return pd.DataFrame({"modelo": [name], "termino": [terms[0]]})
            z = frame["dist_frontera_mx_km"].to_numpy()
            z = np.random.default_rng(1).permutation(z) if shuffle else z
            return pd.DataFrame({"muni_2002": frame["muni_2002"], "re": z})

        monkeypatch.setattr(spatial, "run_r", run_r)
        assert spatial.main([DATA, GEO, THEMES, NEIGHBOURS, "none.R", str(tmp_path)]) == 0
        summary: dict[str, float] = json.loads((tmp_path / "moran.json").read_text(encoding="utf-8"))
        return summary

    monkeypatch.setenv("OMP_NUM_THREADS", "1")
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")
    planted = run(False)
    assert planted["dispara"] is True
    assert planted["moran_i"] > 0.8
    assert planted["municipios"] == 266
    assert modes[0] == ("re", "")
    assert sorted(m for m, _ in modes) == ["re"] + ["sens"] * 10
    assert len(pd.read_csv(tmp_path / "sensibilidad_espacial.csv")) == 10
    assert run(True)["dispara"] is False
