"""M3, computed after (Amendment 3 of docs/prereg-desk.md): D3 for the explainer's first run under the rule as written.

Each attempt-1 answer that fails the schema counts as cause "unclear" with an empty note (the rule's Scorecard). A
cell agrees only when the explainer's cause is visible to the judge or both say unclear (docs/prompts/desk-judge.md);
pass B never saw attempt 1, so "visible" can only hold when the cause equals pass A's. Writes
`results/desk/d3_attempt1.json`. Usage: python scripts/m3_attempt1.py
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("m3_score", ROOT / "scripts" / "m3_score.py")
assert _spec is not None  # noqa: S101 - a script, not a library
assert _spec.loader is not None  # noqa: S101
m3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m3)

ATTEMPT1 = ROOT / "runs/desk-explain/attempt1/explanations.jsonl"
OUT = ROOT / "results/desk/d3_attempt1.json"


def main() -> int:
    """Score attempt 1 against pass A's causes and write the result."""
    blind = {
        r["cell_id"]: r["judge_cause"] for r in map(json.loads, (ROOT / m3.BLIND_FILE).read_text("utf-8").splitlines())
    }
    readings = {
        r["cell_id"]: list(r["readings"].values())
        for r in map(json.loads, (ROOT / m3.DISAGREE_FILE).read_text("utf-8").splitlines())
    }
    rows = []
    for r in map(json.loads, ATTEMPT1.read_text("utf-8").splitlines()):
        cause, note = m3.valid_answer(r["answer"])  # ("unclear", "") when the answer fails the schema
        judge = blind[r["cell_id"]]
        agree = cause == judge  # pass B never judged attempt 1: only the same cause (or both unclear) can agree
        rows.append(
            {
                "cell_id": r["cell_id"],
                "cause": cause,
                "judge_cause": judge,
                "agree": agree,
                "invented": bool(m3.invented_values(note, readings[r["cell_id"]])),
            }
        )
    out = {
        "rule_commit": "35f8a27",
        "label": "computed after (Amendment 3): attempt 1 under the rule as first written",
        "cells": rows,
        "D3": m3.score_explanations(rows, len(blind)),
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out["D3"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
