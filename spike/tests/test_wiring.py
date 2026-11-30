"""Acceptance tests for brief B-011: every pipeline entry point uses the cleaned data, and the forest
reports PR-AUC. Written before implementation; the coder may not edit them."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from spike.src import clean, clustering, persona_types
from spike.src.forest import held_out_quality
from spike.src.generator.cli import development_block

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bank-additional-full.csv"
DROPPED = [1266, 12261, 14234, 16956, 18465, 20216, 20534, 25217, 28477, 32516, 36951, 38281]


def test_development_block_uses_clean_data():
    dev = development_block(RAW)
    assert len(dev) == 31294
    assert not set(DROPPED) & set(dev.index)
    assert set(dev["year"]) <= {2008, 2009} and dev.index.is_monotonic_increasing


def test_clustering_cli_uses_prepared_data(monkeypatch, tmp_path):
    seen = {}
    marker = pd.DataFrame({"marker": [1]})
    monkeypatch.setattr(clean, "prepared_data", lambda path: seen.setdefault("path", path) and marker)
    monkeypatch.setattr(clustering, "run_pilot", lambda df: seen.setdefault("df", df) is not None and {"chosen_k": 0})
    out = tmp_path / "c.json"
    monkeypatch.setattr(sys, "argv", ["clustering", str(RAW), str(out)])
    clustering._main()
    assert seen["path"] == str(RAW) and seen["df"] is marker
    assert json.loads(out.read_text()) == {"chosen_k": 0}


def test_persona_types_cli_uses_prepared_data(monkeypatch, tmp_path):
    seen = {}
    marker = pd.DataFrame({"marker": [1]})
    monkeypatch.setattr(persona_types, "prepared_data", lambda path: seen.setdefault("path", path) and marker)
    monkeypatch.setattr(persona_types, "build_persona_types",
                        lambda df: seen.setdefault("df", df) is not None and {"types": []})
    out = tmp_path / "p.json"
    monkeypatch.setattr(sys, "argv", ["persona_types", str(RAW), str(out)])
    persona_types._main()
    assert seen["path"] == str(RAW) and seen["df"] is marker
    assert json.loads(out.read_text()) == {"types": []}


def test_forest_reports_pr_auc():
    rng = np.random.default_rng(0)
    p = rng.uniform(0, 0.4, 3000)
    y = (rng.random(3000) < p).astype(int)
    q = held_out_quality(p, y)
    assert q["pr_auc"] == average_precision_score(y, p)
    assert 0 < q["pr_auc"] < 1
