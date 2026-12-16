# Brief B-080: E6's runner, part 2: seeds, inputs and the recorded answers (exact-code brief; M7 part B)

## Goal
`reports/e6/run.py` (from B-079) builds E6's cards and arms. This brief adds the rest: the seeds, loading the 2010
run's recorded cards and moments, one recorded answer, and the resumable run of all 660 answers, four at a time. The
tests in `spike/tests/test_e6_run.py` and `spike/tests/test_e6_cards.py` call no model and must pass.
**Do not edit any test.**

## Files to read (only these)
- `reports/e6/run.py`, only to apply the edits. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `site/`, `spike/src/` or `reports/e8/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/reports/e6/run.py b/reports/e6/run.py
index 3c2bf41..0059592 100644
--- a/reports/e6/run.py
+++ b/reports/e6/run.py
@@ -18,9 +18,30 @@ Writes reports/e6/answers.jsonl (committed gzipped once all 660 are recorded).
 Run from the project folder (persona model loaded, ReelSaver idle):  .venv/bin/python reports/e6/run.py
 """
 
+import gzip
+import hashlib
+import json
 import re
+import sys
+import threading
+from concurrent.futures import ThreadPoolExecutor
 from dataclasses import dataclass
-
+from pathlib import Path
+
+HERE = Path(__file__).parent
+REPO = HERE.parents[1]
+sys.path.insert(0, str(REPO))
+sys.path.insert(0, str(REPO / "reports" / "e8" / "persona"))
+import ai_gates_pilot as P
+import pilot_v5 as V5
+
+from spike.src.persona import select as S
+
+E8 = REPO / "reports" / "e8"
+OUT = HERE / "answers.jsonl"
+SCRIPT = ("Phone call from your bank, the agent says: 'Hello, I'm calling about a simple savings option: you put "
+          "aside from 100 euros for 3 months, it earns 2% a year, no fees, and you get it all back at the end. "
+          "Would that interest you?'")
 SEED, RE_ASK_SEED = 20251207, 20261206
 MARITAL = ("single", "married", "divorced")
 TENDENCIES = re.compile(r" What is known about people like you, as general tendencies \(use only what fits your own "
@@ -28,6 +49,7 @@ TENDENCIES = re.compile(r" What is known about people like you, as general tende
 FIRST = re.compile(r"^(You are a real bank customer in Portugal\. You are )(\d+)( years old, )(\w+)(, working as )([\w-]+)")
 NOT_IN_MOMENTS = re.compile(r"\b(\d+ years? old|you are \d+|aged? \d+|wife|husband|partner|spouse|boyfriend|girlfriend)\b",
                             re.IGNORECASE)
+ask = P.ask
 
 
 @dataclass(frozen=True)
@@ -80,3 +102,64 @@ def build_arms(cards: dict[int, str]) -> list[Arm]:
         arms += [Arm(f"marital-{marital}", c, with_marital(card, marital)) for c, card in base.items()
                  if facts(card)[1] in MARITAL and facts(card)[1] != marital]
     return arms
+
+
+def seed(arm: Arm, moment: int) -> int:
+    return (RE_ASK_SEED if arm.arm == "re-ask" else SEED) + arm.customer + moment
+
+
+def load_inputs() -> tuple[dict[int, str], dict[tuple[int, int], str]]:
+    """The 40 customers' recorded cards and their three recorded moments, from the 2010 run's 2008-09 records."""
+    selection = S.load_selection()
+    customers = {c for four in selection.values() for c in four}
+    with gzip.open(E8 / "cards_2010_run.jsonl.gz", "rt") as lines:
+        cards = {c["customer"]: c["card"] for c in map(json.loads, lines)
+                 if c["group"] == "2008-09" and c["customer"] in customers}
+    with gzip.open(E8 / "decisions_2010_run.jsonl.gz", "rt") as lines:
+        moments = {(d["customer"], d["moment"]): d["situation"] for d in map(json.loads, lines)
+                   if d["group"] == "2008-09" and d["customer"] in customers}
+    return cards, moments
+
+
+def answer_one(arm: Arm, moment: int, situation: str) -> dict:
+    """Ask the persona once and return the record to write."""
+    user = f"{situation}\n\nThis arrives:\n{SCRIPT}\n\n{V5.INSTRUCTIONS}"
+    raw, secs = ask(arm.card, user, seed(arm, moment))
+    answer, issues = V5.chain(raw)
+    return {"arm": arm.arm, "customer": arm.customer, "moment": moment, "seed": seed(arm, moment),
+            "card_sha256": hashlib.sha256(arm.card.encode()).hexdigest(), "situation": situation, "raw": raw,
+            "answer": answer, "chain_violations": issues, "model": P.MODEL, "seconds": round(secs, 1)}
+
+
+def main() -> None:
+    cards, moments = load_inputs()
+    assert len(cards) == 40 and len(moments) == 120
+    flagged = [k for k, text in moments.items() if not moment_ok(text)]
+    print(f"{len(flagged)} moments mention an age or a partner", flush=True)
+    assert not flagged, flagged                          # none did when the plan was written; stop if one does
+    arms = build_arms(cards)
+    assert len(arms) * 3 == 660
+    done = set()
+    if OUT.exists():
+        done = {(r["arm"], r["customer"], r["moment"]) for r in map(json.loads, OUT.read_text().splitlines())}
+    P.SCHEMA = V5.SCHEMA
+    todo = [(a, k) for a in arms for k in range(3) if (a.arm, a.customer, k) not in done]
+    print(f"{len(todo)} of 660 answers to record", flush=True)
+    lock = threading.Lock()
+
+    def record(arm: Arm, k: int) -> None:
+        try:
+            rec = answer_one(arm, k, moments[(arm.customer, k)])
+            with lock, OUT.open("a") as f:
+                f.write(json.dumps(rec, default=str) + "\n")
+            print(arm.arm, arm.customer, k, rec["answer"].get("deal_breaker"), f"{rec['seconds']}s", flush=True)
+        except Exception as err:  # noqa: BLE001 (logged; a rerun records it)
+            print(f"FAILED {arm.arm} {arm.customer} {k}: {err!r}", flush=True)
+
+    with ThreadPoolExecutor(4) as pool:
+        for arm, k in todo:
+            pool.submit(record, arm, k)
+
+
+if __name__ == "__main__":
+    main()
```

## Rules
- Only these lines of this one file; small targeted edits (never rewrite the file).
- Never run `reports/e6/run.py`, and never run `lms` or call a model: the tests import the file and call no model.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `.venv/bin/python -m pytest spike/tests/test_e6_run.py spike/tests/test_e6_cards.py -q && .venv/bin/ruff check reports/e6/run.py`
