"""Acceptance tests for src/part4_glm.R (brief B-030): the Part 4 logistic model, fitted and predicted through R."""

import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit

from src.predict_base import INPUTS

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "src/part4_glm.R"
KEYS = "sex,age_b"


def _frame(rng: np.random.Generator, deps: range, py: int) -> tuple[pd.DataFrame, np.ndarray]:
    """Cells from a known logistic model with department effects; returns the frame and the fixed-part probability."""
    rows, fixed = [], []
    for d in deps:
        dep_eff = rng.normal(0, 0.1)
        for m in range(3):
            x = rng.normal(0, 1, len(INPUTS))
            for sex in (1, 2):
                for age in (10, 15, 20):
                    eta = -3 + 0.6 * (sex == 2) - 0.4 * (age == 20) + 0.3 * x[0] - 0.2 * x[9]
                    rows.append({"dep": d, "muni_2002": d * 100 + m, "sex": sex, "age_b": age,
                                 **dict(zip(INPUTS, x, strict=True)), "py": py,
                                 "ev": int(rng.binomial(py, expit(eta + dep_eff)))})
                    fixed.append(expit(eta))
    return pd.DataFrame(rows), np.array(fixed)


def _run(tmp_path: Path, tr: pd.DataFrame, te: pd.DataFrame, muni_re: str) -> tuple[dict, pd.DataFrame | None]:
    """Run the script; return the info JSON and the predictions (None when the test frame is empty)."""
    paths = [tmp_path / n for n in ("tr.csv", "te.csv", "pred.csv", "info.json")]
    tr.to_csv(paths[0], index=False)
    te.to_csv(paths[1], index=False)
    subprocess.run(["Rscript", str(SCRIPT), *map(str, paths), muni_re, KEYS], check=True, capture_output=True)
    pred = pd.read_csv(paths[2]) if paths[2].exists() else None
    return json.loads(paths[3].read_text(encoding="utf-8")), pred


@pytest.mark.needs_r
def test_predicts_fixed_part_for_held_out(tmp_path: Path) -> None:
    """Held-out department: predictions equal the fixed part (random intercepts 0), close to the true model."""
    rng = np.random.default_rng(1)
    tr, _ = _frame(rng, range(1, 13), 200_000)
    te, truth = _frame(rng, range(50, 52), 1)
    info, pred = _run(tmp_path, tr, te, "TRUE")
    assert pred is not None and list(pred.columns) == ["p"] and len(pred) == len(te)
    assert np.abs(pred["p"].to_numpy() - truth).max() < 0.004
    assert info["convergio"] is True and info["suaves"] == 2
    assert (info["filas_entrenamiento"], info["filas_prueba"]) == (len(tr), len(te))
    assert info["segundos"] >= 0


@pytest.mark.needs_r
def test_department_only_and_fit_only(tmp_path: Path) -> None:
    """muni_re FALSE: one smooth term; an empty test frame writes no predictions."""
    rng = np.random.default_rng(2)
    tr, _ = _frame(rng, range(1, 9), 50_000)
    info, pred = _run(tmp_path, tr, tr.iloc[:0], "FALSE")
    assert pred is None and info["suaves"] == 1 and info["filas_prueba"] == 0


@pytest.mark.needs_r
@pytest.mark.parametrize("muni_re", ["TRUE", "FALSE"])
def test_level_order_kept(tmp_path: Path, muni_re: str) -> None:
    """Test rows in a different order from training still get their own levels' effects."""
    rng = np.random.default_rng(3)
    tr, _ = _frame(rng, range(1, 11), 200_000)
    te, truth = _frame(rng, range(60, 61), 1)
    order = np.argsort(-te["age_b"].to_numpy() - 0.1 * te["sex"].to_numpy(), kind="stable")
    _, pred = _run(tmp_path, tr, te.iloc[order].reset_index(drop=True), muni_re)
    assert pred is not None
    assert np.abs(pred["p"].to_numpy() - truth[order]).max() < 0.004


@pytest.mark.needs_r
def test_missing_levels_in_held_out(tmp_path: Path) -> None:
    """A held-out frame without the first levels (no men, no age 10) keeps the training coding."""
    rng = np.random.default_rng(4)
    tr, _ = _frame(rng, range(1, 11), 200_000)
    te, truth = _frame(rng, range(70, 71), 1)
    keep = ((te["sex"] == 2) & (te["age_b"] != 10)).to_numpy()
    _, pred = _run(tmp_path, tr, te[keep].reset_index(drop=True), "FALSE")
    assert pred is not None
    assert np.abs(pred["p"].to_numpy() - truth[keep]).max() < 0.004
