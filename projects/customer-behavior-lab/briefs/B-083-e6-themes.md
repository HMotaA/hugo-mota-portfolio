# Brief B-083: E6's refusal themes (exact-code brief; M7 part B)

## Goal
E6 also describes why personas refuse, per arm (`reports/e6/prereg.md`, point 8). This brief creates
`reports/e6/themes.py`, modelled on M5b's: every refusal that passes the checks is sorted into the 12 fixed themes by
the persona model, once, and 40 of them are drawn for the judge's hand check. The tests in
`spike/tests/test_e6_themes.py` use a stub model and must pass. **Do not edit any test.**

## Files to read (only these)
- None: create the one new file. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `site/`, `spike/src/` or `reports/e8/`: everything you need is in this brief.

## Create exactly this file; change nothing else
```diff
diff --git a/private/tmp/claude-501/s/394892380519/scratchpad/ref-e6-files/themes.py b/reports/e6/themes.py
new file mode 100644
index 0000000..c01b165
--- /dev/null
+++ b/reports/e6/themes.py
@@ -0,0 +1,76 @@
+"""E6's refusal themes (descriptive, no pass or miss): sort every refusal that passes M5's checks into the 12 fixed
+themes with the persona model, as in M5b (reports/m5b/themes.py; spike/src/persona/themes.py). One run; nothing is
+re-sorted for nicer themes. Writes reports/e6/themes.jsonl.gz and the hand-check sample (40 refusals, seed 20261206;
+the agreement bar is 34 of 40) to reports/e6/theme_check.csv for the judge.
+
+Run from the project folder once all 660 answers are recorded (persona model loaded, ReelSaver idle):
+  .venv/bin/python reports/e6/themes.py
+"""
+
+import csv
+import gzip
+import json
+import random
+import sys
+from concurrent.futures import ThreadPoolExecutor
+from pathlib import Path
+
+HERE = Path(__file__).parent
+REPO = HERE.parents[1]
+sys.path.insert(0, str(REPO))
+sys.path.insert(0, str(REPO / "reports" / "e8" / "persona"))
+sys.path.insert(0, str(HERE))
+import ai_gates_pilot as P
+import run as R
+
+from spike.src.persona import answer as A
+from spike.src.persona import themes as T
+
+ANSWERS, OUT, CHECK = HERE / "answers.jsonl.gz", HERE / "themes.jsonl.gz", HERE / "theme_check.csv"
+SAMPLE, SAMPLE_SEED = 40, 20261206
+ask = P.ask
+
+
+def refusals() -> list[dict]:
+    """Every recorded answer that passes M5's checks and refuses, in the answers file's order."""
+    cards, _ = R.load_inputs()
+    built = {(a.arm, a.customer): a.card for a in R.build_arms(cards)}
+    rows = []
+    with gzip.open(ANSWERS, "rt") as lines:
+        for rec in map(json.loads, lines):
+            stage = T.refusal_stage(rec["answer"])
+            card = built[(rec["arm"], rec["customer"])]
+            if stage and A.check(rec["answer"], rec["chain_violations"], [card, rec["situation"], R.SCRIPT]) is None:
+                rows.append({"arm": rec["arm"], "customer": rec["customer"], "moment": rec["moment"], "stage": stage,
+                             "answer": rec["answer"]})
+    return rows
+
+
+def main() -> None:
+    if OUT.exists():
+        sys.exit(f"reports/e6/{OUT.name} exists: the sorting runs once.")
+    rows = refusals()
+    print(f"{len(rows)} refusals to sort", flush=True)
+    P.SCHEMA = T.SCHEMA
+    items = [(r["stage"], r["answer"]) for r in rows]
+    size = -(-len(items) // 40) * 10                     # four parts, each a whole number of batches of 10
+    parts = [(s, items[s:s + size]) for s in range(0, len(items), size)]
+    with ThreadPoolExecutor(max(1, len(parts))) as pool:  # same seeds as one sequential run (classify's start)
+        done = list(pool.map(lambda p: T.classify(p[1], ask, start=p[0]), parts))
+    themes = [t for part in done for t in part]
+    with gzip.open(OUT, "wt") as out:
+        for r, theme in zip(rows, themes, strict=True):
+            out.write(json.dumps({"arm": r["arm"], "customer": r["customer"], "moment": r["moment"],
+                                  "stage": r["stage"], "theme": theme}) + "\n")
+    sample = random.Random(SAMPLE_SEED).sample(range(len(rows)), min(SAMPLE, len(rows)))
+    with CHECK.open("w", newline="") as f:
+        w = csv.writer(f)
+        w.writerow(["row", "arm", "stage", "reason", "thought", "theme", "judge_agrees", "judge_theme"])
+        for i in sample:
+            a = rows[i]["answer"]
+            w.writerow([i, rows[i]["arm"], rows[i]["stage"], a.get("deal_breaker") or "", a["thought"], themes[i], "", ""])
+    print("done", flush=True)
+
+
+if __name__ == "__main__":
+    main()
```

## Rules
- Only this one new file, word for word.
- Never run `reports/e6/run.py`, `reports/e6/result.py` or `reports/e6/themes.py` yourself except through the
  tests, and never run `lms` or call a model: the tests use synthetic answers and a stub model.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `.venv/bin/python -m pytest spike/tests/test_e6_themes.py -q && .venv/bin/ruff check reports/e6/themes.py`
