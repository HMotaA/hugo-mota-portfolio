"""Acceptance tests for brief B-010c (near-duplicates, adversarial AUC, the data-quality report and CLI).
Written before implementation; the coder may not edit them."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from spike.src.audit import (
    LOOK_ALIKE_COLUMNS,
    NEAR_DUPLICATE_DEFINITIONS,
    adversarial_auc,
    data_quality_report,
    near_duplicates_across,
)

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bank-additional-full.csv"


def test_near_duplicates_across():
    dev = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"], "duration": [10, 20, 30]})
    test = pd.DataFrame({"a": [1, 9, 3], "b": ["x", "y", "q"], "duration": [99, 20, 30]})
    r = near_duplicates_across(dev, test, exclude=["duration"])
    assert r == {"columns": ["a", "b"], "test_rows_matching_a_dev_row": 1}


def test_adversarial_auc_detects_drift_and_not_noise():
    rng = np.random.default_rng(0)
    def block(n, shift):
        df = pd.DataFrame({c: rng.choice(["a", "b"], n) for c in
                           ["job", "marital", "education", "default", "housing", "loan", "contact", "poutcome"]})
        df["age"] = rng.normal(40 + shift, 10, n)
        df["previous"] = rng.integers(0, 3, n)
        return df
    same = adversarial_auc(block(1500, 0), block(1500, 0))
    shifted = adversarial_auc(block(1500, 0), block(1500, 15))
    assert 0.4 < same < 0.6 and shifted > 0.8


def test_definitions():
    assert set(NEAR_DUPLICATE_DEFINITIONS) == {"customer_attributes_only", "all_but_duration_campaign",
                                               "all_but_duration"}
    assert "y" in NEAR_DUPLICATE_DEFINITIONS["all_but_duration"]
    assert LOOK_ALIKE_COLUMNS[0] == "age" and "pdays" in LOOK_ALIKE_COLUMNS


def test_data_quality_report():
    r = data_quality_report(RAW)
    assert set(r) == {"source", "schema", "missing", "duplicates", "order_and_entities", "split", "drift",
                      "dev_only"}
    assert r["schema"] == {"passed": True, "problems": []}
    assert r["missing"]["nan_cells"] == 0 and r["missing"]["sentinels"]["pdays"]["count"] == 39673
    assert r["duplicates"]["exact_dropped"] == 12 and len(r["duplicates"]["dropped_row_ids"]) == 12
    assert r["split"]["rows"] == {"dev": 31294, "test": 7824, "locked": 2058}
    assert set(r["split"]["near_duplicates_across_split"]) == set(NEAR_DUPLICATE_DEFINITIONS)
    assert r["drift"]["passed"] is True and r["drift"]["max_psi"] < 0.1 and r["drift"]["adversarial_auc"] < 0.6
    informative = {t["column"] for t in r["dev_only"]["unknown_tests"]["results"] if t["informative"]}
    assert informative == {"default"}
    assert r["dev_only"]["rare_levels"] == {"education": {"illiterate": 14}, "default": {"yes": 2}}
    assert r["order_and_entities"]["entity_key"] is None
    json.dumps(r)


def test_cli(tmp_path):
    out = tmp_path / "dq.json"
    done = subprocess.run([sys.executable, "-m", "spike.src.audit", str(RAW), "--out", str(out)], check=False,
                          cwd=ROOT, capture_output=True, text=True, timeout=900)
    assert done.returncode == 0
    assert done.stdout.startswith(f"wrote {out}: schema passed, 12 duplicates dropped, drift passed")
    assert json.loads(out.read_text())["split"]["rows"]["dev"] == 31294
