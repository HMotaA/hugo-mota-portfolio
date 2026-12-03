"""Chapter 6's data (M6 plan v3, section 3): aggregates only, from committed result files.

- The 2010 challenge (reports/e8/result_2010.json): the three real-data systems by the locked rules. Its type keys count
  from 0; the site counts from 1, so each key gains one.
- The AI layer on 2010 (reports/e8/ai_layer_2010.json): where the personas disagree with the forest, quoted examples,
  and the pre-registered combined score; descriptive.
- The forest on 2008-09 (`held_out`): held-out quality and calibration (reports/forest.json), and E1, the test block opened once
  (reports/e1/result_test_block.json).
- The simulator's checks (reports/simulator_pilot.json).

Schema: site/schemas/evidence.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.evidence
"""

import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[3]
RESULT_2010 = REPO / "reports" / "e8" / "result_2010.json"
AI_LAYER = REPO / "reports" / "e8" / "ai_layer_2010.json"
FOREST = REPO / "reports" / "forest.json"
E1 = REPO / "reports" / "e1" / "result_test_block.json"
SIMULATOR = REPO / "reports" / "simulator_pilot.json"
OUT = REPO / "site" / "public" / "data" / "v1" / "evidence.json"
CONTRACT = "site-data/v1"
REAL_SYSTEMS = ("forest", "types", "forest_types")
MAX_ITEMS = 50


def site_type(key: str) -> int:
    """result_2010.json's 0-based type key as the site's 1-10 numeral."""
    return int(key) + 1


def system_row(name: str, s: dict[str, Any]) -> dict[str, Any]:
    """One real-data system's 2010 result, by the locked rules."""
    level, ranking, per_type = s["level"], s["ranking"], s["per_type"]
    return {"id": name, "predicted": s["predicted_mean"], "gap": level["gap"], "gap_95": level["gap_95"],
            "level_label": level["label"], "auc": ranking["auc"], "auc_95": ranking["auc_95"],
            "auc_passes": ranking["passes"], "spearman": per_type["spearman"],
            "spearman_passes": per_type["spearman_passes"], "median_error": per_type["median_abs_error"],
            "median_error_passes": per_type["median_error_passes"], "log_loss": s["log_loss"],
            "per_type": [{"type_id": site_type(k), "predicted": v} for k, v in sorted(
                per_type["predicted"].items(), key=lambda kv: int(kv[0]))]}


def e8_block(result: dict[str, Any]) -> dict[str, Any]:
    """The 2010 challenge for the three real-data systems."""
    comparison = result["comparison"]
    return {"observed": result["observed_rate"], "n": result["n_customers"],
            "systems": [system_row(name, result["systems"][name]) for name in REAL_SYSTEMS],
            "closest": comparison["lowest_log_loss"],
            "closest_vs_forest": comparison["differences_vs_lowest"]["forest"]["verdict"],
            "types_scored": [{"type_id": site_type(k), "n": v["n"], "observed": v["observed"]}
                             for k, v in sorted(result["types_scored"].items(), key=lambda kv: int(kv[0]))]}


def to_site(result: dict[str, Any], ai: dict[str, Any], forest: dict[str, Any], e1: dict[str, Any],
            simulator: dict[str, Any]) -> dict[str, Any]:
    """The site-data/v1 evidence document."""
    return {
        "contract": CONTRACT,
        "e8": e8_block(result),
        "ai_layer": {"n": ai["n_customers"], "forest_cut": ai["forest_cut"], "persona_cut": ai["persona_cut"],
                     "cells": ai["cells"], "examples": ai["examples"], "hand_left_out": ai["hand_left_out"],
                     "combined": ai["combined"]},
        "held_out": {"auc": forest["held_out"]["auc"],
                   "calibration": [{"predicted": c["predicted"], "observed": c["observed"]}
                                   for c in forest["held_out"]["calibration"]]},
        "e1": {"n": e1["n_customers"], "observed": e1["observed_rate"], "predicted": e1["mean_predicted"],
               "auc": e1["ranking"]["auc"], "auc_95": e1["ranking"]["auc_95"], "auc_passes": e1["ranking"]["passes"],
               "gap": e1["level"]["gap"], "gap_95": e1["level"]["gap_95"], "level_passes": e1["level"]["passes"],
               "calibration": [{"predicted": c["predicted"], "observed": c["observed"], "passes": c["passes"]}
                               for c in e1["calibration"]["deciles"]],
               "calibration_passes": e1["calibration"]["passes"]},
        "simulator": {"checks_passed": bool(simulator["passed"])},
    }


def leaks(node: Any, path: str = "") -> list[str]:
    """Paths that could hold customer data: a customer_id key, an array or object with more than MAX_ITEMS items."""
    found: list[str] = []
    if isinstance(node, dict):
        if len(node) > MAX_ITEMS:
            found.append(f"{path} has {len(node)} keys")
        for key, value in node.items():
            if key == "customer_id":
                found.append(f"{path}/{key}")
            found += leaks(value, f"{path}/{key}")
    elif isinstance(node, list):
        if len(node) > MAX_ITEMS:
            found.append(f"{path} has {len(node)} items")
        for i, value in enumerate(node):
            found += leaks(value, f"{path}/{i}")
    return found


def load_inputs() -> tuple[dict[str, Any], ...]:
    """The five committed result files."""
    return tuple(json.loads(p.read_text()) for p in (RESULT_2010, AI_LAYER, FOREST, E1, SIMULATOR))


def main(argv: list[str]) -> int:
    """Write site/public/data/v1/evidence.json (compact JSON, one trailing newline)."""
    doc = to_site(*load_inputs())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
