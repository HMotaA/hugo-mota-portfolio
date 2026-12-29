"""Acceptance tests for src/dagchecks.py (brief B-005): outcome-free checks of the causal diagram."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from src import dagchecks as dc

ROOT = Path(__file__).resolve().parents[1]


def test_constants() -> None:
    """The pre-registered seed, bootstrap size, effect size and level."""
    assert (dc.SEED, dc.N_BOOT, dc.RHO, dc.ALPHA) == (20261208, 2000, 0.3, 0.05)


def test_residual_removes_the_linear_part() -> None:
    """With columns: residual is orthogonal to them; with none: the centred values."""
    rng = np.random.default_rng(1)
    z = rng.normal(size=(50, 2))
    y = 3 + z @ np.array([2.0, -1.0]) + rng.normal(size=50)
    r = dc.residual(y, z)
    assert np.abs(z.T @ r).max() < 1e-8 and abs(r.sum()) < 1e-8
    assert dc.residual(np.array([1.0, 2.0, 6.0]), np.empty((3, 0))) == pytest.approx([-2.0, -1.0, 3.0])


def test_icc_known_values() -> None:
    """Pure group effect gives 1; no group effect is floored at 0; a mixed case matches the ANOVA formula."""
    g = np.array([1, 1, 2, 2, 3, 3])
    assert dc.icc(np.array([1.0, 1.0, 2.0, 2.0, 3.0, 3.0]), g) == pytest.approx(1.0)
    assert dc.icc(np.array([1.0, -1.0, 1.0, -1.0, 1.0, -1.0]), g) == 0.0
    r = np.array([1.0, 2.0, 2.0, 4.0, 3.0, 3.0, 5.0])
    g2 = np.array([1, 1, 2, 2, 3, 3, 3])
    n0 = (7 - (4 + 4 + 9) / 7) / 2
    msb = (2 * (1.5 - 20 / 7) ** 2 + 2 * (3 - 20 / 7) ** 2 + 3 * (11 / 3 - 20 / 7) ** 2) / 2
    msw = (0.5 + 2 + (2 * (2 / 3) ** 2 + (4 / 3) ** 2)) / 4
    assert dc.icc(r, g2) == pytest.approx((msb - msw) / (msb + (n0 - 1) * msw))


def test_power_formula_and_floor() -> None:
    """Fisher-z power at rho 0.3, two-sided 5%, dof = n_eff - k - 3; no dof gives 0."""
    assert dc.power(100.0, 2) == pytest.approx(stats.norm.cdf(np.sqrt(95) * np.arctanh(0.3) - 1.959963984540054))
    assert dc.power(4.0, 1) == 0.0
    assert dc.power(30.0, 0) < dc.power(80.0, 0) < 1


def test_boot_rows_resample_whole_groups_reproducibly() -> None:
    """Each draw is a stack of whole groups, as many as there are groups; the same seed gives the same draws."""
    g = np.array([5, 5, 7, 9, 9, 9])
    a = dc.boot_rows(g, 50, 11)
    b = dc.boot_rows(g, 50, 11)
    assert len(a) == 50 and all(np.array_equal(x, y) for x, y in zip(a, b, strict=True))
    for draw in a:
        counts = pd.Series(g[draw]).value_counts()
        assert all(counts[k] % {5: 2, 7: 1, 9: 3}[k] == 0 for k in counts.index)
        assert sum(counts[k] // {5: 2, 7: 1, 9: 3}[k] for k in counts.index) == 3
    assert not all(np.array_equal(x, y) for x, y in zip(a, dc.boot_rows(g, 50, 12), strict=True))


def _synthetic() -> pd.DataFrame:
    """20 groups of 15: u drives a and b (so a and b fail given nothing, pass given u); c is pure noise."""
    rng = np.random.default_rng(3)
    n = 300
    u = rng.normal(size=n)
    return pd.DataFrame({"departamento": np.repeat(np.arange(20), 15), "u": u,
                         "a": u + 0.3 * rng.normal(size=n), "b": u + 0.3 * rng.normal(size=n),
                         "c": rng.normal(size=n)})


def test_run_checks_columns_rows_and_states() -> None:
    """One row per variable pair; strong dependence fails; Holm runs across all rows; states follow the rule."""
    x = _synthetic()
    nodes = {"A": ["a"], "B": ["b"], "C": ["c"], "U": ["u"], "AC": ["a", "c"]}
    imps = [["A", "B", []], ["A", "B", ["U"]], ["AC", "B", ["U"]]]
    boots = dc.boot_rows(x["departamento"].to_numpy(), 400, 5)
    out = dc.run_checks(x, nodes, imps, boots)
    assert list(out.columns) == ["nodo_a", "nodo_b", "var_a", "var_b", "dado", "r_parcial", "n_efectivo", "potencia",
                                 "p_boot", "ic_inf", "ic_sup", "falla_holm", "falla_sin_ajuste", "estado"]
    assert len(out) == 4
    assert out["dado"].tolist() == ["", "U", "U", "U"]
    assert out.loc[0, "estado"] == "falla" and out.loc[0, "r_parcial"] > 0.8
    assert out.loc[0, "p_boot"] == pytest.approx(1 / 400)
    assert out.loc[1, "estado"] in {"pasa", "no informativa"} and abs(out.loc[1, "r_parcial"]) < 0.2
    assert out.loc[1, "estado"] == ("pasa" if out.loc[1, "potencia"] >= 0.8 else "no informativa")
    assert out["var_a"].tolist() == ["a", "a", "a", "c"]


def test_real_checks_reproduce_the_audited_result(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Real data, both rounds: 4 failures, 1 pass, 16 uninformative; then 13 uninformative, none failing."""
    out = tmp_path / "checks.csv"
    rc = dc.main([str(ROOT / "data/derived/dataset_dev.csv"), str(ROOT / "data/derived/geo_2002.csv"),
                  str(ROOT / "config/themes.json"), str(ROOT / "config/dag_implications.json"), str(out)])
    assert rc == 0
    summary = json.loads(capsys.readouterr().out.strip())
    assert summary == {"ronda_1": {"falla": 4, "no informativa": 16, "pasa": 1}, "ronda_2": {"no informativa": 13}}
    d = pd.read_csv(out)
    assert list(d.columns[:2]) == ["ronda", "nodo_a"] and len(d) == 34
    fs = d[(d["ronda"] == 1) & (d["var_a"] == "Farm") & (d["var_b"] == "Services")].iloc[0]
    assert fs["r_parcial"] == pytest.approx(-0.4980, abs=1e-4) and fs["estado"] == "falla"
    assert sorted(d.loc[d["estado"] == "falla", "var_b"].tolist()) == ["Age", "Education", "Services", "Services"]


def test_the_bootstrap_interval_takes_the_controls_out_again_in_every_draw() -> None:
    """The interval equals quantiles of partial correlations worked out from each draw's own correlation matrix."""
    x = _synthetic().iloc[:90]
    boots = dc.boot_rows(x["departamento"].to_numpy(), 200, 5)
    out = dc.run_checks(x, {"A": ["a"], "B": ["b"], "U": ["u"]}, [["A", "B", ["U"]]], boots)
    draws = []
    for i in boots:
        r = np.corrcoef(x[["a", "b", "u"]].to_numpy()[i].T)
        draws.append((r[0, 1] - r[0, 2] * r[1, 2]) / np.sqrt((1 - r[0, 2] ** 2) * (1 - r[1, 2] ** 2)))
    want = np.quantile(draws, [0.025, 0.975]).round(4)
    assert out.loc[0, ["ic_inf", "ic_sup"]].tolist() == pytest.approx(want.tolist(), abs=1e-9)
