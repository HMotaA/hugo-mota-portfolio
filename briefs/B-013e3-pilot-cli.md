# Brief B-013e3: simulator pilot CLI

## Goal
Create **one new file**, `spike/src/checks/cli.py`, with exactly the code below: it runs checks 1-3 on world v0.9 and writes `reports/simulator_pilot.json`. Don't run the CLI itself (the judge runs it).

Tests: `spike/tests/test_checks_cli.py` (already written). **Do not edit any test. Do not open or change any other file.** Don't `cd`: run every command from the current directory.

## The file `spike/src/checks/cli.py` (write it exactly)
```python
"""Simulator pilot (B-013e3): run checks 1-3 on world v0.9 and write reports/simulator_pilot.json.

Usage (from the repo root): python -m spike.src.checks.cli [--world generated/spike-v0.9] [--out reports/simulator_pilot.json]
Exit code 1 when a check fails or check 3 has no evidence; the report is written either way.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from spike.src.checks.checks import estimation_check, label_check, structural_check
from spike.src.checks.exact import customer_components, exact_tables, states_and_weights
from spike.src.generator.cli import development_block
from spike.src.generator.inputs import load_params, select_inputs
from spike.src.generator.offers import load_offers
from spike.src.simulator.cells import cell_tables
from spike.src.simulator.engine import (
    N_SCENARIOS,
    SEED,
    acceptance,
    draw_cells,
    posterior_arrays,
)

REPO = Path(__file__).resolve().parents[3]


def scenario_acceptance(tables: dict[str, pd.DataFrame], sigma_model: float,
                        n: int = N_SCENARIOS, seed: int = SEED) -> np.ndarray:
    """The engine's draws, in the engine's order (R, B, S), as acceptance A (n, T, C, Tau, K, L, Rt)."""
    post = posterior_arrays(tables)
    rng = np.random.default_rng(seed)
    R = draw_cells(post["R"], rng, n, sigma_model)
    B = draw_cells(post["B"], rng, n, sigma_model)
    S = draw_cells(post["S"], rng, n, sigma_model)
    return acceptance(R, S, B)


def pilot(world: Path) -> dict[str, Any]:
    """All three checks; numpy arrays are left out of the returned report."""
    params, catalogue = load_params(), load_offers()
    inputs = select_inputs(development_block(REPO / "data/raw/bank-additional-full.csv"))
    traits = pd.read_csv(world / "traits.csv.gz")
    history = pd.read_csv(world / "history.csv.gz")
    memberships = pd.read_csv(REPO / "generated/simulator/memberships.csv.gz")
    states, W = states_and_weights(inputs, traits, memberships)
    exact = exact_tables(customer_components(states, catalogue, params), W)
    c1 = structural_check(exact)
    A = scenario_acceptance(cell_tables(history, memberships), c1["sigma_model"])
    c2 = estimation_check(A, exact["truth"])
    c3 = label_check(A, exact["truth"])
    c1.pop("bias")
    return {"world": world.name, "n_customers": len(states), "n_scenarios": int(A.shape[0]),
            "evaluation_month": catalogue["reference_month"],
            "check_1_structural": c1, "check_2_estimation": c2, "check_3_labels": c3,
            "passed": bool(c1["passed"] and c2["passed"] and c3["passed"])}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", default=str(REPO / "generated/spike-v0.9"))
    ap.add_argument("--out", default=str(REPO / "reports/simulator_pilot.json"))
    args = ap.parse_args()
    report = pilot(Path(args.world))
    Path(args.out).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "check_3_labels"}, indent=2))
    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
```

## Rules
- Use the write tool once per file listed above; don't rewrite other files.
- Run `.venv/bin/python -m pytest spike/tests/test_checks_cli.py -q`, `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy --warn-unused-ignores spike/src/checks`; all must pass.
- Reply with a one-line summary.
