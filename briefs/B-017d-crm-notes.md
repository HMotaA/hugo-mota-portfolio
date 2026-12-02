# Brief B-017d: synthetic CRM notes (new file notes.py)

## Goal
Spec amendment v0.8: template-based, seeded CRM notes; informative, neutral or misleading. New file: create it with exactly the content in the diff (every line starts with +).
Apply the change below **exactly**; it is the specification. **Do not edit any test.**

## Files to read
- `spike/src/generator/notes.py`
- `spike/tests/test_generator_notes.py`
- **Do not open any other file.** Don't `cd`.

## How to work
Apply each hunk of the diff with a small targeted edit (the edit tool), one at a time. Never rewrite a whole existing file. Lines starting with `-` are removed, `+` added, the rest are context.

## The change
### `spike/src/generator/notes.py`
```diff
--- a/spike/src/generator/notes.py
+++ b/spike/src/generator/notes.py
@@ -0,0 +1,78 @@
+"""Synthetic CRM notes (amendment v0.8): bank-held text that partly reveals a customer's hidden situation.
+
+Template-based and seeded, never written by an AI. Each note is informative (a cue from a category the customer truly
+belongs to), neutral (routine service) or misleading (a cue from a category they don't belong to).
+"""
+
+import numpy as np
+import pandas as pd
+
+from .inputs import customer_rng
+
+NOTE_COLUMNS = ["customer_id", "note_id", "text"]
+SOURCE_COLUMNS = ["customer_id", "note_id", "category", "kind"]
+CATEGORIES = ["structural", "behavioural", "upcoming_expense", "cautious", "open"]
+
+
+def _ordinal(day: int) -> str:
+    """1 -> '1st', 2 -> '2nd', 28 -> '28th'."""
+    suffix = "th" if 11 <= day % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
+    return f"{day}{suffix}"
+
+
+def member_categories(t: pd.Series, n: dict, f: dict) -> list[str]:
+    """The note categories a customer truly belongs to (hidden truth)."""
+    cats = []
+    if t["debt_to_income"] > f["structural_squeeze"] or t["income_eur"] < f["structural_income_eur"]:
+        cats.append("structural")
+    if t["revolving"] and t["late_payments_12m"] >= 1:
+        cats.append("behavioural")
+    if t["liquidity_need"] > n["upcoming_liquidity"]:
+        cats.append("upcoming_expense")
+    if t["caution_tier"] in ("cautious", "ultra cautious"):
+        cats.append("cautious")
+    if t["caution_tier"] in ("open", "impulsive"):
+        cats.append("open")
+    return cats
+
+
+def customer_notes(t: pd.Series, params: dict) -> list[tuple[int, str, str, str]]:
+    """(note_id, text, category, kind) for one customer, drawn from the customer's own 'notes' stream."""
+    n, f = params["notes"], params["traits"]["finance"]
+    rng = customer_rng(int(t["customer_id"]), "notes", params["global_seed"])
+    count = min(n["max"], int(rng.poisson(n["rate"])))
+    members = member_categories(t, n, f)
+    others = [c for c in CATEGORIES if c not in members]
+    payday = "payday" if pd.isna(t["payday_dom"]) else _ordinal(int(t["payday_dom"]))
+    out = []
+    for i in range(count):
+        u = rng.random()
+        if u < n["p_informative"] and members:
+            cat, kind = members[int(rng.integers(len(members)))], "informative"
+        elif u >= n["p_informative"] + n["p_neutral"] and others:
+            cat, kind = others[int(rng.integers(len(others)))], "misleading"
+        else:
+            cat, kind = "neutral", "neutral"
+        pool = n["neutral"] if cat == "neutral" else n["categories"][cat]
+        text = pool[int(rng.integers(len(pool)))].replace("{payday}", payday)
+        out.append((i, text, cat, kind))
+    return out
+
+
+def generate_notes(traits: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
+    """(notes, sources) for every customer: the text a bank holds, and the sealed truth of where each note came from."""
+    notes, sources = [], []
+    for _, t in traits.iterrows():
+        for note_id, text, cat, kind in customer_notes(t, params):
+            notes.append((int(t["customer_id"]), note_id, text))
+            sources.append((int(t["customer_id"]), note_id, cat, kind))
+    return (pd.DataFrame(notes, columns=NOTE_COLUMNS),
+            pd.DataFrame(sources, columns=SOURCE_COLUMNS))
+
+
+def note_features(sources: pd.DataFrame, customer_ids: np.ndarray) -> pd.DataFrame:
+    """Counts of each category a customer's notes point to (informative and misleading alike): the most a perfect
+    reader of the text could learn. Used by the leak alarm."""
+    cues = sources[sources["kind"] != "neutral"]
+    counts = pd.crosstab(cues["customer_id"], cues["category"]).reindex(columns=CATEGORIES, fill_value=0)
+    return counts.reindex(customer_ids, fill_value=0).add_prefix("note_").reset_index(drop=True).astype(float)
```

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_notes.py -q`, `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy spike/src`; all must pass. Other test files change in other briefs; ignore them.
