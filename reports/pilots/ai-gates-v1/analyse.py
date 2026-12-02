"""Summarise the AI-persona gate pilot: AI pass rates vs. the answer key, speed, and sample thoughts."""

import json
from pathlib import Path

import pandas as pd

rows = [json.loads(line) for line in (Path(__file__).parent / "results.jsonl").read_text().splitlines()]
recs = []
for r in rows:
    a, t = r["answer"], r.get("truth") or {}
    opened = bool(a["read_it"])
    understood = opened and bool(a["understood"])
    no_breaker = understood and (a["deal_breaker"] in (None, "", "none", "None"))
    recs.append({"customer": r["customer"], "offer": r["offer"], "seconds": r["seconds"],
                 "ai_open": opened, "ai_und": understood, "ai_fit": no_breaker,
                 "ai_interested": no_breaker and bool(a["interested"]),
                 "p_open": t.get("p_open"), "p_und": t.get("p_understand"), "p_fit": t.get("p_fit"),
                 "p_gates": (t["p_open"] * t["p_understand"] * t["p_fit"]) if t else None})
df = pd.DataFrame(recs)
print(f"decisions: {len(df)}; seconds per decision: median {df.seconds.median():.1f}, max {df.seconds.max():.1f}")
summary = df.groupby(["customer", "offer"]).agg(
    ai_open=("ai_open", "mean"), true_open=("p_open", "mean"),
    ai_all_gates=("ai_fit", "mean"), true_all_gates=("p_gates", "mean"),
    ai_interested=("ai_interested", "mean")).round(2)
print(summary.to_string())
print()
for r in rows:
    a = r["answer"]
    print(f"#{r['customer']} {r['offer']} m{r['moment']}: read={a['read_it']} und={a['understood']} "
          f"breaker={a['deal_breaker']!r} int={a['interested']} | {a['thought']}")
