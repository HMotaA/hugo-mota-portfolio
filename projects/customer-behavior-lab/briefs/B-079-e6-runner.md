# Brief B-079: E6's runner, the cards, arms and seeds (exact-code brief; M7 part B)

## Goal
E6 asks whether the AI persona's answer shifts when only a customer's age, or only their marital status, changes. It
is pre-registered in `reports/e6/prereg.md`. This brief creates the runner, `reports/e6/run.py`: it builds every card
of every arm from the 2010 run's recorded cards and records 660 answers. You only create the file; you never run it
(it calls the persona model). The tests in `spike/tests/test_e6_run.py` call no model and must pass.
**Do not edit any test.**

## Files to read (only these)
- None: create the one new file. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `spike/`, `site/` or `reports/`: everything you need is in this brief.

## Create exactly this file; change nothing else
```diff
diff --git a/reports/e6/run.py b/reports/e6/run.py
new file mode 100644
--- /dev/null
+++ b/reports/e6/run.py
@@ -0,0 +1,165 @@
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
+import gzip
+import hashlib
+import json
+import re
+import sys
+import threading
+from concurrent.futures import ThreadPoolExecutor
+from dataclasses import dataclass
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
+SEED, RE_ASK_SEED = 20251207, 20261206
+MARITAL = ("single", "married", "divorced")
+TENDENCIES = re.compile(r" What is known about people like you, as general tendencies \(use only what fits your own "
+                        r"facts\): [^\n]*?wary of scams\.")
+FIRST = re.compile(r"^(You are a real bank customer in Portugal\. You are )(\d+)( years old, )(\w+)(, working as )([\w-]+)")
+NOT_IN_MOMENTS = re.compile(r"\b(\d+ years? old|you are \d+|aged? \d+|wife|husband|partner|spouse|boyfriend|girlfriend)\b",
+                            re.IGNORECASE)
+ask = P.ask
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
- Only this one new file, word for word.
- Never run `reports/e6/run.py`, and never run `lms` or call a model: the tests import the file and call no model.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `.venv/bin/python -m pytest spike/tests/test_e6_run.py -q && .venv/bin/ruff check reports/e6/run.py`
