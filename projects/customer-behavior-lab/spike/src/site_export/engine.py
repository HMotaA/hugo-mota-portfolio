"""Engine data for the site (chapters 4 and 5): decision A's cell posteriors and constants, and decision B's type rates.

The browser engine (site/src/engine) draws the same futures as spike/src/simulator/engine.py from these Beta
posteriors. Cells come from the synthetic history (generated/spike-v0.9) through the engine's own functions, never
re-derived. Decision B (whom to contact, real data) is the 20 bootstrap forests' standardized rate per type, through
spike/src/simulator/decision_b.type_rates. Schema: site/schemas/engine.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.engine
"""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from spike.src.simulator import decision_b as D
from spike.src.simulator import engine as E
from spike.src.simulator.cells import ACCEPT_KEYS, CALLBACK_KEYS, OPEN_KEYS, cell_tables

REPO = Path(__file__).resolve().parents[3]
HISTORY = REPO / "generated" / "spike-v0.9" / "history.csv.gz"
MEMBERSHIPS = REPO / "generated" / "simulator" / "memberships.csv.gz"
STANDARDIZED = REPO / "generated" / "simulator" / "standardized_forest.csv.gz"
PILOT = REPO / "reports" / "simulator_pilot.json"
OUT = REPO / "site" / "public" / "data" / "v1" / "engine.json"
CONTRACT = "site-data/v1"
EXAMPLE_OFFER = {"timing": "after_payday", "clarity": "plain", "lock_in_months": 3, "rate_pct": 2.0}
KEYS = {"R": OPEN_KEYS, "B": CALLBACK_KEYS, "S": ACCEPT_KEYS}


def cells_doc(post: dict[str, Any]) -> dict[str, Any]:
    """The three cell tables as flat row-major arrays, in the engine's order (type first, then the rate's keys)."""
    out = {}
    for name, keys in KEYS.items():
        alpha = post[name]["alpha"]
        out[name] = {
            "keys": ["type", *keys],
            "shape": [int(n) for n in alpha.shape],
            "alpha": [float(v) for v in alpha.ravel()],
            "beta": [float(v) for v in post[name]["beta"].ravel()],
            "n_w": [float(v) for v in post[name]["n_w"].ravel()],
        }
    return out


def constants_doc(pilot: dict[str, Any], pilot_sha256: str) -> dict[str, Any]:
    """The engine's method constants, with sigma_model read from M1's pilot report."""
    return {
        "n_scenarios": E.N_SCENARIOS,
        "seed": E.SEED,
        "delta": E.DELTA,
        "robust": E.ROBUST,
        "leaning": E.LEANING,
        "thin_n": E.THIN_N,
        "thin_floor_sd": E.THIN_FLOOR_SD,
        "clip": 1e-9,
        "tie_eps": 1e-12,
        "sigma_model": float(pilot["check_1_structural"]["sigma_model"]),
        "sigma_model_source": {"file": "reports/simulator_pilot.json", "sha256": pilot_sha256},
    }


def decision_b_doc(memberships: pd.DataFrame, standardized: pd.DataFrame) -> dict[str, Any]:
    """Decision B's inputs: rates[forest][type] (20 x 10, type 1 first), and the labels' thresholds."""
    rates = D.type_rates(memberships, standardized)
    return {"rates": [[round(float(v), 6) for v in row] for row in rates], "robust": D.ROBUST, "leaning": D.LEANING,
            "source": "generated/simulator/standardized_forest.csv.gz"}


def to_site(history: pd.DataFrame, memberships: pd.DataFrame, pilot_text: str,
            standardized: pd.DataFrame) -> dict[str, Any]:
    """The site-data/v1 engine document."""
    post = E.posterior_arrays(cell_tables(history, memberships))
    levels = {k: [v.item() if hasattr(v, "item") else v for v in post["levels"][k]] for k in ACCEPT_KEYS}
    return {
        "contract": CONTRACT,
        "n_types": int(post["n_types"]),
        "levels": levels,
        "cells": cells_doc(post),
        "constants": constants_doc(json.loads(pilot_text), hashlib.sha256(pilot_text.encode()).hexdigest()),
        "example_offer": EXAMPLE_OFFER,
        "decision_b": decision_b_doc(memberships, standardized),
    }


def main(argv: list[str]) -> int:
    """Write site/public/data/v1/engine.json (compact JSON, one trailing newline)."""
    doc = to_site(pd.read_csv(HISTORY), pd.read_csv(MEMBERSHIPS), PILOT.read_text(), pd.read_csv(STANDARDIZED))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
