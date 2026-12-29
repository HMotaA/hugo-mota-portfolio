"""Acceptance tests for src/part4_coef.R (brief B-038): Part 4 logistic odds ratios."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from scipy.special import expit

from src.predict_base import INPUTS
from src.rlog import run_rscript

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "src/part4_coef.R"


def _frame(rng: np.random.Generator, py: int) -> pd.DataFrame:
    """Cells from a known model: women +0.6, age 20 -0.4, input 0 +0.3, input 9 -0.2; department effects."""
    rows = []
    for d in range(1, 13):
        dep_eff = rng.normal(0, 0.1)
        for m in range(3):
            x = rng.normal(0, 1, len(INPUTS))
            for sex in (1, 2):
                for age in (10, 15, 20):
                    eta = -3 + 0.6 * (sex == 2) - 0.4 * (age == 20) + 0.3 * x[0] - 0.2 * x[9]
                    rows.append({"dep": d, "muni_2002": d * 100 + m, "sex": sex, "age_b": age,
                                 **dict(zip(INPUTS, x, strict=True)), "py": py,
                                 "ev": int(rng.binomial(py, expit(eta + dep_eff)))})
    return pd.DataFrame(rows)


def _run(tmp_path: Path, tr: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Run the script; return the coefficient table and the info JSON."""
    paths = [tmp_path / n for n in ("tr.csv", "coef.csv", "info.json")]
    tr.to_csv(paths[0], index=False)
    run_rscript(["Rscript", str(SCRIPT), *map(str, paths), "sex,age_b"])
    return pd.read_csv(paths[1]), json.loads(paths[2].read_text(encoding="utf-8"))


@pytest.mark.needs_r
def test_odds_ratios(tmp_path: Path) -> None:
    """Terms in model order without the intercept; estimates near the truth; OR and bounds from estimate and SE."""
    tr = _frame(np.random.default_rng(1), 200_000)
    coef, info = _run(tmp_path, tr)
    assert list(coef.columns) == ["termino", "estimado", "ee", "or", "or_inf", "or_sup"]
    assert coef["termino"].tolist() == ["sex2", "age_b15", "age_b20", *INPUTS]
    est = coef.set_index("termino")["estimado"]
    assert est["sex2"] == pytest.approx(0.6, abs=0.03) and est["age_b20"] == pytest.approx(-0.4, abs=0.03)
    assert est["age_b15"] == pytest.approx(0, abs=0.03)
    assert est[INPUTS[0]] == pytest.approx(0.3, abs=0.05) and est[INPUTS[9]] == pytest.approx(-0.2, abs=0.05)
    assert np.allclose(coef["or"], np.exp(coef["estimado"]))
    assert np.allclose(coef["or_inf"], np.exp(coef["estimado"] - 1.96 * coef["ee"]))
    assert np.allclose(coef["or_sup"], np.exp(coef["estimado"] + 1.96 * coef["ee"]))
    assert (coef["ee"] > 0).all() and (coef["ee"] < 0.1).all()
    assert info["convergio"] is True and info["filas"] == len(tr) and info["segundos"] >= 0
    assert info["suaves"] == 2


@pytest.mark.needs_r
def test_standard_error_matches_plain_glm(tmp_path: Path) -> None:
    """Recomputed by another path: a plain binomial GLM gives nearly the same SE for a cell key."""
    tr = _frame(np.random.default_rng(3), 50_000)
    coef, _ = _run(tmp_path, tr)
    x = pd.get_dummies(tr[["sex", "age_b"]].astype(str), drop_first=True).astype(float).join(tr[INPUTS])
    res = sm.GLM(np.column_stack([tr["ev"], tr["py"] - tr["ev"]]), sm.add_constant(x),
                 family=sm.families.Binomial()).fit()
    ratio = coef.set_index("termino").loc["sex2", "ee"] / res.bse["sex_2"]
    assert 0.8 < ratio < 1.25
