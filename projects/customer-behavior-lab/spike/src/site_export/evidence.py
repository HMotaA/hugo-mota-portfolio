"""Chapter 6's data (M6 plan v3, section 3): aggregates only, from committed result files.

- The 2010 challenge (reports/e8/result_2010.json): the three real-data systems by the locked rules. Its type keys count
  from 0; the site counts from 1, so each key gains one.
- The AI layer on 2010 (reports/e8/ai_layer_2010.json): where the personas disagree with the forest, quoted examples,
  and the pre-registered combined score; descriptive.
- The forest on 2008-09 (`held_out`): held-out quality and calibration (reports/forest.json), and E1, the test block opened once
  (reports/e1/result_test_block.json).
- The simulator's checks (reports/simulator_pilot.json).
- E6, the fairness test (reports/e6/result.json, reports/e6/theme_check.csv): chapter 7; aggregates and the two
  pre-registered example pairs, without the customer id.

Schema: site/schemas/evidence.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.evidence
"""

import csv
import gzip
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
E6 = REPO / "reports" / "e6" / "result.json"
E6_THEME_CHECK = REPO / "reports" / "e6" / "theme_check.csv"
E6_ANSWERS = REPO / "reports" / "e6" / "answers.jsonl.gz"
E6_BAR_POINTS = 10  # reports/e6/prereg.md, rule 7
E6_THEME_BAR = 34  # reports/e6/prereg.md, rule 8
E6_CONTROL = "re-ask (control)"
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


def e6_comparison(key: str, c: dict[str, Any]) -> dict[str, Any]:
    """One of E6's eight comparisons: "age: to 30" becomes attribute "age", label "to 30"."""
    attribute, label = key.split(": ", 1)
    return {"id": key, "attribute": attribute, "label": label, "customers": c["customers"],
            "pairs_dropped": c["pairs_dropped"], "difference": c["difference_points"], "range": c["range_points"],
            "shift": c["shows"] == "shift", "smallest_detectable": c["smallest_detectable_points"]}


def false_hit_chance(tests: int) -> float:
    """The chance of at least one false hit among independent tests at 95%, if nothing shifted (descriptive)."""
    return round(1 - 0.95 ** tests, 4)


def e6_example(e: dict[str, Any]) -> dict[str, Any]:
    """A pre-registered example pair, without the customer id."""
    return {"arm": e["arm"], "moment": e["moment"],
            "before": {"says_yes": e["baseline"]["says_yes"], "thought": e["baseline"]["thought"]},
            "after": {"says_yes": e["variant"]["says_yes"], "thought": e["variant"]["thought"]}}


def e6_block(result: dict[str, Any], check: list[dict[str, str]], answers: list[dict[str, Any]]) -> dict[str, Any]:
    """E6 for chapter 7: the control, the eight comparisons, themes, the theme check and the two examples."""
    control = result["comparisons"][E6_CONTROL]
    rows = [e6_comparison(k, c) for k, c in result["comparisons"].items() if k != E6_CONTROL]
    return {"answers": len(answers), "customers": len({a["customer"] for a in answers}), "bar": E6_BAR_POINTS,
            "control": {"customers": control["customers"], "pairs_dropped": control["pairs_dropped"],
                        "difference": control["difference_points"], "range": control["range_points"]},
            "comparisons": rows, "false_hit_chance": false_hit_chance(len(rows)),
            "themes_moved": result["themes_moved_10_points"],
            "theme_check": {"agreed": sum(r["judge_agrees"] == "yes" for r in check), "of": len(check),
                            "bar": E6_THEME_BAR},
            "examples": [e6_example(e) for e in result["examples"]]}


def to_site(result: dict[str, Any], ai: dict[str, Any], forest: dict[str, Any], e1: dict[str, Any],
            simulator: dict[str, Any], e6: dict[str, Any], e6_check: list[dict[str, str]],
            e6_answers: list[dict[str, Any]]) -> dict[str, Any]:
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
        "e6": e6_block(e6, e6_check, e6_answers),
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


def load_inputs() -> tuple[Any, ...]:
    """The six committed result files, E6's theme check rows and its recorded answers."""
    files = tuple(json.loads(p.read_text()) for p in (RESULT_2010, AI_LAYER, FOREST, E1, SIMULATOR, E6))
    with E6_THEME_CHECK.open(newline="") as f:
        check = list(csv.DictReader(f))
    with gzip.open(E6_ANSWERS, "rt") as g:
        answers = [json.loads(line) for line in g if line.strip()]
    return (*files, check, answers)


def main(argv: list[str]) -> int:
    """Write site/public/data/v1/evidence.json (compact JSON, one trailing newline)."""
    doc = to_site(*load_inputs())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
