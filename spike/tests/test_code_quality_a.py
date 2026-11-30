"""Acceptance tests for brief B-012a (code-audit fixes in audit.py and forest.py).
Written before implementation; the coder may not edit them."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from radon.complexity import cc_visit

from spike.src import audit, forest
from spike.src.audit import ADVERSARIAL_AUC_MAX, HOLM_ALPHA, LOCKED_YEAR, PSI_MAX, _holm, unknown_tests

ROOT = Path(__file__).resolve().parents[2]
FILES = [ROOT / "spike/src/audit.py", ROOT / "spike/src/forest.py"]


def test_holm_known_values_in_input_order():
    assert _holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert _holm([0.5]) == [0.5]
    assert _holm([]) == []
    assert _holm([0.9, 0.8]) == pytest.approx([1.0, 1.0])  # capped at 1


def test_holm_is_monotone_in_p():
    p = list(np.random.default_rng(0).uniform(0, 0.2, 12))
    adj = _holm(p)
    order = np.argsort(p)
    assert all(np.diff(np.array(adj)[order]) >= -1e-15)
    assert all(a >= b - 1e-15 for a, b in zip(adj, p, strict=True))


def test_named_thresholds():
    assert (HOLM_ALPHA, PSI_MAX, ADVERSARIAL_AUC_MAX, LOCKED_YEAR) == (0.05, 0.1, 0.6, 2010)
    assert forest.STABILITY_MAX_DIFF == 0.01


def test_holm_alpha_is_the_threshold_used(monkeypatch):
    rng = np.random.default_rng(0)
    n = 6000
    informative = rng.random(n) < 0.25
    dev = pd.DataFrame({c: ["a"] * n for c in audit.TEXT_FEATURES})
    dev["default"] = np.where(informative, "unknown", "no")
    dev["y"] = np.where(rng.random(n) < np.where(informative, 0.04, 0.12), "yes", "no")
    assert unknown_tests(dev)["results"][0]["informative"] is True
    monkeypatch.setattr(audit, "HOLM_ALPHA", 1e-300)
    assert unknown_tests(dev)["results"][0]["informative"] is False


def test_stability_threshold_is_the_one_used(monkeypatch):
    rng = np.random.default_rng(0)
    X = pd.DataFrame({"job": rng.choice(["a", "b"], 600), "marital": "m", "education": "e", "default": "no",
                      "housing": "no", "loan": "no", "poutcome": "nonexistent", "contact": "cellular",
                      "campaign_type": "mass", "age": rng.integers(20, 60, 600).astype(float),
                      "previous": 0.0, "never_contacted": 1.0})
    y = (rng.random(600) < 0.2).astype(int)
    settings = {"max_depth": 3, "min_samples_leaf": 20, "max_features": "sqrt", "class_weight": None}
    monkeypatch.setattr(forest, "STABILITY_MAX_DIFF", -1.0)
    assert forest.seed_stability(X, y, settings, n_trees=10, seeds=(0, 1))["passed"] is False


def test_mypy_is_clean():
    done = subprocess.run([sys.executable, "-m", "mypy", "spike/src"], check=False, cwd=ROOT,
                          capture_output=True, text=True, timeout=600)
    assert done.returncode == 0, done.stdout[-2000:]


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_complexity_below_grade_c(path):
    worst = {b.name: b.complexity for b in cc_visit(path.read_text())}
    assert max(worst.values()) <= 10, {k: v for k, v in worst.items() if v > 10}


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_lines_and_names(path):
    done = subprocess.run([sys.executable, "-m", "ruff", "check", str(path), "--select", "E501,E741"],
                          check=False, cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stdout


def test_holm_comment_says_step_down():
    text = (ROOT / "spike/src/audit.py").read_text().lower()
    assert "step-up" not in text and "step-down" in text
