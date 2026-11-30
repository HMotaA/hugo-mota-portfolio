"""Acceptance tests for brief B-013a (simulator inputs: persona-type memberships and standardized
forest predictions). Written before implementation; the coder may not edit them."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from spike.src.clean import prepared_data
from spike.src.forest import (
    STANDARD_CAMPAIGN,
    STANDARD_CONTACT,
    bootstrap_predictions,
    feature_frame,
    standardized,
    target,
)
from spike.src.generator.cli import development_block
from spike.src.persona_types import (
    build_persona_types,
    fit_memberships,
    membership_table,
    profile_types,
)
from spike.src.simulator import export as E

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bank-additional-full.csv"
SETTINGS = {"max_depth": 6, "min_samples_leaf": 50, "max_features": 0.3, "class_weight": None}


# ---------- persona-type memberships ----------

@pytest.fixture(scope="module")
def fitted():
    return fit_memberships(prepared_data(RAW), n_types=3, seed=0, n_init=1)


def test_fit_memberships_uses_the_clean_development_block(fitted):
    dev, probs = fitted
    assert len(dev) == 31294
    assert sorted(dev.index) == sorted(development_block(RAW).index)
    assert {"age_band", "never_contacted", "campaign_type"} <= set(dev.columns)
    assert probs.shape == (31294, 3)
    np.testing.assert_allclose(probs.sum(axis=1), 1.0, atol=1e-9)


def test_fit_memberships_orders_types_by_yes_rate(fitted):
    dev, probs = fitted
    y = (dev["y"] == "yes").to_numpy()
    top = probs.argmax(axis=1)
    rates = [y[top == t].mean() for t in range(3)]
    assert rates == sorted(rates)


def test_build_persona_types_is_built_on_fit_memberships(fitted):
    dev, probs = fitted
    report = build_persona_types(prepared_data(RAW), n_types=3, seed=0, n_init=1)
    assert report["dev_rows"] == 31294
    assert report["types"] == profile_types(dev, probs)
    assert report["membership"]["mean_top_probability"] == pytest.approx(float(probs.max(axis=1).mean()))


def test_membership_table_columns_and_order():
    dev = pd.DataFrame({"y": ["no", "yes", "no"]}, index=[5, 2, 9])
    probs = np.array([[0.7, 0.2, 0.1], [0.1, 0.1, 0.8], [0.3, 0.3, 0.4]])
    table = membership_table(dev, probs)
    assert list(table.columns) == ["customer_id", "type_00", "type_01", "type_02"]
    assert table["customer_id"].tolist() == [2, 5, 9]
    assert table.iloc[0, 1:].tolist() == [0.1, 0.1, 0.8]
    assert table.iloc[1, 1:].tolist() == [0.7, 0.2, 0.1]
    assert list(table.index) == [0, 1, 2]


def test_membership_table_names_ten_types_with_two_digits():
    dev = pd.DataFrame({"y": ["no"]}, index=[0])
    table = membership_table(dev, np.full((1, 10), 0.1))
    assert list(table.columns)[-1] == "type_09"


# ---------- standardized forest ----------

@pytest.fixture(scope="module")
def small():
    dev = development_block(RAW).sample(3000, random_state=0).sort_index()
    return feature_frame(dev), target(dev)


def test_standard_constants():
    assert STANDARD_CONTACT == "cellular"
    assert STANDARD_CAMPAIGN == "mass"  # S4 amendment (2026-11-30): 55% of calls, not 7%


def test_standardized_sets_only_contact_and_campaign(small):
    X, _ = small
    before = X.copy()
    Xs = standardized(X)
    pd.testing.assert_frame_equal(X, before)  # input not changed
    assert (Xs["contact"] == "cellular").all() and (Xs["campaign_type"] == "mass").all()
    others = [c for c in X.columns if c not in ("contact", "campaign_type")]
    pd.testing.assert_frame_equal(Xs[others], X[others])
    assert list(Xs.columns) == list(X.columns)


def test_bootstrap_predict_defaults_to_x(small):
    X, y = small
    a = bootstrap_predictions(X, y, SETTINGS, n_trees=20, n_forests=2)
    b = bootstrap_predictions(X, y, SETTINGS, n_trees=20, n_forests=2, X_predict=X)
    np.testing.assert_allclose(a, b, atol=1e-12)


def test_bootstrap_predict_standardized_rows(small):
    X, y = small
    plain = bootstrap_predictions(X, y, SETTINGS, n_trees=20, n_forests=2)
    std = bootstrap_predictions(X, y, SETTINGS, n_trees=20, n_forests=2, X_predict=standardized(X))
    # Same forests, same left-out rows.
    assert (np.isnan(plain) == np.isnan(std)).all()
    # Customers already reached by cellular in a mass campaign get the same prediction.
    same = ((X["contact"] == "cellular") & (X["campaign_type"] == "mass")).to_numpy()
    assert same.any() and (~same).any()
    np.testing.assert_allclose(std[same], plain[same], atol=1e-12)
    # The others are predicted at the standard setting, so some change.
    ok = ~np.isnan(plain[~same, 0])
    assert not np.allclose(std[~same, 0][ok], plain[~same, 0][ok])


def test_bootstrap_predict_rejects_other_rows(small):
    X, y = small
    with pytest.raises(ValueError):
        bootstrap_predictions(X, y, SETTINGS, n_trees=20, n_forests=1, X_predict=X.iloc[:10])


# ---------- export ----------

@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("sim")
    report = tmp / "forest.json"
    report.write_text(json.dumps({"chosen": SETTINGS, "n_trees": 10}))
    out = tmp / "out"
    meta = E.run_export(str(RAW), str(out), str(report), n_types=3, n_init=1, n_forests=2)
    return out, meta


def test_export_meta(exported):
    out, meta = exported
    assert json.loads((out / "meta.json").read_text()) == meta
    assert meta["synthetic"] is False
    assert meta["n_customers"] == 31294
    assert meta["n_types"] == 3 and meta["n_init"] == 1 and meta["n_forests"] == 2
    assert meta["standard"] == {"contact": "cellular", "campaign_type": "mass"}
    assert meta["forest_settings"] == SETTINGS and meta["n_trees"] == 10
    assert len(meta["source_sha256"]) == 64


def test_export_memberships(exported):
    out, _ = exported
    m = pd.read_csv(out / "memberships.csv.gz")
    assert list(m.columns) == ["customer_id", "type_00", "type_01", "type_02"]
    assert m["customer_id"].tolist() == sorted(development_block(RAW).index)
    np.testing.assert_allclose(m.iloc[:, 1:].sum(axis=1), 1.0, atol=1e-9)


def test_export_standardized_forest(exported):
    out, _ = exported
    f = pd.read_csv(out / "standardized_forest.csv.gz")
    m = pd.read_csv(out / "memberships.csv.gz")
    assert list(f.columns) == ["customer_id", "forest_00", "forest_01"]
    assert f["customer_id"].tolist() == m["customer_id"].tolist()
    left_out = f[["forest_00", "forest_01"]].notna().mean()
    assert ((left_out > 0.33) & (left_out < 0.40)).all()  # about 36.8% left out of each bootstrap
    vals = f[["forest_00", "forest_01"]].stack().dropna()
    assert ((vals >= 0) & (vals <= 1)).all()


def test_main_prints_summary(monkeypatch, tmp_path, capsys):
    report = tmp_path / "forest.json"
    report.write_text("{}")
    calls = {}

    def fake(csv, out_dir, forest_report):
        calls["args"] = (csv, out_dir, forest_report)
        return {"n_customers": 7, "n_types": 10, "n_forests": 20}

    monkeypatch.setattr(E, "run_export", fake)
    monkeypatch.setattr(sys, "argv", ["export", "data.csv", "outdir", "--forest-report", str(report)])
    E.main()
    assert calls["args"] == ("data.csv", "outdir", str(report))
    assert capsys.readouterr().out.strip() == (
        "simulator inputs: 7 customers, 10 types, 20 standardized forests -> outdir"
    )


def test_export_never_imports_the_generator_or_sealed():
    code = (
        "import sys, spike.src.simulator.export; "
        "print([m for m in sys.modules if m.startswith('spike.src.generator')])"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]"
    source = (ROOT / "spike" / "src" / "simulator" / "export.py").read_text()
    assert "sealed" not in source.replace("`sealed/`", "")
