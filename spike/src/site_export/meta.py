"""Provenance and fingerprints of the site data: writes site/public/data/v1/meta.json.

Run after the galaxy and types exports. No timestamps, so a re-run gives the same bytes (CI freshness test).
Schema: site/schemas/meta.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.meta
"""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "site" / "public" / "data" / "v1"
OUT = DATA / "meta.json"
CONTRACT = "site-data/v1"
LICENCE = "UCI Bank Marketing (Moro, Cortez and Rita, 2014), CC BY 4.0"
INPUTS = ["data/raw/bank-additional-full.csv", "design/story/galaxy.json", "generated/simulator/memberships.csv.gz",
          "reports/persona_types.json", "generated/spike-v0.9/history.csv.gz", "reports/simulator_pilot.json",
          "reports/e8/decisions_2010_run.jsonl.gz", "reports/e8/cards_2010_run.jsonl.gz",
          "generated/forest/oof_predictions.csv.gz", "reports/m5/hand_check.json"]
PROVENANCE: dict[str, dict[str, str]] = {
    "galaxy": {"n": "real", "scale": "illustrative", "layout": "illustrative", "positions": "illustrative",
               "type_id": "real", "said_yes": "real"},
    "types": {"sampling": "illustrative", "types[].name": "real", "types[].size": "real", "types[].yes_rate": "real",
              "types[].customers[].customer_id": "real", "types[].customers[].galaxy_index": "real",
              "types[].customers[].real.said_yes": "real"},
    "engine": {"n_types": "real", "levels": "synthetic", "cells": "synthetic", "constants": "illustrative",
               "example_offer": "illustrative"},
    "persona": {"recording.model": "illustrative", "recording.card": "illustrative", "recording.recorded": "illustrative",
                "recording.file": "illustrative", "recording.rule": "illustrative", "script": "illustrative",
                "checks.answers": "ai-inferred", "checks.passed": "ai-inferred", "checks.left_out": "ai-inferred",
                "checks.shown": "ai-inferred", "checks.hand_left_out": "ai-inferred", "checks.example": "ai-inferred",
                "types[].customers[].customer_id": "real", "types[].customers[].age": "real",
                "types[].customers[].job": "real", "types[].customers[].marital": "real",
                "types[].customers[].education": "real", "types[].customers[].housing_loan": "real",
                "types[].customers[].personal_loan": "real", "types[].customers[].earlier_campaigns": "real",
                "types[].customers[].estimate": "real",
                "types[].customers[].answers[].moment": "synthetic",
                "types[].customers[].answers[].stopped_at": "ai-inferred",
                "types[].customers[].answers[].thought": "ai-inferred",
                "types[].customers[].answers[].left_out": "ai-inferred"},
}


def sha256(path: Path) -> str:
    """SHA-256 of a file's bytes, as 64 lowercase hex characters."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_meta(data_dir: Path) -> dict[str, Any]:
    """The site-data/v1 meta document for the datasets already written in data_dir."""
    return {
        "contract": CONTRACT,
        "licence": LICENCE,
        "inputs": {name: sha256(REPO / name) for name in INPUTS},
        "datasets": {name: {"file": f"{name}.json",
                             "sha256": sha256(data_dir / f"{name}.json"),
                             "provenance": PROVENANCE[name]}
                     for name in ("galaxy", "types", "engine", "persona")},
    }


def main(argv: list[str]) -> int:
    """Write site/public/data/v1/meta.json (indented JSON, one trailing newline)."""
    OUT.write_text(json.dumps(build_meta(DATA), indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
