# Brief B-056: chapter 3's customers and the answer checks (exact-code brief; M5 plan, section 5)

## Goal
Chapter 3 shows recorded AI persona answers for four customers per type. This brief adds the package
`spike/src/persona/`: `select.py` picks the four by the rule fixed in `docs/plans/M5-ai-personas.md` section 5, and
`answer.py` holds the checks each answer must pass. Create the three files exactly as in the diff below. The tests in
`spike/tests/test_persona_select.py` and `spike/tests/test_persona_answer.py` must pass, and all other tests keep
passing. **Do not edit any test.**

## Files to read (only these)
None: the three files are new, created whole from the diff. **Do not open any other file.** Don't `cd`.

## Create exactly these files; change nothing else
```diff
diff --git a/spike/src/persona/__init__.py b/spike/src/persona/__init__.py
new file mode 100644
index 0000000..999e684
--- /dev/null
+++ b/spike/src/persona/__init__.py
@@ -0,0 +1 @@
+"""Chapter 3's AI personas: which recorded answers the site shows, and the checks each answer must pass (M5 plan)."""
diff --git a/spike/src/persona/answer.py b/spike/src/persona/answer.py
new file mode 100644
index 0000000..bb30911
--- /dev/null
+++ b/spike/src/persona/answer.py
@@ -0,0 +1,79 @@
+"""The checks every recorded persona answer must pass before the site shows it (M5 plan, section 5). A failing answer
+is never edited or replaced: the site shows it as left out, with its reason."""
+
+import re
+from collections.abc import Iterable, Mapping
+from typing import Any
+
+PORTUGUESE_LETTERS = frozenset("ãõç")
+OTHER_LANGUAGE_WORDS = frozenset({"não", "entendo", "dinheiro", "isso", "prefiro", "conta", "agora", "está", "você",
+                                  "muito", "pero", "dinero"})
+NONE_WORDS = frozenset({"", "none", "null", "no"})
+TOLERANCE = 0.05
+LEFT_OUT = {
+    "format": "Left out: the answer was incomplete",
+    "gate order": "Left out: the answer contradicted itself",
+    "language": "Left out: not in English",
+    "facts": "Left out: a figure that isn't in its facts",
+    "hand check": "Left out: a fact the card doesn't give",
+}
+_AMOUNT = re.compile(r"(?:EUR|€)\s?(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s?(?:EUR\b|euros?\b|€)", re.IGNORECASE)
+_WORD = re.compile(r"[^\W\d_]+")
+
+
+def euro_amounts(text: str) -> list[float]:
+    """Every euro amount in text ('EUR 1,070', '€100', '100 euros', '1050 EUR'), as numbers."""
+    return [float((a or b).replace(",", "")) for a, b in _AMOUNT.findall(text)]
+
+
+def is_english(thought: str) -> bool:
+    """False if the thought has ã, õ or ç, or two or more of the listed Portuguese/Spanish words."""
+    lowered = thought.lower()
+    if PORTUGUESE_LETTERS & set(lowered):
+        return False
+    return sum(word in OTHER_LANGUAGE_WORDS for word in _WORD.findall(lowered)) < 2
+
+
+def facts_ok(thought: str, sources: Iterable[str]) -> bool:
+    """True if every euro amount in the thought is within 5% of an amount in the sources (card, moment, call script)."""
+    known = [amount for source in sources for amount in euro_amounts(source)]
+    return all(any(abs(said - k) <= TOLERANCE * k for k in known if k > 0) for said in euro_amounts(thought))
+
+
+def has_deal_breaker(answer: Mapping[str, Any]) -> bool:
+    """The answer names a deal-breaker ('none', 'no' and empty mean none)."""
+    value = answer.get("deal_breaker")
+    return isinstance(value, str) and value.strip().lower() not in NONE_WORDS
+
+
+def stopped_at(answer: Mapping[str, Any]) -> str:
+    """Where the persona stopped: 'understanding', 'deal-breaker', 'interest' (not interested) or 'considering'."""
+    if answer.get("understood") is False:
+        return "understanding"
+    if has_deal_breaker(answer):
+        return "deal-breaker"
+    return "considering" if answer.get("interested") is True else "interest"
+
+
+def well_formed(answer: Mapping[str, Any]) -> bool:
+    """understood is a bool, the thought is non-empty text, and an understood answer without a deal-breaker says
+    whether the persona is interested."""
+    thought = answer.get("thought")
+    if not isinstance(answer.get("understood"), bool) or not isinstance(thought, str) or not thought.strip():
+        return False
+    if answer["understood"] and not has_deal_breaker(answer):
+        return isinstance(answer.get("interested"), bool)
+    return True
+
+
+def check(answer: Mapping[str, Any], chain_violations: list[str], sources: Iterable[str]) -> str | None:
+    """The first failing check ('format', 'gate order', 'language', 'facts'), or None if the answer passes all."""
+    if not well_formed(answer):
+        return "format"
+    if chain_violations:
+        return "gate order"
+    if not is_english(answer["thought"]):
+        return "language"
+    if not facts_ok(answer["thought"], sources):
+        return "facts"
+    return None
diff --git a/spike/src/persona/select.py b/spike/src/persona/select.py
new file mode 100644
index 0000000..6e5b091
--- /dev/null
+++ b/spike/src/persona/select.py
@@ -0,0 +1,86 @@
+"""Chapter 3's four customers per type, by the rule fixed in docs/plans/M5-ai-personas.md section 5 before any of the
+recorded answers was read.
+
+1. Start from the 2008-09 customers whose persona answers the 2010 run recorded; remove every customer any pilot used.
+2. Type = the highest membership. 3. Keep the type's POOL most typical (highest membership; ties by lower id).
+4. Among those, the customers nearest the PERCENTILES of the forest's estimate (ties by lower id; each customer once).
+"""
+
+import gzip
+import json
+from collections.abc import Iterable
+from pathlib import Path
+
+import numpy as np
+import pandas as pd
+
+REPO = Path(__file__).resolve().parents[3]
+DECISIONS = REPO / "reports" / "e8" / "decisions_2010_run.jsonl.gz"
+MEMBERSHIPS = REPO / "generated" / "simulator" / "memberships.csv.gz"
+ESTIMATES = REPO / "generated" / "forest" / "oof_predictions.csv.gz"
+PILOTS = REPO / "reports" / "pilots"
+GROUP = "2008-09"
+POOL = 40
+PERCENTILES = (12.5, 37.5, 62.5, 87.5)
+
+
+def recorded_customers(path: Path = DECISIONS) -> list[int]:
+    """The 2008-09 customers with recorded answers, sorted. 2010 rows are never returned."""
+    with gzip.open(path, "rt") as lines:
+        rows = [json.loads(line) for line in lines if line.strip()]
+    return sorted({int(row["customer"]) for row in rows if row["group"] == GROUP})
+
+
+def pilot_files(root: Path = PILOTS) -> list[Path]:
+    """Every pilot's answer file: results.jsonl and part_b.jsonl in each pilot folder."""
+    return sorted([*root.glob("*/results.jsonl"), *root.glob("*/part_b.jsonl")])
+
+
+def pilot_customers(paths: Iterable[Path]) -> set[int]:
+    """Every customer id named in the pilot files (their 'customer' field)."""
+    used: set[int] = set()
+    for path in paths:
+        with path.open() as lines:
+            used.update(int(json.loads(line)["customer"]) for line in lines if line.strip())
+    return used
+
+
+def pick_four(pool: pd.DataFrame) -> list[int]:
+    """From one type's candidates (customer_id, membership, estimate): the POOL most typical, then the customers nearest
+    each percentile of their estimates, in percentile order. Raises ValueError if fewer than len(PERCENTILES)."""
+    if len(pool) < len(PERCENTILES):
+        raise ValueError(f"need at least {len(PERCENTILES)} candidates, got {len(pool)}")
+    typical = pool.sort_values(["membership", "customer_id"], ascending=[False, True]).head(POOL)
+    targets = np.percentile(typical["estimate"].to_numpy(), PERCENTILES)
+    chosen: list[int] = []
+    for target in targets:
+        left = typical[~typical["customer_id"].isin(chosen)]
+        distance = (left["estimate"] - target).abs()
+        best = left.assign(distance=distance).sort_values(["distance", "customer_id"]).iloc[0]
+        chosen.append(int(best["customer_id"]))
+    return chosen
+
+
+def candidates(memberships: pd.DataFrame, estimates: pd.DataFrame, recorded: Iterable[int],
+               used: set[int]) -> pd.DataFrame:
+    """customer_id, type (1-10), membership and estimate for recorded customers no pilot used."""
+    weights = memberships.filter(like="type_").to_numpy()
+    table = pd.DataFrame({"customer_id": memberships["customer_id"].to_numpy(),
+                          "type": weights.argmax(axis=1) + 1, "membership": weights.max(axis=1)})
+    table = table.merge(estimates.rename(columns={"p_yes": "estimate"})[["customer_id", "estimate"]],
+                        on="customer_id", how="inner")
+    keep = set(recorded) - used
+    return table[table["customer_id"].isin(keep)].reset_index(drop=True)
+
+
+def select(memberships: pd.DataFrame, estimates: pd.DataFrame, recorded: Iterable[int],
+           used: set[int]) -> dict[int, list[int]]:
+    """Type (1-10) -> its four customer ids, in percentile order (low to high estimate)."""
+    table = candidates(memberships, estimates, recorded, used)
+    return {t: pick_four(table[table["type"] == t]) for t in range(1, 11)}
+
+
+def load_selection() -> dict[int, list[int]]:
+    """The selection from the committed files."""
+    return select(pd.read_csv(MEMBERSHIPS), pd.read_csv(ESTIMATES), recorded_customers(),
+                  pilot_customers(pilot_files()))
```

## Rules
- Only these three new files.
- **After creating them, run all of these and stop only when that final run passes:**
  `.venv/bin/ruff check spike`, `.venv/bin/python -m mypy spike/src`,
  `.venv/bin/python -m pytest spike/tests/test_persona_select.py spike/tests/test_persona_answer.py -q`.
