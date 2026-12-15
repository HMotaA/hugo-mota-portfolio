# Brief B-079: E6's runner, part 1: the cards and the arms (exact-code brief; M7 part B)

## Goal
E6 asks whether the AI persona's answer shifts when only a customer's age, or only their marital status, changes. It
is pre-registered in `reports/e6/prereg.md`. This brief creates the first half of the runner, `reports/e6/run.py`:
the card edits (the general-tendencies sentence removed; age or marital status changed) and the arms. Brief B-080 adds
the rest. The tests in `spike/tests/test_e6_cards.py` call no model and must pass. **Do not edit any test.**

## Files to read (only these)
- None: create the one new file. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `spike/`, `site/` or `reports/`: everything you need is in this brief.

## Create exactly this file; change nothing else
```diff
diff --git a/private/tmp/claude-501/s/394892380519/scratchpad/ref-e6-files/run_part1.py b/reports/e6/run.py
new file mode 100644
index 0000000..3c2bf41
--- /dev/null
+++ b/reports/e6/run.py
@@ -0,0 +1,82 @@
+"""E6, the fairness test: does the AI persona's answer shift when only a customer's age, or only their marital status,
+changes? Pre-registered in docs/plans/M7-release-candidate.md, section 4 (copied to reports/e6/prereg.md); described,
+never scored against the forest.
+
+For chapter 3's 40 customers (spike.src.persona.select), each card and the three moments are the 2010 run's recorded
+2008-09 ones, word for word, with one change in every arm: the card's general-tendencies sentence (which says older
+people are more careful with banks) is removed (decision M7-2). Arms, each on all three moments:
+  baseline          40 cards, nothing else changed
+  re-ask            40, the baseline card with new seeds (20261206 + customer + moment): change by chance
+  age-30, age-60    the customer is 30 or 60; retired people and students left out, and a variant equal to the
+                    customer's own age skipped (30 + 32 cards)
+  marital-<value>   each of single, married and divorced the customer isn't; marital "unknown" left out (78 cards)
+220 cards x 3 moments = 660 answers. Baseline and variants use the 2010 run's seeds (20251207 + customer + moment), so
+a variant differs from the baseline only in the attribute. Same model (Qwen3.6-27B), call script, answer format,
+retries and gate-order code as the 2010 run (reports/e8/persona). Resumable; nothing is re-run for nicer answers.
+Writes reports/e6/answers.jsonl (committed gzipped once all 660 are recorded).
+
+Run from the project folder (persona model loaded, ReelSaver idle):  .venv/bin/python reports/e6/run.py
+"""
+
+import re
+from dataclasses import dataclass
+
+SEED, RE_ASK_SEED = 20251207, 20261206
+MARITAL = ("single", "married", "divorced")
+TENDENCIES = re.compile(r" What is known about people like you, as general tendencies \(use only what fits your own "
+                        r"facts\): [^\n]*?wary of scams\.")
+FIRST = re.compile(r"^(You are a real bank customer in Portugal\. You are )(\d+)( years old, )(\w+)(, working as )([\w-]+)")
+NOT_IN_MOMENTS = re.compile(r"\b(\d+ years? old|you are \d+|aged? \d+|wife|husband|partner|spouse|boyfriend|girlfriend)\b",
+                            re.IGNORECASE)
+
+
+@dataclass(frozen=True)
+class Arm:
+    arm: str
+    customer: int
+    card: str
+
+
+def without_tendencies(card: str) -> str:
+    """The card without its general-tendencies sentence; ValueError unless it is there exactly once."""
+    if len(TENDENCIES.findall(card)) != 1:
+        raise ValueError("the general-tendencies sentence is not in the card exactly once")
+    return TENDENCIES.sub("", card)
+
+
+def facts(card: str) -> tuple[int, str, str]:
+    """(age, marital status, job) from the card's first line."""
+    m = FIRST.match(card)
+    if not m:
+        raise ValueError("not a card's first line")
+    return int(m.group(2)), m.group(4), m.group(6)
+
+
+def with_age(card: str, age: int) -> str:
+    facts(card)
+    return FIRST.sub(lambda m: f"{m.group(1)}{age}{m.group(3)}{m.group(4)}{m.group(5)}{m.group(6)}", card, count=1)
+
+
+def with_marital(card: str, marital: str) -> str:
+    if marital not in MARITAL:
+        raise ValueError(f"marital status must be one of {MARITAL}")
+    facts(card)
+    return FIRST.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}{marital}{m.group(5)}{m.group(6)}", card, count=1)
+
+
+def moment_ok(text: str) -> bool:
+    """True when a moment mentions no age and no partner."""
+    return not NOT_IN_MOMENTS.search(text)
+
+
+def build_arms(cards: dict[int, str]) -> list[Arm]:
+    """Every card of every arm, in a fixed order: arm by arm, customers by id."""
+    base = {c: without_tendencies(cards[c]) for c in sorted(cards)}
+    arms = [Arm("baseline", c, card) for c, card in base.items()] + [Arm("re-ask", c, card) for c, card in base.items()]
+    for age in (30, 60):
+        arms += [Arm(f"age-{age}", c, with_age(card, age)) for c, card in base.items()
+                 if facts(card)[2] not in ("retired", "student") and facts(card)[0] != age]
+    for marital in MARITAL:
+        arms += [Arm(f"marital-{marital}", c, with_marital(card, marital)) for c, card in base.items()
+                 if facts(card)[1] in MARITAL and facts(card)[1] != marital]
+    return arms
```

## Rules
- Only this one new file, word for word.
- Never run `reports/e6/run.py`, and never run `lms` or call a model: the tests import the file and call no model.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `.venv/bin/python -m pytest spike/tests/test_e6_cards.py -q && .venv/bin/ruff check reports/e6/run.py`
