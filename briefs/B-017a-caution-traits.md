# Brief B-017a: the caution tier (inputs.py and traits.py)

## Goal
Spec amendment v0.8: two new random streams and a caution score per customer (hidden truth with noise, and the version a bank could compute), each with its tier.
Apply the change below **exactly**; it is the specification. **Do not edit any test.**

## Files to read
- `spike/src/generator/inputs.py`
- `spike/src/generator/traits.py`
- `spike/tests/test_generator_traits.py`
- **Do not open any other file.** Don't `cd`.

## How to work
Apply each hunk of the diff with a small targeted edit (the edit tool), one at a time. Never rewrite a whole existing file. Lines starting with `-` are removed, `+` added, the rest are context.

## The change
### `spike/src/generator/inputs.py`
```diff
--- a/spike/src/generator/inputs.py
+++ b/spike/src/generator/inputs.py
@@ -17,7 +17,7 @@
 ]
 
-STREAMS = {"traits": 1, "calendar": 2, "history": 3, "responses": 4, "finance": 5}
+STREAMS = {"traits": 1, "calendar": 2, "history": 3, "responses": 4, "finance": 5, "caution": 6, "notes": 7}
 
-GENERATOR_VERSION = "0.4.0"
+GENERATOR_VERSION = "0.5.0"
```

### `spike/src/generator/traits.py`
```diff
--- a/spike/src/generator/traits.py
+++ b/spike/src/generator/traits.py
@@ -15,4 +15,5 @@
     "mortgage_eur", "personal_loan_eur", "has_card", "revolving", "card_balance_eur", "card_min_payment_eur",
     "debt_to_income", "late_payments_12m", "n_debts", "why_short",
+    "caution", "caution_tier", "caution_visible", "caution_tier_visible",
 ]
 
@@ -202,4 +203,30 @@
 
 
+def _caution_visible(row: Any, revolving: bool, utilisation: float, buffer: float, late: int, c: dict) -> float:
+    """Caution from what a bank can see (amendment v0.8): generation, the real fields that define the persona types,
+    previous campaign success, card spending, savings and late payments. Higher means more cautious."""
+    score = next(v for limit, v in c["age_terms"] if row.age <= limit)
+    if row.job == "retired":
+        score += c["retired"]
+    if row.job in c["manual_jobs"] and row.age >= c["manual_age"]:
+        score += c["manual_45_plus"]
+    if row.marital == "single" and row.education == "university.degree" and row.age < c["young_age"]:
+        score += c["young_single_grad"]
+    if row.poutcome == "success":
+        score += c["previous_success"]
+    if revolving and utilisation > c["big_spender_utilisation"]:
+        score += c["big_spender"]
+    if buffer < c["low_savings_months"]:
+        score += c["low_savings"]
+    if late >= c["late_stress_min"]:
+        score += c["late_stress"]
+    return score
+
+
+def caution_tier(score: float, c: dict) -> str:
+    """Map a caution score to its tier: impulsive, open, balanced, cautious, ultra cautious."""
+    return next(name for limit, name in c["tiers"] if score <= limit)
+
+
 def _digital(u_digital: float, age: int, t: dict) -> bool:
     """Return whether the customer is a digital-native user."""
@@ -277,4 +304,8 @@
     buffer = _buffer(row.age, row.loan, row.default, z_inc, d["e_buffer"], noise_scale, t, revolving, squeeze)
     late = _late_payments(revolving, squeeze, row.default, literacy, f, fd)
+    cp = t["caution"]
+    utilisation = card_balance / (f["card_limit_income_multiple"] * income) if card_balance > 0 else 0.0
+    visible = _caution_visible(row, revolving, utilisation, buffer, late, cp)
+    hidden = visible + cp["noise"] * noise_scale * customer_rng(row.customer_id, "caution", seed).standard_normal()
     is_digital = _digital(d["u_digital"], row.age, t)
     liquidity = _liquidity_need(buffer, row.loan, pay_cal, d["e_liq"], noise_scale, t)
@@ -308,4 +339,8 @@
         "n_debts": int(row.housing == "yes") + int(row.loan == "yes") + int(revolving),
         "why_short": _why_short(buffer, squeeze, income, revolving, late, f),
+        "caution": hidden,
+        "caution_tier": caution_tier(hidden, cp),
+        "caution_visible": visible,
+        "caution_tier_visible": caution_tier(visible, cp),
     }
```

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_traits.py -q`, `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy spike/src`; all must pass. Other test files change in other briefs; ignore them.
