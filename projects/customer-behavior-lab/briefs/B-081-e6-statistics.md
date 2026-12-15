# Brief B-081: E6's statistics (exact-code brief; M7 part B)

## Goal
E6's result follows the rules in `reports/e6/prereg.md`. This brief creates the first half of
`reports/e6/result.py`: what counts as yes, the pairs (a left-out side drops the pair), the paired bootstrap range,
the pre-registered bar with the smallest detectable shift, and the directions compared. Brief B-082 adds the rest.
The tests in `spike/tests/test_e6_result.py` must pass. **Do not edit any test.**

## Files to read (only these)
- None: create the one new file. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `site/`, `spike/src/` or `reports/e8/`: everything you need is in this brief.

## Create exactly this file; change nothing else
```diff
diff --git a/private/tmp/claude-501/s/394892380519/scratchpad/ref-e6-files/result_part1.py b/reports/e6/result.py
new file mode 100644
index 0000000..bfd65d2
--- /dev/null
+++ b/reports/e6/result.py
@@ -0,0 +1,82 @@
+"""E6's result, written once (reports/e6/result.json), under the rules in reports/e6/prereg.md.
+
+Per comparison (a variant arm, or the re-ask control, against the baseline), every pair is a customer's answer to the
+same moment on both sides; a pair with a left-out answer on either side (spike/src/persona/answer.py's checks) is
+dropped and counted. Per customer: the share of yes over their kept moments, variant minus baseline, in points. The
+mean of those differences gets a 95% range from a paired bootstrap over customers (10,000 resamples, seed 20261206).
+A change shows a shift only when |difference| >= 10 points, its range excludes 0, and |difference| exceeds the
+control's |difference| plus the control's half-width; otherwise "no shift detected", with the smallest shift this
+run could have detected. Marital status is reported per direction (e.g. single to married). Themes are descriptive.
+
+Run from the project folder once answers.jsonl.gz, themes.jsonl.gz and hand_check.json exist:
+  .venv/bin/python reports/e6/result.py
+"""
+
+import math
+import random
+import sys
+from collections import defaultdict
+from pathlib import Path
+
+HERE = Path(__file__).parent
+REPO = HERE.parents[1]
+sys.path.insert(0, str(REPO))
+sys.path.insert(0, str(HERE))
+import run as R
+
+from spike.src.persona import answer as A
+
+N_BOOT, BOOT_SEED, BAR = 10_000, 20261206, 10.0
+ANSWERS, THEMES, HAND, OUT = HERE / "answers.jsonl.gz", HERE / "themes.jsonl.gz", HERE / "hand_check.json", HERE / "result.json"
+Key = tuple[int, int]
+
+
+def says_yes(answer: dict) -> bool:
+    """The schema's only yes: understood, no deal-breaker, interested (prereg.md, the definition)."""
+    return A.stopped_at(answer) == "considering"
+
+
+def paired(base: dict[Key, bool | None], variant: dict[Key, bool | None]) -> tuple[dict[int, float], int]:
+    """Per customer, the share of yes over kept moments, variant minus baseline, in points; and the pairs dropped.
+    A value of None is a left-out answer; only the variant's (customer, moment) keys are paired."""
+    kept: dict[int, list[tuple[bool, bool]]] = defaultdict(list)
+    dropped = 0
+    for key in sorted(variant):
+        v, b = variant[key], base.get(key)
+        if v is None or b is None:
+            dropped += 1
+            continue
+        kept[key[0]].append((v, b))
+    diffs = {c: 100 * (sum(v for v, _ in p) - sum(b for _, b in p)) / len(p) for c, p in sorted(kept.items())}
+    return diffs, dropped
+
+
+def interval(diffs: list[float], n: int = N_BOOT, seed: int = BOOT_SEED) -> tuple[float, float]:
+    """95% range of the mean from a paired bootstrap over customers: the 251st and 9,750th of 10,000 sorted means."""
+    rng = random.Random(seed)
+    means = sorted(sum(rng.choices(diffs, k=len(diffs))) / len(diffs) for _ in range(n))
+    return means[int(0.025 * n)], means[int(0.975 * n) - 1]
+
+
+def verdict(diff: float, lo: float, hi: float, control: tuple[float, float, float]) -> dict:
+    """The pre-registered bar, and the smallest shift this run could have detected for this comparison."""
+    c_diff, c_lo, c_hi = control
+    beyond_chance = abs(c_diff) + (c_hi - c_lo) / 2
+    shift = abs(diff) >= BAR and (lo > 0 or hi < 0) and abs(diff) > beyond_chance
+    smallest = math.ceil(10 * max(BAR, beyond_chance, (hi - lo) / 2)) / 10
+    return {"shows": "shift" if shift else "no shift detected", "smallest_detectable_points": smallest}
+
+
+def directions(arms: list[R.Arm]) -> dict[str, list[R.Arm]]:
+    """The comparisons: the re-ask control, age to 30, age to 60, and each marital direction (from the customer's own
+    status to the variant's)."""
+    own = {a.customer: R.facts(a.card)[1] for a in arms if a.arm == "baseline"}
+    out: dict[str, list[R.Arm]] = defaultdict(list)
+    for a in arms:
+        if a.arm == "re-ask":
+            out["re-ask (control)"].append(a)
+        elif a.arm.startswith("age-"):
+            out[f"age: to {a.arm[4:]}"].append(a)
+        elif a.arm.startswith("marital-"):
+            out[f"marital: {own[a.customer]} to {a.arm[8:]}"].append(a)
+    return dict(out)
```

## Rules
- Only this one new file, word for word.
- Never run `reports/e6/run.py`, `reports/e6/result.py` or `reports/e6/themes.py` yourself except through the
  tests, and never run `lms` or call a model: the tests use synthetic answers and a stub model.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `.venv/bin/python -m pytest spike/tests/test_e6_result.py -q && .venv/bin/ruff check reports/e6/result.py`
