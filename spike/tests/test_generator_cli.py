"""Acceptance tests for brief B-008 (leak alarm and the command-line run).
Written before implementation; the coder may not edit them."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from spike.src.generator.cli import development_block, run
from spike.src.generator.inputs import load_params, require_synthetic, select_inputs
from spike.src.generator.leak import (
    HARD_CATEGORICAL,
    HARD_NUMERIC,
    N_FOLDS,
    SOFT_CATEGORICAL,
    SOFT_NUMERIC,
    hard_features,
    leak_alarm,
    soft_features,
)
from spike.src.generator.traits import generate_traits

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bank-additional-full.csv"


@pytest.fixture(scope="module")
def dev() -> pd.DataFrame:
    return development_block(RAW)


@pytest.fixture(scope="module")
def small(dev):
    part = dev.sample(3000, random_state=0).sort_index()  # random: the first rows are one month, few yes
    inputs = select_inputs(part)
    return part, inputs, generate_traits(inputs, load_params())


# ---------- development block ----------

def test_development_block_is_2008_09_dev_only(dev):
    assert len(dev) == 31294  # 2008-09 development block after removing exact duplicates
    assert set(dev["year"]) <= {2008, 2009}
    assert dev.index.is_monotonic_increasing


# ---------- features and leak alarm ----------

def test_feature_lists():
    assert HARD_CATEGORICAL == ["job", "marital", "education", "default", "housing", "loan", "poutcome"]
    assert HARD_NUMERIC == ["age", "previous", "never_contacted"]
    # v0.8: every synthetic attribute is tested (the v0.7 financial background had been left out; corrected)
    assert SOFT_NUMERIC == ["income_eur", "buffer_months", "digital", "literacy", "liquidity_need", "trust",
                            "app_logins_month", "payday_dom",
                            "mortgage_eur", "personal_loan_eur", "has_card", "revolving", "card_balance_eur",
                            "card_min_payment_eur", "debt_to_income", "late_payments_12m", "n_debts",
                            "caution", "caution_visible"]
    assert SOFT_CATEGORICAL == ["pay_calendar", "active_hours", "why_short", "caution_tier", "caution_tier_visible"]
    assert N_FOLDS == 5


def test_features_are_numeric_and_aligned(small):
    _, inputs, traits = small
    hard, soft = hard_features(inputs), soft_features(traits)
    assert len(hard) == len(soft) == 3000
    assert list(hard.index) == list(range(3000)) and list(soft.index) == list(range(3000))
    for frame in (hard, soft):
        assert all(np.issubdtype(t, np.floating) for t in frame.dtypes)
        assert not frame.isna().any().any()
    assert "y" not in hard.columns and not any(c.startswith("y_") for c in hard.columns)
    assert any(c.startswith("pay_calendar_") for c in soft.columns)
    assert (soft.loc[traits["payday_dom"].isna().to_numpy(), "payday_dom"] == -1.0).all()


def test_leak_alarm_structure_and_no_leak(small):
    part, inputs, traits = small
    r = leak_alarm(inputs, traits, (part["y"] == "yes").to_numpy(), seed=0)
    assert set(r) == {"auc_hard", "auc_hard_soft", "mean_difference", "lo_95", "hi_95", "passed"}
    assert len(r["auc_hard"]) == len(r["auc_hard_soft"]) == 5
    assert all(0.4 < a < 0.9 for a in r["auc_hard"] + r["auc_hard_soft"])
    assert r["lo_95"] <= r["mean_difference"] <= r["hi_95"]
    assert r["passed"] is True  # synthetic soft data must not improve the real yes/no


@pytest.mark.parametrize("share", [1.0, 0.3])
def test_leak_alarm_fires_on_a_planted_leak(small, share):
    """Plant the real outcome in a 'soft' column for a share of customers: the alarm must fire."""
    part, inputs, traits = small
    y = (part["y"] == "yes").to_numpy()
    rng = np.random.default_rng(0)
    leaky = traits.copy()
    leaky["trust"] = np.where(rng.random(len(y)) < share, y.astype(float), rng.random(len(y)))
    r = leak_alarm(inputs, leaky, y, seed=0)
    assert r["passed"] is False and r["lo_95"] > 0


# ---------- command-line run ----------

def test_run_writes_everything(tmp_path):
    out, reports, sealed = tmp_path / "gen", tmp_path / "reports", tmp_path / "sealed" / "known_effects.json"
    passed, public = run(RAW, out, reports, sealed, limit=1500)
    assert isinstance(passed, bool)
    for name in ("traits.csv.gz", "history.csv.gz", "responses.csv.gz", "meta.json"):
        assert (out / name).exists()
    meta = require_synthetic(out)
    assert meta["n_customers"] == 1500
    assert len(pd.read_csv(out / "responses.csv.gz")) == 1500 * 64
    assert len(pd.read_csv(out / "history.csv.gz")) == 1500 * 32
    checks = json.loads((reports / "generator_checks.json").read_text())
    assert checks == public
    assert set(checks) == {"params_sha256", "n_customers", "recoverability", "leak_alarm"}
    assert checks["params_sha256"] == meta["params_sha256"]
    assert set(checks["leak_alarm"]) == {"passed", "lo_95", "hi_95"}
    for row in checks["recoverability"].values():
        assert not any(isinstance(v, float) for v in row.values())  # no effect sizes in public reports
    known = json.loads(sealed.read_text())
    assert set(known) == {"params_sha256", "switch_off", "contrasts"}
    assert "exact" in known["contrasts"]["P1"] and "effect_pp" in known["switch_off"]["P2"]


def test_cli_exit_code_and_message(tmp_path):
    cmd = [sys.executable, "-m", "spike.src.generator.cli", str(RAW), str(tmp_path / "gen"),
           "--reports", str(tmp_path / "rep"), "--known-effects", str(tmp_path / "ke.json"), "--limit", "800"]
    done = subprocess.run(cmd, check=False, cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert done.returncode in (0, 1)
    assert done.stdout.startswith("generated 800 customers; checks ")
    assert ("PASSED" in done.stdout) == (done.returncode == 0)
