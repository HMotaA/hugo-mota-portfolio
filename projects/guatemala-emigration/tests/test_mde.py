"""Acceptance tests for src/mde.py (brief B-055): minimum detectable effect of the comparison rule (T-007)."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import compare as cmp
from src import mde
from src import predict_base as pb


def _pred(seed: int = 3, depts: int = 6) -> pd.DataFrame:
    """Long predictions of all six models over uneven departments, rows shuffled."""
    rng = np.random.default_rng(seed)
    dep = np.repeat(np.arange(1, depts + 1) * 2, rng.integers(3, 9, depts))
    n = rng.integers(1000, 9000, len(dep))
    y = rng.binomial(n, rng.uniform(0.01, 0.2, len(dep)))
    rows = []
    for j, m in enumerate(cmp.MODELS):
        p = np.clip(y / n * rng.lognormal(0, 0.15 + 0.05 * j, len(dep)), 1e-3, 0.6)
        rows.append(pd.DataFrame({"pred": p, "lo": p * 0.7, "hi": p * 1.4, "modelo": m, "departamento": dep,
                                  "muni_2002": np.arange(len(dep)) + 101, "y": y, "n": n}))
    return pd.concat(rows, ignore_index=True).sample(frac=1, random_state=seed).reset_index(drop=True)


def test_constants() -> None:
    """Simulations, power, seed stream and models; the rule's threshold and resamples come from compare."""
    assert (mde.N_SIM, mde.POWER, mde.STREAM) == (1000, 0.8, 7)
    assert mde.OTHERS == ["a", "c", "d", "e", "e_lineal"]
    assert (mde.N_BOOT, mde.THRESHOLD, mde.SEED) == (2000, 0.5, 20261208)


def test_dept_sums_by_hand() -> None:
    """Two departments: centred (b minus model) sums in points, sorted by department; counts; the observed gain."""
    rows = []
    for m, preds in {"b": [0.10, 0.20, 0.30], "d": [0.11, 0.20, 0.25]}.items():
        rows.append(pd.DataFrame({"pred": preds, "modelo": m, "departamento": [7, 3, 7], "muni_2002": [1, 2, 3],
                                  "y": [10, 20, 20], "n": [100, 100, 100]}))
    sums, counts, gain = mde.dept_sums(pd.concat(rows, ignore_index=True), "d")
    # errors b: 0, 0, 10; d: 1, 0, 5 -> diff (b - d) = -1, 0, 5; gain 4/3
    assert gain == pytest.approx(4 / 3)
    assert counts.tolist() == [1, 2]
    assert sums.tolist() == pytest.approx([0 - 4 / 3, (-1 - 4 / 3) + (5 - 4 / 3)])


def test_dept_sums_centred_on_real_shape() -> None:
    """Sums add to 0 over departments; counts add to the municipalities; departments in sorted order."""
    pred = _pred()
    sums, counts, gain = mde.dept_sums(pred, "e")
    m = pred[pred["modelo"] == "b"]
    assert sums.sum() == pytest.approx(0, abs=1e-9)
    assert counts.sum() == len(m)
    assert counts.tolist() == m.groupby("departamento").size().sort_index().tolist()
    want = cmp.compare(pred, pb.SEED).set_index("modelo").loc["e", "mejora_vs_b"]
    assert gain == pytest.approx(want, rel=1e-12)


def _rule_fires(sums: np.ndarray, counts: np.ndarray, delta: float, pick: np.ndarray, boot: np.ndarray) -> bool:
    """Apply the comparison rule directly to one simulated sample with a true gain delta added per municipality."""
    cs, cn = sums[pick] + delta * counts[pick], counts[pick]
    est = cs.sum() / cn.sum()
    lo = np.quantile(cs[boot].sum(axis=1) / cn[boot].sum(axis=1), 0.025)
    return bool(est >= 0.5 and lo > 0)


def test_thresholds_match_the_rule_applied_directly() -> None:
    """Stream-7 draws (departments, then the 2,000 x k resamples); the rule fires just above t and not just below."""
    pred = _pred(5)
    groups = {m: mde.dept_sums(pred, m)[:2] for m in ("c", "d")}
    res = mde.thresholds(groups, 99, 4)
    assert set(res) == {"c", "d"} and res["d"].shape == (2, 4)
    rng = np.random.default_rng(np.random.SeedSequence(99).spawn(8)[7])
    k = len(groups["c"][0])
    for s in range(4):
        pick, boot = rng.integers(0, k, k), rng.integers(0, k, (2000, k))
        for m in ("c", "d"):
            t, est = res[m][0][s], res[m][1][s]
            sums, counts = groups[m]
            assert est == pytest.approx(sums[pick].sum() / counts[pick].sum(), rel=1e-12)
            assert _rule_fires(sums, counts, t + 1e-7, pick, boot)
            assert not _rule_fires(sums, counts, t - 1e-7, pick, boot)


def test_thresholds_share_draws_across_models_and_repeat() -> None:
    """The same draws serve every model; the same seed gives the same thresholds, another seed different ones."""
    pred = _pred(6)
    g = mde.dept_sums(pred, "a")[:2]
    res = mde.thresholds({"x": g, "y": g}, 1, 5)
    assert res["x"].tolist() == res["y"].tolist()
    assert mde.thresholds({"x": g}, 1, 5)["x"].tolist() == res["x"].tolist()
    assert mde.thresholds({"x": g}, 2, 5)["x"].tolist() != res["x"].tolist()


@pytest.mark.parametrize(("n", "want"), [(1000, 799.0), (10, 7.0), (7, 5.0)])
def test_mde_is_the_power_quantile(n: int, want: float) -> None:
    """The ceil(0.8 n)-th smallest threshold, whatever the input order."""
    t = np.random.default_rng(0).permutation(np.arange(n, dtype=float))
    assert mde.mde(t) == want


def test_summary_pinned() -> None:
    """Settings, labels and per-model numbers pinned from the reference (50 simulations)."""
    res = mde.summary(_pred(), pb.SEED, 50)
    assert {k: v for k, v in res.items() if k != "modelos"} == {
        "etiqueta": "computed after", "n_sim": 50, "n_boot": 2000, "potencia": 0.8, "umbral": 0.5,
        "semilla": "SeedSequence(20261208) stream 7"}
    assert list(res["modelos"]) == mde.OTHERS
    for m, want in SUMMARY.items():
        assert res["modelos"][m] == pytest.approx(want, rel=1e-6)


def test_summary_power_at_observed_uses_the_thresholds() -> None:
    """Power at the observed gain is the share of thresholds below it; the SD is of the simulated estimates."""
    pred = _pred(8)
    res = mde.summary(pred, 5, 30)["modelos"]["d"]
    sums, counts, gain = mde.dept_sums(pred, "d")
    t = mde.thresholds({"d": (sums, counts)}, 5, 30)["d"]
    assert res["potencia_en_observada"] == pytest.approx(round(float(np.mean(t[0] < gain)), 6))
    assert res["de_estimacion"] == pytest.approx(round(float(np.std(t[1], ddof=1)), 6))
    assert res["mde"] == pytest.approx(round(mde.mde(t[0]), 6))


def test_power_at_observed_is_strict(monkeypatch: pytest.MonkeyPatch) -> None:
    """A threshold equal to the observed gain does not count: the rule fires only above its threshold."""
    pred = _pred()

    def fixed(groups: dict, seed: int, n_sim: int) -> dict:
        out = {}
        for m in groups:
            g = mde.dept_sums(pred, m)[2]
            out[m] = np.array([[g, g - 1, g + 1, g - 2], [0.0, 1.0, 2.0, 3.0]])
        return out
    monkeypatch.setattr(mde, "thresholds", fixed)
    res = mde.summary(pred, pb.SEED, 4)["modelos"]
    assert {m: v["potencia_en_observada"] for m, v in res.items()} == dict.fromkeys(mde.OTHERS, 0.5)


def test_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Reads the predictions, writes sorted JSON with a final newline, prints each model's MDE."""
    monkeypatch.setattr(mde, "N_SIM", 20)
    src = tmp_path / "p.csv"
    _pred().to_csv(src, index=False)
    out = tmp_path / "mde.json"
    assert mde.main([str(src), str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert text.endswith("}\n")
    res = json.loads(text)
    assert res == mde.summary(pd.read_csv(src), pb.SEED, 20)
    assert text == json.dumps(res, indent=1, sort_keys=True) + "\n"
    assert json.loads(capsys.readouterr().out) == {m: v["mde"] for m, v in res["modelos"].items()}


SUMMARY = {
    "a": {"ganancia_observada": -0.16356, "mde": 0.99655, "potencia_en_observada": 0.0, "de_estimacion": 0.372565},
    "c": {"ganancia_observada": -0.689525, "mde": 0.827707, "potencia_en_observada": 0.0, "de_estimacion": 0.24688},
    "d": {"ganancia_observada": -0.469674, "mde": 0.655798, "potencia_en_observada": 0.0, "de_estimacion": 0.284129},
    "e": {"ganancia_observada": -1.877584, "mde": 1.25695, "potencia_en_observada": 0.0, "de_estimacion": 0.74587},
    "e_lineal": {"ganancia_observada": -2.013245, "mde": 0.814142, "potencia_en_observada": 0.0,
                 "de_estimacion": 0.339884},
}


@pytest.mark.parametrize("column", ["y", "n", "pred"])
def test_missing_counts_are_refused(column: str) -> None:
    """The published predictions leave out hidden counts; skipping those rows would print other numbers in silence."""
    pred = _pred()
    pred[column] = pred[column].astype(float)
    pred.loc[pred.index[0], column] = np.nan
    with pytest.raises(ValueError, match="run it on the complete predictions"):
        mde.dept_sums(pred, "d")
