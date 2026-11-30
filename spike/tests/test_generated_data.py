"""The committed generated data must match what it was built from (judge-written)."""

import hashlib
import json
from pathlib import Path

import pandas as pd

from spike.src.forest import STANDARD_CAMPAIGN, STANDARD_CONTACT

ROOT = Path(__file__).resolve().parents[2]
GEN = ROOT / "generated"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_synthetic_layer_matches_sealed_params():
    meta = json.loads((GEN / "spike-v0.6" / "meta.json").read_text())
    assert meta["synthetic"] is True
    assert meta["params_sha256"] == sha256(ROOT / "sealed" / "params.json")
    assert meta["n_customers"] == 31294


def test_simulator_inputs_match_source_and_standard():
    meta = json.loads((GEN / "simulator" / "meta.json").read_text())
    assert meta["source_sha256"] == sha256(ROOT / "data" / "raw" / "bank-additional-full.csv")
    assert meta["standard"] == {"contact": STANDARD_CONTACT, "campaign_type": STANDARD_CAMPAIGN}
    assert meta["forest_settings"] == json.loads((ROOT / "reports" / "forest.json").read_text())["chosen"]


def test_all_sets_cover_the_same_customers():
    ids = pd.read_csv(GEN / "simulator" / "memberships.csv.gz")["customer_id"]
    assert len(ids) == 31294
    for path in [GEN / "simulator" / "standardized_forest.csv.gz", GEN / "forest" / "oof_predictions.csv.gz",
                 GEN / "spike-v0.6" / "traits.csv.gz"]:
        other = pd.read_csv(path, usecols=["customer_id"])["customer_id"]
        assert sorted(other) == sorted(ids), path.name


def test_only_current_sets_are_kept():
    assert sorted(p.name for p in GEN.iterdir() if p.is_dir()) == ["forest", "simulator", "spike-v0.6"]
