"""Acceptance tests for brief B-012a2 (code-audit fixes in forest.py).
Written before implementation; the coder may not edit them."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from radon.complexity import cc_visit

from spike.src import forest

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "spike/src/forest.py"


def test_named_threshold():
    assert forest.STABILITY_MAX_DIFF == 0.01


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


def test_complexity_and_lines():
    assert max(b.complexity for b in cc_visit(PATH.read_text())) <= 10
    done = subprocess.run([sys.executable, "-m", "ruff", "check", str(PATH), "--select", "E501,E741"],
                          check=False, cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stdout
