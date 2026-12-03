# Brief B-069: chapter 3's data gains the four calls and the refusals' themes (exact-code brief; M5b plan, sections 4-5)

## Goal
Two recorded datasets are in (`reports/m5b/`): 480 answers to the same call asked again and three one-change calls,
and every 2008-09 refusal sorted into the rejection map's 12 themes. This brief adds `spike/src/persona/themes.py`
(the themes, their levers and families, and the sorting, with the model call passed in) and extends the export
`spike/src/site_export/persona.py`: each shown customer gains its three answers per call (checked, and left out with
their reason when they fail, including the judge's hand check), each type gains its refusals by theme, and the
document gains the calls' texts and their refusals. `meta.py` lists the new inputs and provenance. The judge has
written the schema and the tests.

Apply exactly the diff below, then generate the data and types. The tests in `spike/tests/test_persona_themes.py`,
`test_site_persona.py`, `test_site_meta.py` and `test_site_cli.py` must pass, and all other tests keep passing.
**Do not edit any test or schema.**

## Files to read (only these)
- `spike/src/site_export/persona.py`, `spike/src/site_export/meta.py`, only to apply the edits; `themes.py` is new,
  created whole from the diff. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/spike/src/persona/themes.py b/spike/src/persona/themes.py
new file mode 100644
index 0000000..8b45aab
--- /dev/null
+++ b/spike/src/persona/themes.py
@@ -0,0 +1,98 @@
+"""Why the personas refuse (M5b plan, section 5): each refusal sorted into one of 12 fixed themes, each theme with the
+lever that might answer it (an untested idea) and its family. Lifted from the rejection map
+(reports/rejection-map/rejection_map.py, whose imports no longer resolve; its wording is kept word for word) and
+aggregate.py's families. The model call is passed in, so the module never touches the network and tests use a fake.
+"""
+
+from collections.abc import Callable, Iterable, Mapping
+from typing import Any
+
+from .answer import stopped_at
+
+THEMES = {
+    "cash_timing": "money is short until payday / right now; timing of the month",
+    "cant_afford": "can't afford the amount at all; income too low; no savings",
+    "lock_in": "doesn't want money tied up; lock-in or term too long; wants access",
+    "minimum_too_high": "the minimum amount is too high",
+    "not_understood": "didn't understand the wording, terms or jargon",
+    "not_relevant": "the offer doesn't apply to them (e.g. no loans to consolidate)",
+    "distrust_scam": "distrusts the bank or the message; fears a scam; wary of calls or links",
+    "wrong_channel_moment": "busy, bad moment, wrong channel, doesn't read such messages",
+    "contacted_too_often": "annoyed by repeated contact from the bank",
+    "low_value": "rate or benefit too small to bother; not worth it",
+    "debt_first": "prefers to pay debts first / already has debts to handle",
+    "not_interested": "simply not interested, no specific reason",
+}
+LEVERS = {
+    "cash_timing": "send just after payday",
+    "cant_afford": "lower the minimum, or target customers with savings",
+    "lock_in": "shorter term, easy access, or a visible premium for locking",
+    "minimum_too_high": "lower the minimum amount",
+    "not_understood": "plain wording; one clear example",
+    "not_relevant": "target only customers it applies to",
+    "distrust_scam": "known channel, no links, say how to verify it's the bank",
+    "wrong_channel_moment": "change the channel or the hour",
+    "contacted_too_often": "cap contact frequency; space contacts out",
+    "low_value": "higher rate or clearer benefit",
+    "debt_first": "offer debt help first (consolidation) before savings",
+    "not_interested": "different product or segment",
+}
+FAMILY = {"cash_timing": "money right now", "lock_in": "money right now", "cant_afford": "money right now",
+          "minimum_too_high": "money right now", "not_relevant": "offer doesn't fit", "low_value": "offer doesn't fit",
+          "debt_first": "offer doesn't fit", "not_interested": "offer doesn't fit",
+          "not_understood": "the message", "distrust_scam": "the message", "wrong_channel_moment": "the message",
+          "contacted_too_often": "the message"}
+SCHEMA = {"type": "json_schema", "json_schema": {"name": "themes", "schema": {
+    "type": "object", "additionalProperties": False,
+    "properties": {"themes": {"type": "array", "items": {"type": "string", "enum": list(THEMES)}}},
+    "required": ["themes"]}}}
+SYSTEM = ("You classify why bank customers refused an offer. For each numbered reason, return the single best theme. "
+          "Themes:\n" + "\n".join(f"- {k}: {v}" for k, v in THEMES.items())
+          + "\nReturn JSON {\"themes\": [...]} with exactly one theme per reason, in order.")
+STAGE = {"understanding": "not_understood", "deal-breaker": "deal_breaker", "interest": "not_interested"}
+SEED = 20251208
+Ask = Callable[[str, str, int], tuple[dict[str, Any], float]]
+
+
+def refusal_stage(answer: Mapping[str, Any]) -> str | None:
+    """'not_understood', 'deal_breaker' or 'not_interested' for a refusal; None for a persona that would consider it."""
+    return STAGE.get(stopped_at(answer))
+
+
+def prompt_line(n: int, stage: str, answer: Mapping[str, Any]) -> str:
+    """One numbered reason, as the rejection map sent it."""
+    reason = answer.get("deal_breaker") if stage == "deal_breaker" else None
+    return f"{n}. [{stage}] reason: {reason or '-'} | thought: {answer['thought']}"
+
+
+def classify(refusals: list[tuple[str, Mapping[str, Any]]], ask: Ask, batch: int = 10, start: int = 0) -> list[str]:
+    """One theme per (stage, answer), 10 per request; a batch that comes back misaligned is asked one by one. start is
+    the list's offset in a longer run, so a run split into parts uses the same seeds as one run."""
+    out: list[str] = []
+    for i in range(0, len(refusals), batch):
+        chunk = refusals[i:i + batch]
+        user = "\n".join(prompt_line(j + 1, stage, a) for j, (stage, a) in enumerate(chunk))
+        themes = ask(SYSTEM, user, SEED + start + i)[0]["themes"]
+        if len(themes) != len(chunk):
+            themes = [ask(SYSTEM, prompt_line(1, stage, a), SEED + start + i + j)[0]["themes"][0]
+                      for j, (stage, a) in enumerate(chunk)]
+        out += themes
+    return out
+
+
+def summary(themes: Iterable[str], top: int = 3) -> dict[str, Any]:
+    """A group's refusals: their number, the share of each family, and the top themes with their levers."""
+    found = list(themes)
+    total = len(found)
+    if total == 0:
+        return {"total": 0, "families": {}, "top": []}
+    counts: dict[str, int] = {}
+    for theme in found:
+        counts[theme] = counts.get(theme, 0) + 1
+    families: dict[str, int] = {}
+    for theme, n in counts.items():
+        families[FAMILY[theme]] = families.get(FAMILY[theme], 0) + n
+    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:top]
+    return {"total": total,
+            "families": {name: round(n / total, 4) for name, n in sorted(families.items(), key=lambda kv: (-kv[1], kv[0]))},
+            "top": [{"theme": t, "share": round(n / total, 4), "lever": LEVERS[t]} for t, n in ranked]}
diff --git a/spike/src/site_export/meta.py b/spike/src/site_export/meta.py
index 8c36116..642c0a9 100644
--- a/spike/src/site_export/meta.py
+++ b/spike/src/site_export/meta.py
@@ -20,7 +20,8 @@ INPUTS = ["data/raw/bank-additional-full.csv", "design/story/galaxy.json", "gene
           "reports/e8/decisions_2010_run.jsonl.gz", "reports/e8/cards_2010_run.jsonl.gz",
           "generated/forest/oof_predictions.csv.gz", "reports/m5/hand_check.json",
           "reports/e8/result_2010.json", "reports/e8/ai_layer_2010.json", "reports/forest.json",
-          "reports/e1/result_test_block.json", "generated/simulator/standardized_forest.csv.gz"]
+          "reports/e1/result_test_block.json", "generated/simulator/standardized_forest.csv.gz",
+          "reports/m5b/calls.jsonl.gz", "reports/m5b/themes.jsonl.gz", "reports/m5b/hand_check.json"]
 PROVENANCE: dict[str, dict[str, str]] = {
     "galaxy": {"n": "real", "scale": "illustrative", "layout": "illustrative", "positions": "illustrative",
                "type_id": "real", "said_yes": "real"},
@@ -42,7 +43,12 @@ PROVENANCE: dict[str, dict[str, str]] = {
                 "types[].customers[].answers[].moment": "synthetic",
                 "types[].customers[].answers[].stopped_at": "ai-inferred",
                 "types[].customers[].answers[].thought": "ai-inferred",
-                "types[].customers[].answers[].left_out": "ai-inferred"},
+                "types[].customers[].answers[].left_out": "ai-inferred",
+                "types[].customers[].calls": "ai-inferred", "types[].refusals": "ai-inferred",
+                "calls.texts": "illustrative", "calls.refusals": "ai-inferred",
+                **{f"types[].customers[].calls.{call}[].{field}": "ai-inferred"
+                   for call in ("same", "jargon", "12-months", "3-percent")
+                   for field in ("stopped_at", "thought", "left_out")}},
     "evidence": {"e8.observed": "real", "e8.n": "real", "e8.systems": "real", "e8.closest": "real",
                  "e8.closest_vs_forest": "real", "e8.types_scored": "real", "ai_layer.n": "ai-inferred",
                  "ai_layer.forest_cut": "illustrative", "ai_layer.persona_cut": "illustrative",
diff --git a/spike/src/site_export/persona.py b/spike/src/site_export/persona.py
index e491a41..645b954 100644
--- a/spike/src/site_export/persona.py
+++ b/spike/src/site_export/persona.py
@@ -22,10 +22,15 @@ import pandas as pd
 
 from spike.src.persona import answer as A
 from spike.src.persona import select as S
+from spike.src.persona import themes as TH
 
 REPO = Path(__file__).resolve().parents[3]
 CARDS = REPO / "reports" / "e8" / "cards_2010_run.jsonl.gz"
 HAND_CHECK = REPO / "reports" / "m5" / "hand_check.json"
+CALLS = REPO / "reports" / "m5b" / "calls.jsonl.gz"
+THEMES = REPO / "reports" / "m5b" / "themes.jsonl.gz"
+CALLS_HAND_CHECK = REPO / "reports" / "m5b" / "hand_check.json"
+CALL_IDS = ("same", "jargon", "12-months", "3-percent")
 RAW = REPO / "data" / "raw" / "bank-additional-full.csv"
 OUT = REPO / "site" / "public" / "data" / "v1" / "persona.json"
 CONTRACT = "site-data/v1"
@@ -133,14 +138,44 @@ def forbidden_keys(node: Any, path: str = "") -> list[str]:
     return found
 
 
+def call_answers(calls: list[dict[str, Any]], cards: dict[int, str],
+                 hand: set[tuple[str, int, int]]) -> dict[tuple[str, int], list[dict[str, Any]]]:
+    """(call, customer) -> the three checked answers, in moment order; a failing one is left out with its reason."""
+    out: dict[tuple[str, int], list[dict[str, Any]]] = {}
+    for r in sorted(calls, key=lambda r: (r["call"], r["customer"], r["moment"])):
+        reason = A.check(r["answer"], r["chain_violations"], [cards[r["customer"]], r["situation"], r["text"]])
+        reason = reason or ("hand check" if (r["call"], r["customer"], r["moment"]) in hand else None)
+        out.setdefault((r["call"], r["customer"]), []).append(
+            {"stopped_at": A.stopped_at(r["answer"]), "thought": None if reason else r["answer"]["thought"], "left_out": reason})
+    return out
+
+
+def refusal_summaries(theme_rows: list[dict[str, Any]], main_type: dict[int, int],
+                      shown: set[int]) -> tuple[dict[int, Any], dict[str, Any]]:
+    """Per type (1-10), the example call's refusals by theme over every recorded customer of the type; per call
+    (the example included), the refusals of the shown customers only, so the calls compare like for like."""
+    by_type: dict[int, list[str]] = {t: [] for t in range(1, 11)}
+    by_call: dict[str, list[str]] = {c: [] for c in ("example", *CALL_IDS)}
+    for r in theme_rows:
+        if r["source"] == "example":
+            by_type[main_type[r["customer"]]].append(r["theme"])
+        if r["customer"] in shown:
+            by_call[r["source"]].append(r["theme"])
+    return ({t: TH.summary(v) for t, v in by_type.items()}, {c: TH.summary(v) for c, v in by_call.items()})
+
+
 def to_site(selection: dict[int, list[int]], decisions: list[dict[str, Any]], cards: dict[int, str],
-            estimates: pd.Series, raw: pd.DataFrame, hand: set[tuple[int, int]], sha256: str) -> dict[str, Any]:
+            estimates: pd.Series, raw: pd.DataFrame, hand: set[tuple[int, int]], sha256: str,
+            calls: list[dict[str, Any]], theme_rows: list[dict[str, Any]], main_type: dict[int, int],
+            calls_hand: set[tuple[str, int, int]]) -> dict[str, Any]:
     """The site-data/v1 persona document. decisions and cards hold 2008-09 rows only."""
     results = automated_checks(decisions, cards)
     by_customer: dict[int, list[dict[str, Any]]] = {}
     for d in sorted(decisions, key=lambda d: (d["customer"], d["moment"])):
         by_customer.setdefault(d["customer"], []).append(d)
     shown = {c for four in selection.values() for c in four}
+    by_call = call_answers(calls, cards, calls_hand)
+    type_refusals, call_refusals = refusal_summaries(theme_rows, main_type, shown)
     types_list = []
     for type_id in range(1, 11):
         customers = []
@@ -151,21 +186,31 @@ def to_site(selection: dict[int, list[int]], decisions: list[dict[str, Any]], ca
                 answers.append({"moment": d["situation"], "stopped_at": A.stopped_at(d["answer"]),
                                 "thought": None if reason else d["answer"]["thought"], "left_out": reason})
             customers.append({"customer_id": cid, **real_fields(raw.loc[cid]), "estimate": round(float(estimates[cid]), 4),
-                              "card": split_card(cards[cid]), "answers": answers})
-        types_list.append({"type_id": type_id, "customers": customers})
+                              "card": split_card(cards[cid]), "answers": answers,
+                              "calls": {c: by_call[(c, cid)] for c in CALL_IDS}})
+        types_list.append({"type_id": type_id, "customers": customers, "refusals": type_refusals[type_id]})
     return {"contract": CONTRACT, "recording": {**RECORDING, "sha256": sha256, "rule": RULE}, "script": SCRIPT,
-            "checks": check_totals(results, decisions, shown, hand), "types": types_list}
+            "checks": check_totals(results, decisions, shown, hand), "types": types_list,
+            "calls": {"texts": {c: next(r["text"] for r in calls if r["call"] == c) for c in CALL_IDS},
+                      "refusals": call_refusals}}
 
 
 def load_inputs() -> tuple[dict[int, list[int]], list[dict[str, Any]], dict[int, str], pd.Series, pd.DataFrame,
-                           set[tuple[int, int]], str]:
+                           set[tuple[int, int]], str, list[dict[str, Any]], list[dict[str, Any]], dict[int, int],
+                           set[tuple[str, int, int]]]:
     """Everything to_site needs, from the committed files; only 2008-09 rows are kept."""
     decisions = [d for d in read_jsonl_gz(S.DECISIONS) if d["group"] == S.GROUP]
     cards = {int(c["customer"]): c["card"] for c in read_jsonl_gz(CARDS) if c["group"] == S.GROUP}
     estimates = pd.read_csv(S.ESTIMATES).set_index("customer_id")["p_yes"]
     raw = pd.read_csv(RAW, sep=";", usecols=["age", "job", "marital", "education", "housing", "loan", "poutcome"])
     hand = {(int(x["customer"]), int(x["moment"])) for x in json.loads(HAND_CHECK.read_text())["left_out"]}
-    return S.load_selection(), decisions, cards, estimates, raw, hand, content_sha256(S.DECISIONS)
+    memberships = pd.read_csv(S.MEMBERSHIPS)
+    weights = memberships.filter(like="type_").to_numpy()
+    main_type = dict(zip(memberships["customer_id"].astype(int), (weights.argmax(axis=1) + 1).tolist(), strict=True))
+    calls_hand = {(x["call"], int(x["customer"]), int(x["moment"]))
+                  for x in json.loads(CALLS_HAND_CHECK.read_text())["left_out"]}
+    return (S.load_selection(), decisions, cards, estimates, raw, hand, content_sha256(S.DECISIONS),
+            read_jsonl_gz(CALLS), read_jsonl_gz(THEMES), main_type, calls_hand)
 
 
 def main(argv: list[str]) -> int:
```

## Then generate (these write files; commit nothing)
1. `.venv/bin/python -m spike.src.site_export.cli` (writes `persona.json` and `meta.json`; must exit 0).
2. `npm --prefix site run gen:types` (writes `site/src/data/schema-types.ts`).

## Rules
- Only these three files by hand; the generated files come from the two commands.
- **After your edits, run all of these again and stop only when that final run passes:**
  `.venv/bin/ruff check spike`, `.venv/bin/python -m mypy spike/src`,
  `.venv/bin/python -m pytest spike/tests/test_persona_themes.py spike/tests/test_site_persona.py spike/tests/test_site_meta.py spike/tests/test_site_cli.py -q`.
