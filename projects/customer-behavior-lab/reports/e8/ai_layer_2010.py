"""Chapter 6's AI-layer section (M6 plan v3, section 2b; the owner's framing, 2026-12-03). Descriptive, looked at
after 2010 was opened; not a test and not a ranking of the AI against the forest.

For every 2010 customer: the forest's call (likely at >= 0.5), the persona's lean (accepted, i.e. passed the gate, in
at least 2 of its 3 moments), and what really happened. Writes the four cells, three examples from each of the two
cells where the forest failed and the persona disagreed (the first three by customer id with an answer that passes the
M5 checks, quoting the persona's words from a moment that shows its lean), and the pre-registered combined score.
No customer id and no bank facts leave this script.

Run from the repo root:  .venv/bin/python reports/e8/ai_layer_2010.py
"""

import gzip
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
from spike.src.persona import answer as A  # noqa: E402

CSV = REPO / "data/raw/bank-additional-full.csv"
PRED, META = HERE / "predictions_2010.csv", HERE / "predictions_2010.json"
DECISIONS, CARDS = HERE / "decisions_2010_run.jsonl.gz", HERE / "cards_2010_run.jsonl.gz"
RESULT, OUT = HERE / "result_2010.json", HERE / "ai_layer_2010.json"
SCRIPT = ("Phone call from your bank, the agent says: 'Hello, I'm calling about a simple savings option: you put "
          "aside from 100 euros for 3 months, it earns 2% a year, no fees, and you get it all back at the end. "
          "Would that interest you?'")
FOREST_CUT, PERSONA_CUT, PER_CELL = 0.5, 2 / 3, 3
# The judge's hand check of the quoted examples (M5's rule, plus: the words must not argue against the answer's own
# stage). A left-out example is skipped and the next customer by id is taken; each reason is recorded here.
HAND_LEFT_OUT = {
    39145: "says it would consider the offer, but its words argue against it ('isn't necessary')",
}


def main() -> None:
    meta = json.loads(META.read_text())
    if hashlib.sha256(PRED.read_bytes()).hexdigest() != meta["predictions_sha256"]:
        sys.exit("predictions_2010.csv does not match its recorded SHA-256.")
    p = pd.read_csv(PRED).set_index("customer_id")
    raw = pd.read_csv(CSV, sep=";")
    p["said_yes"] = (raw.loc[p.index, "y"] == "yes").to_numpy()
    p["forest_likely"] = p["forest"] >= FOREST_CUT
    p["persona_yes"] = p["g"] >= PERSONA_CUT - 1e-9
    cells = []
    for likely, said in ((True, False), (False, True), (True, True), (False, False)):
        sub = p[(p.forest_likely == likely) & (p.said_yes == said)]
        disagreed = sub[sub.persona_yes != likely]
        cells.append({"forest_call": "likely" if likely else "unlikely", "outcome": "yes" if said else "no",
                      "n": int(len(sub)), "disagreed": int(len(disagreed))})
    with gzip.open(DECISIONS, "rt") as lines:
        rows = [json.loads(line) for line in lines if line.strip()]
    answers = {(r["customer"], r["moment"]): r for r in rows if r["group"] == "2010"}
    with gzip.open(CARDS, "rt") as lines:
        cards = {c["customer"]: c["card"] for c in map(json.loads, lines) if c["group"] == "2010"}
    examples = []
    for likely, said in ((True, False), (False, True)):
        pool = p[(p.forest_likely == likely) & (p.said_yes == said) & (p.persona_yes != likely)].sort_index()
        found = 0
        for cid, row in pool.iterrows():
            if cid in HAND_LEFT_OUT:
                continue
            for moment in range(3):
                r = answers[(cid, moment)]
                stage = A.stopped_at(r["answer"])               # its words must show the lean against the forest:
                shows_lean = stage != "considering" if likely else stage == "considering"   # a doubt, or a yes
                if shows_lean and A.check(r["answer"], r["chain_violations"], [cards[cid], r["situation"], SCRIPT]) is None:
                    examples.append({"cell": f"{'likely' if likely else 'unlikely'}-{'yes' if said else 'no'}",
                                     "forest_p": round(float(row["forest"]), 3),
                                     "stopped_at": stage, "thought": r["answer"]["thought"]})
                    found += 1
                    break
            if found == PER_CELL:
                break
    result = json.loads(RESULT.read_text())
    out = {"n_customers": int(len(p)), "forest_cut": FOREST_CUT, "persona_cut": "accepted in at least 2 of 3 moments",
           "cells": cells, "examples": examples, "hand_left_out": len(HAND_LEFT_OUT),
           "combined": {"predicted": result["systems"]["forest_ai"]["predicted_mean"], "observed": result["observed_rate"]}}
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(cells), len(examples))


if __name__ == "__main__":
    main()
