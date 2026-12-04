"""B-013e3: the simulator pilot CLI (spike/src/checks/cli.py)."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from spike.src.checks import cli
from spike.src.simulator.cells import cell_tables
from spike.src.simulator.engine import run

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def tables():
    """Cell tables from the history of 3,000 customers (every cell present)."""
    history = pd.read_csv(ROOT / "generated/spike-v0.9/history.csv.gz")
    memberships = pd.read_csv(ROOT / "generated/simulator/memberships.csv.gz")
    keep = memberships["customer_id"].head(3000)
    return cell_tables(history[history["customer_id"].isin(keep)], memberships)


def test_scenario_acceptance_shape_and_range(tables):
    A = cli.scenario_acceptance(tables, sigma_model=0.05, n=20)
    assert A.shape == (20, 10, 4, 2, 2, 2, 2)
    assert np.isfinite(A).all() and (A > 0).all() and (A < 1).all()


def test_scenario_acceptance_uses_the_engines_draws(tables):
    """Same seed and sigma: the labels from these draws are the engine's labels."""
    from spike.src.simulator.engine import DECISIONS, decision_values, regret_summary
    A = cli.scenario_acceptance(tables, sigma_model=0.0, n=50, seed=7)
    engine = run(tables, n=50, seed=7, sigma_model=0.0)
    for d in DECISIONS:
        ours = [s["label"] for s in regret_summary(decision_values(A, d))]
        assert ours == [s["label"] for s in engine["decisions"][d]], d


def test_main_writes_the_report_and_sets_the_exit_code(tmp_path, monkeypatch):
    report = {"world": "w", "passed": False, "check_1_structural": {"passed": True},
              "check_2_estimation": {"passed": False}, "check_3_labels": {"passed": True, "calls": []}}
    monkeypatch.setattr(cli, "pilot", lambda world: report)
    out = tmp_path / "pilot.json"
    monkeypatch.setattr(sys, "argv", ["cli", "--world", str(tmp_path), "--out", str(out)])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 1
    assert json.loads(out.read_text()) == report


def test_main_exits_zero_when_every_check_passes(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "pilot", lambda world: {"passed": True, "check_3_labels": {}})
    monkeypatch.setattr(sys, "argv", ["cli", "--world", str(tmp_path), "--out", str(tmp_path / "p.json")])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 0


def test_cli_lives_outside_the_simulator_package():
    assert "checks" in cli.__name__ and "simulator" not in cli.__name__
