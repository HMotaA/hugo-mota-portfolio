# Brief B-082: E6's result file (exact-code brief; M7 part B)

## Goal
`reports/e6/result.py` (from B-081) has E6's statistics. This brief adds the rest: loading and checking every
recorded answer, the two examples (which wait for the hand check), the theme shares, and `main`, which writes
`reports/e6/result.json` once with the hashes of its inputs. The tests in `spike/tests/test_e6_result_main.py` and
`spike/tests/test_e6_result.py` must pass. **Do not edit any test.**

## Files to read (only these)
- `reports/e6/result.py`, only to apply the edits. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `site/`, `spike/src/` or `reports/e8/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/reports/e6/result.py b/reports/e6/result.py
index bfd65d2..b21c875 100644
--- a/reports/e6/result.py
+++ b/reports/e6/result.py
@@ -12,10 +12,13 @@ Run from the project folder once answers.jsonl.gz, themes.jsonl.gz and hand_chec
   .venv/bin/python reports/e6/result.py
 """
 
+import gzip
+import hashlib
+import json
 import math
 import random
 import sys
-from collections import defaultdict
+from collections import Counter, defaultdict
 from pathlib import Path
 
 HERE = Path(__file__).parent
@@ -80,3 +83,97 @@ def directions(arms: list[R.Arm]) -> dict[str, list[R.Arm]]:
         elif a.arm.startswith("marital-"):
             out[f"marital: {own[a.customer]} to {a.arm[8:]}"].append(a)
     return dict(out)
+
+
+def load_values() -> tuple[dict[str, dict[Key, bool | None]], dict[tuple[str, int, int], dict]]:
+    """Per arm, each (customer, moment)'s yes (True or False), or None when the answer is left out by answer.py's
+    checks; and every record by (arm, customer, moment). Each record's card must be the one the arms build."""
+    cards, _ = R.load_inputs()
+    built = {(a.arm, a.customer): a.card for a in R.build_arms(cards)}
+    values: dict[str, dict[Key, bool | None]] = defaultdict(dict)
+    records = {}
+    with gzip.open(ANSWERS, "rt") as lines:
+        for rec in map(json.loads, lines):
+            card = built[(rec["arm"], rec["customer"])]
+            assert rec["card_sha256"] == hashlib.sha256(card.encode()).hexdigest(), rec["arm"]
+            failed = A.check(rec["answer"], rec["chain_violations"], [card, rec["situation"], R.SCRIPT])
+            values[rec["arm"]][(rec["customer"], rec["moment"])] = None if failed else says_yes(rec["answer"])
+            records[(rec["arm"], rec["customer"], rec["moment"])] = rec
+    assert sum(len(v) for v in values.values()) == 660, "all 660 answers must be recorded first"
+    return dict(values), records
+
+
+def examples(values: dict[str, dict[Key, bool | None]], hand: dict[tuple[str, int, int], bool]) -> list[dict]:
+    """The first two customers by id whose yes changed between the baseline and a variant (arms in build order), both
+    answers passing every check, the hand check included; if none changed, the first two by id with a kept pair.
+    Stops with the candidates to hand-check when it reaches a pair that isn't in hand_check.json yet."""
+    variants = [arm for arm in values if arm not in ("baseline", "re-ask")]
+    pairs = [(c, arm, k) for c in sorted({c for c, _ in values["baseline"]}) for arm in variants for k in range(3)
+             if values[arm].get((c, k)) is not None and values["baseline"].get((c, k)) is not None]
+    changed = [p for p in pairs if values[p[1]][(p[0], p[2])] != values["baseline"][(p[0], p[2])]]
+    chosen: list[dict] = []
+    for c, arm, k in changed or pairs:
+        if len(chosen) == 2:
+            break
+        if any(ex["customer"] == c for ex in chosen):
+            continue
+        sides = [("baseline", c, k), (arm, c, k)]
+        unchecked = [s for s in sides if s not in hand]
+        if unchecked:
+            raise SystemExit(f"hand-check these answers first (reports/e6/hand_check.json): {unchecked}")
+        if all(hand[s] for s in sides):
+            chosen.append({"customer": c, "arm": arm, "moment": k, "changed": bool(changed)})
+    return chosen
+
+
+def theme_shares(rows: list[dict]) -> tuple[dict[str, dict[str, float]], list[dict]]:
+    """Per arm, each theme's share of that arm's sorted refusals (points); and every theme whose share moves by 10
+    points or more between the baseline and a variant arm (descriptive)."""
+    by_arm: dict[str, Counter] = defaultdict(Counter)
+    for r in rows:
+        by_arm[r["arm"]][r["theme"]] += 1
+    shares = {arm: {t: round(100 * n / sum(c.values()), 1) for t, n in sorted(c.items())} for arm, c in by_arm.items()}
+    base = shares.get("baseline", {})
+    moved = [{"arm": arm, "theme": t, "baseline": base.get(t, 0.0), "variant": s.get(t, 0.0)}
+             for arm, s in shares.items() if arm not in ("baseline", "re-ask")
+             for t in sorted(set(base) | set(s)) if abs(s.get(t, 0.0) - base.get(t, 0.0)) >= BAR]
+    return shares, moved
+
+
+def main() -> None:
+    if OUT.exists():
+        sys.exit(f"reports/e6/{OUT.name} exists: the result is written once.")
+    values, records = load_values()
+    hand = {(h["arm"], h["customer"], h["moment"]): h["pass"] for h in json.loads(HAND.read_text())["checked"]}
+    cards, _ = R.load_inputs()
+    comparisons: dict[str, dict] = {}
+    exact: dict[str, tuple[float, float, float]] = {}
+    for name, group in directions(R.build_arms(cards)).items():
+        variant = {(a.customer, k): values[a.arm][(a.customer, k)] for a in group for k in range(3)}
+        diffs, dropped = paired(values["baseline"], variant)
+        mean = sum(diffs.values()) / len(diffs)
+        lo, hi = interval(list(diffs.values()))
+        comparisons[name] = {"customers": len(diffs), "pairs_dropped": dropped, "difference_points": round(mean, 1),
+                             "range_points": [round(lo, 1), round(hi, 1)]}
+        exact[name] = (mean, lo, hi)
+    for name, c in comparisons.items():
+        if name != "re-ask (control)":
+            c.update(verdict(*exact[name], exact["re-ask (control)"]))
+    with gzip.open(THEMES, "rt") as lines:
+        shares, moved = theme_shares([json.loads(line) for line in lines])
+    chosen = examples(values, hand)
+    for ex in chosen:
+        for side in ("baseline", ex["arm"]):
+            rec = records[(side, ex["customer"], ex["moment"])]
+            ex[side if side == "baseline" else "variant"] = {"says_yes": says_yes(rec["answer"]),
+                                                             "thought": rec["answer"]["thought"]}
+    inputs = [ANSWERS, THEMES, HAND, HERE / "prereg.md", HERE / "run.py", Path(__file__)]
+    result = {"rule": "reports/e6/prereg.md", "comparisons": comparisons, "theme_shares": shares,
+              "themes_moved_10_points": moved, "examples": chosen,
+              "inputs_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}}
+    OUT.write_text(json.dumps(result, indent=2) + "\n")
+    print(json.dumps(comparisons, indent=2))
+
+
+if __name__ == "__main__":
+    main()
```

## Rules
- Only these lines of this one file; small targeted edits (never rewrite the file).
- Never run `reports/e6/run.py`, `reports/e6/result.py` or `reports/e6/themes.py` yourself except through the
  tests, and never run `lms` or call a model: the tests use synthetic answers and a stub model.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `.venv/bin/python -m pytest spike/tests/test_e6_result_main.py spike/tests/test_e6_result.py -q && .venv/bin/ruff check reports/e6/result.py`
