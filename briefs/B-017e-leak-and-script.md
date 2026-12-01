# Brief B-017e: the complete leak alarm and the notes in the generator script (leak.py and cli.py)

## Goal
Spec amendment v0.8: the leak alarm tests every synthetic attribute and what the notes reveal; the generator script writes notes.csv.gz and note_sources.csv.gz.
Apply the change below **exactly**; it is the specification. **Do not edit any test.**

## Files to read
- `spike/src/generator/leak.py`
- `spike/src/generator/cli.py`
- `spike/tests/test_generator_cli.py`
- **Do not open any other file.** Don't `cd`.

## How to work
Apply each hunk of the diff with a small targeted edit (the edit tool), one at a time. Never rewrite a whole existing file. Lines starting with `-` are removed, `+` added, the rest are context.

## The change
### `spike/src/generator/leak.py`
```diff
--- a/spike/src/generator/leak.py
+++ b/spike/src/generator/leak.py
@@ -14,6 +14,10 @@
 HARD_NUMERIC: list[str] = ["age", "previous", "never_contacted"]
 SOFT_NUMERIC: list[str] = ["income_eur", "buffer_months", "digital", "literacy", "liquidity_need", "trust",
-                            "app_logins_month", "payday_dom"]
-SOFT_CATEGORICAL: list[str] = ["pay_calendar", "active_hours"]
+                            "app_logins_month", "payday_dom",
+                            # v0.7 financial background and v0.8 caution: every synthetic attribute is tested
+                            "mortgage_eur", "personal_loan_eur", "has_card", "revolving", "card_balance_eur",
+                            "card_min_payment_eur", "debt_to_income", "late_payments_12m", "n_debts",
+                            "caution", "caution_visible"]
+SOFT_CATEGORICAL: list[str] = ["pay_calendar", "active_hours", "why_short", "caution_tier", "caution_tier_visible"]
 N_FOLDS: int = 5
 
@@ -45,8 +49,11 @@
 def leak_alarm(
     inputs: pd.DataFrame, traits: pd.DataFrame, y: np.ndarray, seed: int = 0,
+    note_counts: pd.DataFrame | None = None,
 ) -> dict[str, Any]:
-    """Run cross-validated leak check comparing hard-only vs. hard+soft AUC."""
+    """Run cross-validated leak check comparing hard-only vs. hard+soft AUC. Soft includes every synthetic trait and,
+    when given, what the CRM notes reveal (counts per category)."""
     hard = hard_features(inputs)
-    both = pd.concat([hard, soft_features(traits)], axis=1).reset_index(drop=True)
+    parts = [hard, soft_features(traits)] + ([note_counts.reset_index(drop=True)] if note_counts is not None else [])
+    both = pd.concat(parts, axis=1).reset_index(drop=True)
     y_int = y.astype(int)
```

### `spike/src/generator/cli.py`
```diff
--- a/spike/src/generator/cli.py
+++ b/spike/src/generator/cli.py
@@ -24,4 +24,5 @@
 from .inputs import SEALED_PARAMS, load_params, select_inputs, write_meta
 from .leak import leak_alarm
+from .notes import generate_notes, note_features
 from .offers import load_offers
 from .sampling import generate_history, generate_responses
@@ -57,6 +58,8 @@
     out_path = Path(out_dir)
     out_path.mkdir(parents=True, exist_ok=True)
+    notes, note_sources = generate_notes(traits, params)
     for name, frame in [("traits.csv.gz", traits), ("history.csv.gz", history),
-                         ("responses.csv.gz", responses)]:
+                         ("responses.csv.gz", responses), ("notes.csv.gz", notes),
+                         ("note_sources.csv.gz", note_sources)]:
         frame.to_csv(str(out_path / name), index=False)
 
@@ -66,5 +69,6 @@
     results = recoverability(add_flags(history, history_exact(states, catalogue, params), inputs, traits, params))
     effects = switch_off_effects(states, catalogue, params)
-    leak = leak_alarm(inputs, traits, (dev["y"] == "yes").to_numpy())
+    leak = leak_alarm(inputs, traits, (dev["y"] == "yes").to_numpy(),
+                      note_counts=note_features(note_sources, traits["customer_id"].to_numpy()))
 
     Path(known_effects_path).parent.mkdir(parents=True, exist_ok=True)
```

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_cli.py -q`, `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy spike/src`; all must pass. Other test files change in other briefs; ignore them.
