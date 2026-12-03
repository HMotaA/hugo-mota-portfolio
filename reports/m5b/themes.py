"""M5b section 5: sort every recorded 2008-09 refusal into the 12 themes, with the persona model (approved M5b-5).

Refusals: the example-call answers of the 2010 run's 2008-09 customers that pass M5's checks (failing answers are left
out, as on chapter 3), and the four recorded calls of reports/m5b/calls.jsonl.gz, kept apart by their `source`. One run;
nothing re-sorted for nicer themes. Writes reports/m5b/themes.jsonl.gz and the hand-check sample (40 rows, seed
20261203) to reports/m5b/theme_check.csv for the judge.

Run from the repo root (persona model loaded, ReelSaver idle):  .venv/bin/python reports/m5b/themes.py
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
import ai_gates_pilot as P  # noqa: E402

from spike.src.persona import answer as A  # noqa: E402
from spike.src.persona import themes as T  # noqa: E402

E8 = REPO / "reports" / "e8"
CALLS = HERE / "calls.jsonl.gz"
OUT, CHECK = HERE / "themes.jsonl.gz", HERE / "theme_check.csv"
SCRIPT = ("Phone call from your bank, the agent says: 'Hello, I'm calling about a simple savings option: you put "
          "aside from 100 euros for 3 months, it earns 2% a year, no fees, and you get it all back at the end. "
          "Would that interest you?'")


def main() -> None:
    if OUT.exists():
        sys.exit(f"{OUT.relative_to(REPO)} exists: the sorting runs once.")
    with gzip.open(E8 / "cards_2010_run.jsonl.gz", "rt") as lines:
        cards = {c["customer"]: c["card"] for c in map(json.loads, lines) if c["group"] == "2008-09"}
    rows = []
    with gzip.open(E8 / "decisions_2010_run.jsonl.gz", "rt") as lines:
        for d in map(json.loads, lines):
            if d["group"] != "2008-09":
                continue
            stage = T.refusal_stage(d["answer"])
            if stage and A.check(d["answer"], d["chain_violations"], [cards[d["customer"]], d["situation"], SCRIPT]) is None:
                rows.append({"source": "example", "customer": d["customer"], "moment": d["moment"], "stage": stage,
                             "answer": d["answer"]})
    with gzip.open(CALLS, "rt") as lines:
        recorded = [json.loads(line) for line in lines if line.strip()]
    for r in recorded:
        stage = T.refusal_stage(r["answer"])
        if stage and A.check(r["answer"], r["chain_violations"], [cards[r["customer"]], r["situation"], r["text"]]) is None:
            rows.append({"source": r["call"], "customer": r["customer"], "moment": r["moment"], "stage": stage,
                         "answer": r["answer"]})
    print(f"{len(rows)} refusals to sort", flush=True)
    P.SCHEMA = T.SCHEMA
    items = [(r["stage"], r["answer"]) for r in rows]
    size = -(-len(items) // 40) * 10                     # four parts, each a whole number of batches of 10
    parts = [(s, items[s:s + size]) for s in range(0, len(items), size)]
    with ThreadPoolExecutor(len(parts)) as pool:          # same seeds as one sequential run (classify's start)
        done = list(pool.map(lambda p: T.classify(p[1], P.ask, start=p[0]), parts))
    themes = [t for part in done for t in part]
    with gzip.open(OUT, "wt") as out:
        for r, theme in zip(rows, themes, strict=True):
            out.write(json.dumps({"source": r["source"], "customer": r["customer"], "moment": r["moment"],
                                  "stage": r["stage"], "theme": theme}) + "\n")
    sample = random.Random(20261203).sample(range(len(rows)), 40)
    with CHECK.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["row", "source", "stage", "reason", "thought", "theme", "judge_agrees", "judge_theme"])
        for i in sample:
            a = rows[i]["answer"]
            w.writerow([i, rows[i]["source"], rows[i]["stage"], a.get("deal_breaker") or "", a["thought"], themes[i], "", ""])
    print("done", flush=True)


if __name__ == "__main__":
    main()
