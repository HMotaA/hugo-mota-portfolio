"""Acceptance tests for src/seed_check.py (brief B-017): the seed sensitivity of docs/rule-seeds.md."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import compare
from src import gmm_types as gt
from src import predict_base as pb
from src import seed_check as sc

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "data/derived/dataset_dev.csv"
GEO = ROOT / "data/derived/geo_2002.csv"
THEMES = ROOT / "config/themes.json"


def test_constants() -> None:
    """Streams, replicates, k values and workers of docs/rule-seeds.md."""
    assert (sc.GP_STREAM, sc.REPLICATES, sc.ARI_STREAMS, sc.ARI_KS, sc.WORKERS) == (6, 3, (6, 7, 8), (2, 3), 9)


def test_gp_seed() -> None:
    """Stream 6 of SeedSequence(20261208), spawned per replicate, then per fold; all distinct; new seeds."""
    want = int(np.random.SeedSequence(20261208).spawn(7)[6].spawn(3)[2].spawn(18)[5].generate_state(1)[0])
    assert sc.gp_seed(2, 5, 18) == want
    seeds = {sc.gp_seed(r, i, 18) for r in range(3) for i in range(18)}
    old = {int(s.generate_state(1)[0]) for s in np.random.SeedSequence(pb.SEED).spawn(4)[3].spawn(18)}
    assert len(seeds) == 54 and not seeds & old


def test_ari_seed() -> None:
    """Stream 1 reproduces gt.child_seed (the original refits); streams 6-8 are new and distinct."""
    assert [sc.ari_seed(1, b) for b in range(5)] == [gt.child_seed(1, b, gt.N_BOOT) for b in range(5)]
    new = [sc.ari_seed(s, b) for s in (6, 7, 8) for b in range(gt.N_BOOT)]
    old = {gt.child_seed(s, b, gt.N_BOOT) for s in range(6) for b in range(gt.N_BOOT)}
    assert len(set(new)) == 3 * gt.N_BOOT and not set(new) & old


def _pred(rng: np.random.Generator, n: int) -> pd.DataFrame:
    """Build predictions shaped like real ones: skewed shares, unequal household counts, intervals of varied width."""
    obs_p = rng.beta(1.2, 20, n)
    nn = rng.integers(300, 60000, n)
    y = rng.binomial(nn, obs_p)
    pred = np.clip(obs_p * rng.lognormal(0, 0.4, n), 1e-3, 0.5)
    w = rng.uniform(0.2, 1.5, n)
    hi = np.minimum(pred * np.exp(w), 0.99)
    return pd.DataFrame({"y": y, "n": nn, "pred": pred, "lo": pred * np.exp(-w), "hi": hi})


def test_score_matches_compare() -> None:
    """The score of one model's rows equals src/compare.py's scores for that model."""
    rng = np.random.default_rng(7)
    frames = [_pred(rng, 60).assign(modelo=m) for m in compare.MODELS]
    ref = compare.scores(pd.concat(frames, ignore_index=True)).set_index("modelo")
    for m, f in zip(compare.MODELS, frames, strict=True):
        got = sc.score(f)
        assert list(got) == ["mae_municipio", "mae_hogar", "pendiente", "cobertura_90", "calibrado"]
        for key, value in got.items():
            assert value == pytest.approx(ref.loc[m, key]) if key != "calibrado" else value == ref.loc[m, key]


@pytest.mark.parametrize("column", ["y", "n", "pred", "lo", "hi"])
def test_score_refuses_a_missing_value(column: str) -> None:
    """As compare.scores: a blank count would be counted as outside its interval and left out of the error."""
    p = _pred(np.random.default_rng(7), 60).astype({"y": float, "n": float})
    p.loc[0, column] = np.nan
    with pytest.raises(ValueError, match="run it on the complete predictions"):
        sc.score(p)


def test_score_boundaries() -> None:
    """Coverage counts an outcome equal to a bound; 39 of 40 covered (0.975) is not calibrated."""
    n = np.full(40, 1000)
    y = np.arange(10, 50)
    obs = y / n
    p = pd.DataFrame({"y": y, "n": n, "pred": obs, "lo": obs, "hi": obs + 0.01})
    p.loc[0, "lo"] = obs[0] + 0.001
    got = sc.score(p)
    assert got["cobertura_90"] == pytest.approx(0.975)
    assert got["pendiente"] == pytest.approx(1.0, abs=0.05) and got["calibrado"] is False
    p.loc[0, "lo"] = obs[0]
    assert sc.score(p)["cobertura_90"] == 1.0


def test_score_slope_bound() -> None:
    """A calibration slope of 1.25 with 90% coverage is not calibrated; 1.15 is."""
    from scipy.special import expit

    n = np.full(40, 1000)
    y = np.arange(10, 50)
    el = pb.emp_logit(y, n)
    for slope, want in ((1.25, False), (1.15, True)):
        pred = expit(el / slope)
        p = pd.DataFrame({"y": y, "n": n, "pred": pred, "lo": 0.0, "hi": 1.0})
        p.loc[:3, "hi"] = 0.0
        got = sc.score(p)
        assert got["pendiente"] == pytest.approx(slope) and got["cobertura_90"] == pytest.approx(0.9)
        assert got["calibrado"] is want


def test_stability_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stream 1 equals gt.stability; stream 6 refits with ari_seed seeds and N_INIT_BOOT starts."""
    monkeypatch.setattr(gt, "N_BOOT", 6)
    rng = np.random.default_rng(3)
    x = np.vstack([rng.normal(0, 1, (25, 3)), rng.normal(1.2, 0.7, (20, 3)), rng.normal(-1.5, 1.4, (15, 3))])
    labels = gt.fit_gmm(x, 3, 11, 4).predict(x)
    assert sc.stability_stream(x, 3, labels, 1) == pytest.approx(gt.stability(x, 3, labels))
    calls: list = []
    real = gt.fit_gmm

    def spy(xx: np.ndarray, k: int, seed: int, n_init: int):
        calls.append((len(xx), k, seed, n_init))
        return real(xx, k, seed, n_init)

    monkeypatch.setattr(gt, "fit_gmm", spy)
    value = sc.stability_stream(x, 3, labels, 6)
    assert calls == [(60, 3, sc.ari_seed(6, b), gt.N_INIT_BOOT) for b in range(6)]
    assert 0 <= value <= 1


def _fake_e(calls: list):
    """Build a fast stand-in for model_e that records its calls and returns a seed-dependent interval frame."""
    def fake(tr: pd.DataFrame, te: pd.DataFrame, seed: int, linear: bool):
        calls.append((len(tr), len(te), seed, linear))
        rng = np.random.default_rng(seed + int(linear))
        p = np.clip(te["y"].to_numpy() / te["n"].to_numpy() * rng.lognormal(0, 0.3, len(te)), 1e-3, 0.5)
        return pd.DataFrame({"pred": p, "lo": p * 0.6, "hi": p * 1.6}), {}
    return fake


def test_gp_fold(monkeypatch: pytest.MonkeyPatch) -> None:
    """One fold: model_e without, then with, the linear earlier mean; long rows labelled e and e_lineal."""
    calls: list = []
    monkeypatch.setattr(sc, "model_e", _fake_e(calls))
    out = sc.gp_fold((str(DEV), str(GEO), str(THEMES), 13, 2, 999))
    held = int((pd.read_csv(DEV)["departamento"] == 13).sum())
    assert calls == [(266 - held, held, 999, False), (266 - held, held, 999, True)]
    assert out["modelo"].tolist() == ["e"] * held + ["e_lineal"] * held
    assert set(out["replica"]) == {2} and set(out["departamento"]) == {13}
    assert {"pred", "lo", "hi", "muni_2002", "y", "n"} <= set(out.columns)


def test_main_gp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """GP mode: 3 replicates x 18 folds with gp_seed seeds; predictions and one score row per (replicate, model)."""
    calls: list = []
    monkeypatch.setattr(sc, "model_e", _fake_e(calls))
    monkeypatch.setattr(sc, "WORKERS", 1)
    out = tmp_path / "o"
    assert sc.main(["gp", str(DEV), str(GEO), str(THEMES), str(out)]) == 0
    depts = sorted(pd.read_csv(DEV)["departamento"].unique())
    seeds = [c[2] for c in calls if not c[3]]
    assert seeds == [sc.gp_seed(r, i, 18) for r in range(3) for i in range(len(depts))]
    pred = pd.read_csv(out / "gp_predicciones.csv")
    assert len(pred) == 3 * 2 * 266
    sco = pd.read_csv(out / "gp_puntajes.csv")
    pairs = [(r, m) for r in range(3) for m in ("e", "e_lineal")]
    assert list(zip(sco["replica"], sco["modelo"], strict=True)) == pairs
    g = pred[(pred["replica"] == 1) & (pred["modelo"] == "e_lineal")]
    assert sco.loc[3, "mae_municipio"] == pytest.approx(sc.score(g)["mae_municipio"])
    assert json.loads(capsys.readouterr().out) == {"filas": 6}


def test_main_ari(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ARI mode: labels from the main fit (child_seed(0, k-1, 9), N_INIT), refits from streams 6-8; 6 rows."""
    monkeypatch.setattr(gt, "N_BOOT", 3)
    monkeypatch.setattr(gt, "N_INIT", 2)
    calls: list = []
    real = gt.fit_gmm

    def spy(xx: np.ndarray, k: int, seed: int, n_init: int):
        calls.append((len(xx), k, seed, n_init))
        means.append(xx.mean(axis=0))
        sds.append(xx.std(axis=0))
        return real(xx, k, seed, n_init)

    means: list = []
    sds: list = []
    monkeypatch.setattr(gt, "fit_gmm", spy)
    tj = tmp_path / "t.json"
    tj.write_text(json.dumps({"test_departments": ["Huehuetenango", "Petén"]}), encoding="utf-8")
    out = tmp_path / "o"
    assert sc.main(["ari", str(DEV), str(GEO), str(THEMES), str(tj), str(out)]) == 0
    n_dev = int((~pd.read_csv(DEV)["departamento"].isin([13, 17])).sum())
    want = []
    for k in (2, 3):
        want.append((n_dev, k, gt.child_seed(0, k - 1, 9), 2))
        want += [(n_dev, k, sc.ari_seed(s, b), gt.N_INIT_BOOT) for s in (6, 7, 8) for b in range(3)]
    assert calls == want
    assert np.allclose(means[0], 0, atol=1e-9) and np.allclose(sds[0], 1, atol=1e-9)  # standardised inputs
    ari = pd.read_csv(out / "ari.csv")
    assert list(zip(ari["k"], ari["stream"], strict=True)) == [(k, s) for k in (2, 3) for s in (6, 7, 8)]
    assert ari["ari_mediana"].between(-1, 1).all()
