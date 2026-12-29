"""Acceptance tests for src/predict_ml_posthoc.py (brief B-054): post-hoc (d) tuned on municipality MAE (T-006)."""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit, logit

from src import compare as cmp
from src import predict_base as pb
from src import predict_ml as ml
from src import predict_ml_posthoc as ph

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "data/derived/dataset_dev.csv"
GEO = ROOT / "data/derived/geo_2002.csv"
THEMES = ROOT / "config/themes.json"
COUNTS = np.arange(50, 2001, 50)


def _frame(seed: int = 9) -> pd.DataFrame:
    """5 departments of 10: a nonlinear Services effect, a department-level earlier rate, binomial counts."""
    rng = np.random.default_rng(seed)
    m = 50
    x = pd.DataFrame(rng.normal(size=(m, 12)), columns=pb.INPUTS)
    x[pb.EARLIER] = np.repeat(rng.uniform(2, 12, 5), 10)
    eta = -3.3 + 0.1 * (x[pb.EARLIER] - 6) + 0.6 * np.tanh(2 * x["Services"]) + rng.normal(scale=0.2, size=m)
    n = rng.integers(2000, 20000, size=m)
    return pd.concat([pd.DataFrame({"muni_2002": np.arange(m) + 101, "departamento": np.repeat(np.arange(1, 6), 10)}),
                      x, pd.DataFrame({"y": rng.binomial(n, expit(eta)), "n": n})], axis=1)


@pytest.fixture(scope="module")
def split() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Department 2 held out of the synthetic frame."""
    f = _frame()
    return f[f["departamento"] != 2].reset_index(drop=True), f[f["departamento"] == 2].reset_index(drop=True)


@pytest.fixture(scope="module")
def paths(split: tuple[pd.DataFrame, pd.DataFrame]) -> tuple[dict, dict]:
    """inner_paths on the training departments, computed once."""
    return ph.inner_paths(split[0])


def test_constants() -> None:
    """Label, note and workers."""
    assert (ph.LABEL, ph.NOTE, ph.WORKERS) == ("d_mae", "post hoc, computed after", 18)


def test_inner_paths_equals_separate_fits(split: tuple[pd.DataFrame, pd.DataFrame], paths: tuple[dict, dict]) -> None:
    """Pooled inner MAE in points and held-out logits equal separate fits of 100 (depth 2) and 2,000 (depth 3) trees."""
    tr = split[0]
    mae, eta = paths
    assert set(mae) == set(eta) == {2, 3}
    assert mae[2].shape == (40,) and eta[3].shape == (40, len(tr))
    x, k, n, dep = tr[pb.INPUTS].to_numpy(), tr["y"].to_numpy(), tr["n"].to_numpy(), tr["departamento"].to_numpy()
    for depth, trees in ((2, 100), (3, 2000)):
        err, lg = np.zeros(len(tr)), np.zeros(len(tr))
        for g in np.unique(dep):
            inn, out = dep != g, dep == g
            xs, ys, ws = ml._two_rows(x[inn], k[inn], n[inn])
            q = ml._gbm(depth, trees).fit(xs, ys, sample_weight=ws).predict_proba(x[out])[:, 1]
            err[out], lg[out] = np.abs(100 * (q - k[out] / n[out])), logit(q)
        i = trees // 50 - 1
        assert mae[depth][i] == pytest.approx(err.mean(), rel=1e-9)
        assert eta[depth][i] == pytest.approx(lg, rel=1e-9)


def test_model_d_mae_pinned(split: tuple[pd.DataFrame, pd.DataFrame]) -> None:
    """Depth and count at the lowest inner MAE; predictions and interval pinned from the reference."""
    out, notes = ph.model_d_mae(*split)
    assert notes == D_NOTES
    assert list(out.columns) == ["pred", "lo", "hi"]
    assert out["pred"].round(6).tolist() == pytest.approx(D_PRED, rel=1e-4)
    assert out["lo"].round(6).tolist() == pytest.approx(D_LO, rel=1e-4)
    assert out["hi"].round(6).tolist() == pytest.approx(D_HI, rel=1e-4)


def _forced(monkeypatch: pytest.MonkeyPatch, mae: dict, calls: list) -> None:
    """Replace inner_paths by fixed MAE paths (logits 0) and record the (depth, trees) of every boosting refit."""
    monkeypatch.setattr(ph, "inner_paths", lambda tr: (mae, {d: np.zeros((40, len(tr))) for d in (2, 3)}))
    real = ml._gbm

    def spy(depth: int, trees: int):
        calls.append((depth, trees))
        return real(depth, trees)
    monkeypatch.setattr(ph, "_gbm", spy)


@pytest.mark.parametrize(("low2", "low3", "expected"), [
    ([5, 9], [5], (2, 300)),
    ([9], [3, 7], (3, 200)),
    ([12, 30], [12, 39], (2, 650)),
])
def test_choice_is_lowest_over_grid_ties_to_fewer_trees_then_depth_2(
        split: tuple[pd.DataFrame, pd.DataFrame], monkeypatch: pytest.MonkeyPatch,
        low2: list, low3: list, expected: tuple) -> None:
    """The whole grid's lowest inner MAE wins (not the first count where 50 more trees stop helping)."""
    mae = {2: np.linspace(4.0, 3.0, 40), 3: np.linspace(4.0, 3.0, 40)}
    mae[2][1:3] = 4.5  # a bump: the pre-registered stop rule would stop at 50 trees
    mae[3][1:3] = 4.5
    for i in low2:
        mae[2][i] = 1.0
    for i in low3:
        mae[3][i] = 1.0
    calls: list = []
    _forced(monkeypatch, mae, calls)
    out, notes = ph.model_d_mae(*split)
    assert calls == [expected]
    assert notes == {"depth": expected[0], "trees": expected[1], "mae_interna": 1.0}
    sd = float(np.std(pb.emp_logit(split[0]["y"], split[0]["n"]), ddof=1))
    assert (logit(out["hi"]) - logit(out["pred"])).to_numpy() == pytest.approx(pb.Z90 * sd, rel=1e-9)


def _fake_model(calls: list):
    """Build a fast stand-in for model_d_mae that records its calls and returns an interval frame."""
    def fake(tr: pd.DataFrame, te: pd.DataFrame):
        calls.append((len(tr), len(te)))
        rng = np.random.default_rng(len(tr))
        p = np.clip(te["y"].to_numpy() / te["n"].to_numpy() * rng.lognormal(0, 0.3, len(te)), 1e-3, 0.5)
        return pd.DataFrame({"pred": p, "lo": p * 0.6, "hi": p * 1.6}), {"depth": 2, "trees": 100 + len(te)}
    return fake


def test_run_fold(monkeypatch: pytest.MonkeyPatch) -> None:
    """One fold on the real development frame: long rows labelled d_mae, notes keyed by the department as text."""
    calls: list = []
    monkeypatch.setattr(ph, "model_d_mae", _fake_model(calls))
    rows, notes = ph.run_fold((str(DEV), str(GEO), str(THEMES), 13))
    held = int((pd.read_csv(DEV)["departamento"] == 13).sum())
    assert calls == [(266 - held, held)]
    assert notes == {"13": {"depth": 2, "trees": 100 + held}}
    assert len(rows) == held and set(rows["modelo"]) == {"d_mae"} and set(rows["departamento"]) == {13}
    assert list(rows.columns) == ["pred", "lo", "hi", "modelo", "departamento", "muni_2002", "y", "n"]


def _old(rng: np.random.Generator) -> pd.DataFrame:
    """Long predictions of all six models over 4 uneven departments, as reports/prediccion/predicciones.csv."""
    dep = np.repeat([1, 2, 3, 4], [5, 8, 6, 9])
    n = rng.integers(1000, 9000, len(dep))
    y = rng.binomial(n, rng.uniform(0.01, 0.2, len(dep)))
    rows = []
    for j, m in enumerate(cmp.MODELS):
        p = np.clip(y / n * rng.lognormal(0, 0.2 + 0.1 * j, len(dep)), 1e-3, 0.6)
        rows.append(pd.DataFrame({"pred": p, "lo": p * 0.7, "hi": p * 1.4, "modelo": m, "departamento": dep,
                                  "muni_2002": np.arange(len(dep)) + 101, "y": y, "n": n}))
    return pd.concat(rows, ignore_index=True)


COLUMNS = ["modelo", "etiqueta", "mae_municipio", "mae_hogar", "pendiente", "cobertura_90", "calibrado",
           "mejora_vs_b", "ic_inf", "ic_sup", "supera_b"]


def test_summarise_scores_both_with_compare() -> None:
    """Row 1: the pre-registered (d) as compare scores it; row 2: (d) swapped for the post-hoc rows, same seed."""
    old = _old(np.random.default_rng(4))
    d = old[old["modelo"] == "d"]
    obs = d["y"] / d["n"]
    new = d.assign(modelo="d_mae", pred=obs * 1.01, lo=obs * 0.8, hi=obs * 1.2).sample(frac=1, random_state=1)
    t = ph.summarise(new, old)
    assert list(t.columns) == COLUMNS
    assert t["modelo"].tolist() == ["d", "d_mae"]
    assert t["etiqueta"].tolist() == ["pre-registered", "post hoc, computed after"]
    want = cmp.scores(old).set_index("modelo").loc["d"]
    for c in ["mae_municipio", "mae_hogar", "pendiente", "cobertura_90"]:
        assert t.loc[0, c] == pytest.approx(want[c], rel=1e-12)
    assert t.loc[1, "mae_municipio"] == pytest.approx(float((obs * 1).mean()), rel=1e-12)
    assert t.loc[1, "cobertura_90"] == 1.0
    swapped = pd.concat([old[old["modelo"] != "d"], new.assign(modelo="d")], ignore_index=True)
    cp = cmp.compare(swapped, pb.SEED).set_index("modelo").loc["d"]
    for c in ["mejora_vs_b", "ic_inf", "ic_sup"]:
        assert t.loc[1, c] == pytest.approx(cp[c], rel=1e-12)
    b = old[old["modelo"] == "b"]
    assert t.loc[1, "mejora_vs_b"] == pytest.approx(float((100 * (b["pred"] - b["y"] / b["n"])).abs().mean())
                                                    - float(obs.mean()), rel=1e-9)
    assert t["supera_b"].tolist() == [bool(cmp.compare(old, pb.SEED).set_index("modelo").loc["d", "supera_b"]),
                                      bool(cp["supera_b"])]


def test_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """18 folds in department order with one math thread; three files; the post-hoc verdict printed as JSON."""
    calls: list = []
    monkeypatch.setattr(ph, "model_d_mae", _fake_model(calls))
    monkeypatch.setattr(ph, "WORKERS", 1)
    for v in cmp.THREAD_VARS:
        monkeypatch.delenv(v, raising=False)
    data = pd.read_csv(DEV)
    rng = np.random.default_rng(7)
    old = pd.concat([pd.DataFrame({"pred": np.clip(data["hogares_emig_2008_2018"] / data["hogares"]
                                                   * rng.lognormal(0, 0.3, len(data)), 1e-3, 0.5),
                                   "lo": 0.001, "hi": 0.5, "modelo": m, "departamento": data["departamento"],
                                   "muni_2002": data["muni_2002"], "y": data["hogares_emig_2008_2018"],
                                   "n": data["hogares"]}) for m in cmp.MODELS], ignore_index=True)
    old_csv = tmp_path / "old.csv"
    old.to_csv(old_csv, index=False)
    out = tmp_path / "o"
    assert ph.main([str(DEV), str(GEO), str(THEMES), str(old_csv), str(out)]) == 0
    assert all(os.environ[v] == "1" for v in cmp.THREAD_VARS)
    depts = sorted(data["departamento"].unique())
    held = data["departamento"].value_counts()
    assert calls == [(266 - held[d], held[d]) for d in depts]
    pred = pd.read_csv(out / "posthoc_d_mae_predicciones.csv")
    assert len(pred) == 266 and set(pred["modelo"]) == {"d_mae"}
    assert pred["departamento"].tolist() == sorted(pred["departamento"].tolist())
    table = pd.read_csv(out / "posthoc_d_mae.csv")
    assert list(table.columns) == COLUMNS and table["modelo"].tolist() == ["d", "d_mae"]
    want = ph.summarise(pred, pd.read_csv(old_csv))
    assert table["mae_municipio"].tolist() == pytest.approx(want["mae_municipio"].tolist(), rel=1e-12)
    notes = json.loads((out / "posthoc_d_mae_ajustes.json").read_text(encoding="utf-8"))
    assert notes == {str(d): {"depth": 2, "trees": 100 + int(held[d])} for d in depts}
    assert json.loads(capsys.readouterr().out) == {"supera_b": bool(table.loc[1, "supera_b"])}


D_NOTES = {"depth": 2, "trees": 50, "mae_interna": 2.225695}
D_PRED = [0.064002, 0.063299, 0.036458, 0.064787, 0.036874, 0.036874, 0.064787, 0.036874, 0.064002, 0.036874]
D_LO = [0.021392, 0.021147, 0.011952, 0.021667, 0.012092, 0.012092, 0.021667, 0.012092, 0.021392, 0.012092]
D_HI = [0.1762, 0.174495, 0.10583, 0.178101, 0.10695, 0.10695, 0.178101, 0.10695, 0.1762, 0.10695]
