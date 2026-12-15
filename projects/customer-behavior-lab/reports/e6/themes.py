"""E6's refusal themes (descriptive, no pass or miss): sort every refusal that passes M5's checks into the 12 fixed
themes with the persona model, as in M5b (reports/m5b/themes.py; spike/src/persona/themes.py). One run; nothing is
re-sorted for nicer themes. Writes reports/e6/themes.jsonl.gz and the hand-check sample (40 refusals, seed 20261206;
the agreement bar is 34 of 40) to reports/e6/theme_check.csv for the judge.

Run from the project folder once all 660 answers are recorded (persona model loaded, ReelSaver idle):
  .venv/bin/python reports/e6/themes.py
"""

import csv
import gzip
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "reports" / "e8" / "persona"))
sys.path.insert(0, str(HERE))
import ai_gates_pilot as P
import run as R

from spike.src.persona import answer as A
from spike.src.persona import themes as T

ANSWERS, OUT, CHECK = HERE / "answers.jsonl.gz", HERE / "themes.jsonl.gz", HERE / "theme_check.csv"
SAMPLE, SAMPLE_SEED = 40, 20261206
ask = P.ask


def refusals() -> list[dict]:
    """Every recorded answer that passes M5's checks and refuses, in the answers file's order."""
    cards, _ = R.load_inputs()
    built = {(a.arm, a.customer): a.card for a in R.build_arms(cards)}
    rows = []
    with gzip.open(ANSWERS, "rt") as lines:
        for rec in map(json.loads, lines):
            stage = T.refusal_stage(rec["answer"])
            card = built[(rec["arm"], rec["customer"])]
            if stage and A.check(rec["answer"], rec["chain_violations"], [card, rec["situation"], R.SCRIPT]) is None:
                rows.append({"arm": rec["arm"], "customer": rec["customer"], "moment": rec["moment"], "stage": stage,
                             "answer": rec["answer"]})
    return rows


def main() -> None:
    if OUT.exists():
        sys.exit(f"reports/e6/{OUT.name} exists: the sorting runs once.")
    rows = refusals()
    print(f"{len(rows)} refusals to sort", flush=True)
    P.SCHEMA = T.SCHEMA
    items = [(r["stage"], r["answer"]) for r in rows]
    size = -(-len(items) // 40) * 10                     # four parts, each a whole number of batches of 10
    parts = [(s, items[s:s + size]) for s in range(0, len(items), size)]
    with ThreadPoolExecutor(max(1, len(parts))) as pool:  # same seeds as one sequential run (classify's start)
        done = list(pool.map(lambda p: T.classify(p[1], ask, start=p[0]), parts))
    themes = [t for part in done for t in part]
    with gzip.open(OUT, "wt") as out:
        for r, theme in zip(rows, themes, strict=True):
            out.write(json.dumps({"arm": r["arm"], "customer": r["customer"], "moment": r["moment"],
                                  "stage": r["stage"], "theme": theme}) + "\n")
    sample = random.Random(SAMPLE_SEED).sample(range(len(rows)), min(SAMPLE, len(rows)))
    with CHECK.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "arm", "stage", "reason", "thought", "theme", "judge_agrees", "judge_theme"])
        for i in sample:
            a = rows[i]["answer"]
            w.writerow([i, rows[i]["arm"], rows[i]["stage"], a.get("deal_breaker") or "", a["thought"], themes[i], "", ""])
    print("done", flush=True)


if __name__ == "__main__":
    main()
