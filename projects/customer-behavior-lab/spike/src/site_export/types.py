"""Persona types for the site (chapter 2): each type with 100 real customers, stratified by their real outcome.

Inputs: generated/simulator/memberships.csv.gz (who belongs to which type; row i = galaxy point i),
reports/persona_types.json (sizes and yes-rates) and the real outcomes in data/raw/bank-additional-full.csv.
Schema: site/schemas/types.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.types
"""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
MEMBERSHIPS = REPO / "generated" / "simulator" / "memberships.csv.gz"
REPORT = REPO / "reports" / "persona_types.json"
RAW = REPO / "data" / "raw" / "bank-additional-full.csv"
OUT = REPO / "site" / "public" / "data" / "v1" / "types.json"
CONTRACT = "site-data/v1"
SEED = 20261202
PER_TYPE = 100
NAMES = ["Older manual workers", "Young manual workers", "Service workers", "Technicians", "Missing-data group",
         "Married graduates", "Young single graduates", "Young singles", "Retirees", "Previous responders"]
RULE = ("For each type, 100 real customers whose highest membership is that type, drawn at random (seed 20261202): "
        "exactly round(100 x the type's yes-rate) who said yes and the rest who did not, so the filled figures match "
        "the printed rate. Shown in customer order.")


def load_inputs() -> tuple[np.ndarray, np.ndarray, np.ndarray, list[dict[str, Any]]]:
    """Customer ids, main type index 0-9 and real outcome (0/1) per memberships row, and the report's types."""
    memberships = pd.read_csv(MEMBERSHIPS)
    ids = memberships["customer_id"].to_numpy()
    main_type = memberships.filter(like="type_").to_numpy().argmax(axis=1)
    raw = pd.read_csv(RAW, sep=";", usecols=["y"])
    said_yes = (raw.loc[ids, "y"] == "yes").to_numpy().astype(np.uint8)
    return ids, main_type, said_yes, json.loads(REPORT.read_text())["types"]


def yes_count(rate: float) -> int:
    """How many of the 100 said yes: round half up, so 0.0543 -> 5 and 0.5478 -> 55."""
    return int(np.floor(PER_TYPE * rate + 0.5))


def sample_type(rows_yes: np.ndarray, rows_no: np.ndarray, k_yes: int, rng: np.random.Generator) -> np.ndarray:
    """Draw k_yes rows from rows_yes and PER_TYPE - k_yes from rows_no (in that order, no replacement); sorted."""
    picked_yes = rng.choice(rows_yes, size=k_yes, replace=False)
    picked_no = rng.choice(rows_no, size=PER_TYPE - k_yes, replace=False)
    return np.sort(np.concatenate([picked_yes, picked_no]))


def to_site(ids: np.ndarray, main_type: np.ndarray, said_yes: np.ndarray,
            report: list[dict[str, Any]]) -> dict[str, Any]:
    """The site-data/v1 types document."""
    rng = np.random.default_rng(SEED)
    types_list = []
    for t in range(10):
        if report[t]["type"] != t:
            raise ValueError(f"Report type mismatch at position {t}: expected {t}, got {report[t]['type']}")
        rows = np.flatnonzero(main_type == t)
        if len(rows) != report[t]["size"]:
            raise ValueError(
                f"Type {t + 1} size mismatch: computed {len(rows)}, report says {report[t]['size']}"
            )
        picked = sample_type(
            rows[said_yes[rows] == 1],
            rows[said_yes[rows] == 0],
            yes_count(report[t]["yes_rate"]),
            rng,
        )
        types_list.append({
            "type_id": t + 1,
            "name": NAMES[t],
            "size": int(report[t]["size"]),
            "yes_rate": float(report[t]["yes_rate"]),
            "customers": [
                {
                    "customer_id": int(ids[r]),
                    "galaxy_index": int(r),
                    "real": {"said_yes": bool(said_yes[r])},
                }
                for r in picked
            ],
        })
    return {"contract": CONTRACT, "sampling": {"seed": SEED, "rule": RULE}, "types": types_list}


def main(argv: list[str]) -> int:
    """Write site/public/data/v1/types.json (compact JSON, one trailing newline)."""
    doc = to_site(*load_inputs())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
