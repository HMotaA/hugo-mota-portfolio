"""Acceptance tests for src/part4_folds.py (brief B-033): seeds, fit-and-predict, recalibration and deciles."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit, logit

from src import part4_folds as pf
from src import part4_ml as ml
from src.predict_base import INPUTS

KEYS = ["sex", "age_b"]


def _frame(rng: np.random.Generator, deps: range, py: int) -> tuple[pd.DataFrame, np.ndarray]:
    """Cells from a known logistic model over departments (3 municipalities each); returns frame and truth."""
    rows, truth = [], []
    for d in deps:
        for m in range(3):
            x = rng.normal(0, 1, len(INPUTS))
            for sex in (1, 2):
                for age in (10, 15, 20):
                    p = expit(-3 + 0.6 * (sex == 2) - 0.4 * (age == 20) + 0.3 * x[0])
                    rows.append({"dep": d, "muni_2002": d * 100 + m, "sex": sex, "age_b": age,
                                 **dict(zip(INPUTS, x, strict=True)), "py": py, "ev": int(rng.binomial(py, p))})
                    truth.append(p)
    return pd.DataFrame(rows), np.array(truth)


def test_constants_and_seed6() -> None:
    """Base seed, ensemble size, inner split size; seed6 uses spawn(6) children."""
    assert (pf.SEED, pf.N_MLP, pf.N_INNER) == (20261209, 5, 3)
    want = np.random.SeedSequence(20261209).spawn(6)[4].spawn(200)[17].generate_state(1)[0]
    assert pf.seed6(4, 17, 200) == int(want)
    assert pf.R_SCRIPT.name == "part4_glm.R" and pf.R_SCRIPT.parent.name == "src"


@pytest.mark.needs_r
def test_fit_predict_logistic(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The R model with the municipality intercept predicts held-out cells close to the truth; R's log is kept."""
    log = tmp_path / "r.log"
    monkeypatch.setenv("R_STDERR_LOG", str(log))
    rng = np.random.default_rng(1)
    tr, _ = _frame(rng, range(1, 11), 200_000)
    te, truth = _frame(rng, range(40, 42), 1)
    p, members = pf.fit_predict("logistica", tr, te, KEYS, tmp_path / "w")
    assert members == [] and np.abs(p - truth).max() < 0.004
    assert '"suaves": 2' in (tmp_path / "w/info.json").read_text(encoding="utf-8")
    assert log.read_text(encoding="utf-8").startswith(f"=== Rscript {pf.R_SCRIPT} {tmp_path / 'w/tr.csv'}\n")


def test_fit_predict_logistic_not_converged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A fit R reports as not converged stops the run."""
    def fake_run(cmd: list[str]) -> None:
        Path(cmd[4]).write_text("p\n0.1\n", encoding="utf-8")
        Path(cmd[5]).write_text('{"segundos": 1.0, "convergio": false, "suaves": 2}', encoding="utf-8")

    monkeypatch.setattr(pf, "run_rscript", fake_run)
    rng = np.random.default_rng(5)
    tr, _ = _frame(rng, range(1, 3), 100)
    with pytest.raises(RuntimeError, match="did not converge"):
        pf.fit_predict("logistica", tr, tr.iloc[:1], KEYS, tmp_path)


def test_fit_predict_boosting_matches_direct_fit(tmp_path: Path) -> None:
    """Boosting equals fitting part4_ml directly on the training levels."""
    rng = np.random.default_rng(2)
    tr, _ = _frame(rng, range(1, 7), 50_000)
    te, _ = _frame(rng, range(30, 31), 1)
    p, members = pf.fit_predict("boosting", tr, te, KEYS, tmp_path)
    lv = ml.levels(tr, KEYS)
    m = ml.fit_hgb(*ml.rows(ml.codes(tr, KEYS, lv), tr["py"].to_numpy(float), tr["ev"].to_numpy(float)), 2)
    assert members == [] and np.allclose(p, m.predict_proba(ml.codes(te, KEYS, lv))[:, 1])


@pytest.mark.filterwarnings("ignore::Warning")
def test_fit_predict_mlp_members_and_seeds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Five members with stream-2 seeds; the prediction is their mean."""
    seen = []
    real = ml.fit_mlp

    def spy(x: np.ndarray, y: np.ndarray, w: np.ndarray, seeds: list[int]) -> list:
        seen.append(list(seeds))
        return real(x, y, w, seeds)

    monkeypatch.setattr(ml, "fit_mlp", spy)
    rng = np.random.default_rng(3)
    tr, _ = _frame(rng, range(1, 5), 20_000)
    te, _ = _frame(rng, range(30, 31), 1)
    p, members = pf.fit_predict("mlp", tr, te, KEYS, tmp_path)
    assert seen == [[pf.seed6(2, i, 5) for i in range(5)]]
    assert len(members) == 5 and np.allclose(p, np.mean(members, axis=0)) and p.shape == (len(te),)


def test_inner_map(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Three departments drawn with stream 1; the map is fitted on their cells; a perfectly fed map is identity."""
    rng = np.random.default_rng(4)
    tr, truth = _frame(rng, range(1, 9), 1_000_000)
    tr["ev"] = truth * tr["py"]
    tr = tr.sample(frac=1, random_state=0).reset_index(drop=True)
    calls = []

    def fake(name: str, fit: pd.DataFrame, hold: pd.DataFrame, keys: list[str], workdir: Path) -> tuple:
        calls.append((name, sorted(fit["dep"].unique()), sorted(hold["dep"].unique())))
        return hold["ev"].to_numpy() / hold["py"].to_numpy(), []

    monkeypatch.setattr(pf, "fit_predict", fake)
    a, b = pf.inner_map("boosting", tr, KEYS, 5, tmp_path)
    want = sorted(np.random.default_rng(pf.seed6(1, 5, 19)).choice(list(range(1, 9)), 3, replace=False).tolist())
    assert calls == [("boosting", sorted(set(range(1, 9)) - set(want)), want)]
    assert (a, b) == pytest.approx((0, 1), abs=1e-6)

    def shifted(name: str, fit: pd.DataFrame, hold: pd.DataFrame, keys: list[str], workdir: Path) -> tuple:
        return expit(2 * logit(hold["ev"].to_numpy() / hold["py"].to_numpy()) + 1), []

    monkeypatch.setattr(pf, "fit_predict", shifted)
    a2, b2 = pf.inner_map("mlp", tr, KEYS, 5, tmp_path)
    assert (a2, b2) == pytest.approx((-0.5, 0.5), abs=1e-5)


def test_apply_map() -> None:
    """expit(a + b logit p), with clipping."""
    p = np.array([0.1, 0.5, 0.0])
    got = pf.apply_map(p, (0.2, 0.9))
    assert got[:2] == pytest.approx(expit(0.2 + 0.9 * logit(p[:2])))
    assert np.isfinite(got[2]) and got[2] > 0


def test_deciles() -> None:
    """Person-year-weighted deciles by midpoint; sums and means per decile."""
    p = np.array([0.5, 0.1, 0.2, 0.3])
    py = np.array([10.0, 30.0, 40.0, 20.0])
    ev = np.array([5.0, 3.0, 8.0, 6.0])
    got = pf.deciles(p, py, ev)
    # sorted p: 0.1 (mid 15 -> 1), 0.2 (mid 50 -> 5), 0.3 (mid 80 -> 8), 0.5 (mid 95 -> 9)
    assert got["decil"].tolist() == [1, 5, 8, 9]
    assert got["persona_anios"].tolist() == [30.0, 40.0, 20.0, 10.0]
    assert got["p_media"].tolist() == pytest.approx([0.1, 0.2, 0.3, 0.5])
    assert got["tasa_observada"].tolist() == pytest.approx([0.1, 0.2, 0.3, 0.5])
    many = pf.deciles(np.linspace(0, 1, 1000), np.ones(1000), np.zeros(1000))
    assert many["decil"].tolist() == list(range(10)) and (many["persona_anios"] == 100).all()
