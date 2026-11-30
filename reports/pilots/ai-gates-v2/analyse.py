"""Pilot v2 analysis: AI gate decisions vs. the answer key, rule violations, invented facts, loan relevance."""

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, "/Users/hm/Documents/Claude Code/pm-portfolio/customer-behavior-lab")
from spike.src.generator.cli import development_block  # noqa: E402

rows = [json.loads(line) for line in (HERE / "results.jsonl").read_text().splitlines()]
dev = development_block("/Users/hm/Documents/Claude Code/pm-portfolio/customer-behavior-lab/data/raw/bank-additional-full.csv")
NAMES = ["Older manual", "Young manual", "Services", "Technicians", "Missing-data", "Married grads",
         "Young single grads", "Young singles", "Retirees", "Prev responders"]
KIDS = re.compile(r"\b(kids?|children|child|son|daughter|grandchild\w*)\b", re.I)

recs = []
for r in rows:
    a, t = r["answer"], r.get("truth") or {}
    read = bool(a["read_it"])
    und = read and a["understood"] is True
    fit = und and a["deal_breaker"] in (None, "none")
    c = dev.loc[r["customer"]]
    recs.append({
        "customer": r["customer"], "type": NAMES[r["type"]], "offer": r["offer"], "seconds": r["seconds"],
        "read": read, "und": und if read else np.nan, "fit": fit if und else np.nan, "gates": fit,
        "interested": bool(a["interested"]) if fit else False,
        "p_open": t.get("p_open"), "p_und": t.get("p_understand"), "p_fit": t.get("p_fit"),
        "p_gates": t["p_open"] * t["p_understand"] * t["p_fit"] if t else np.nan,
        "violations": len(r["chain_violations"]), "kids": bool(KIDS.search(r["raw"]["thought"])),
        "has_loans": (c.housing == "yes") or (c.loan == "yes"), "thought_chars": len(r["raw"]["thought"]),
    })
df = pd.DataFrame(recs)
out = []
out.append(f"Decisions: {len(df)}; seconds median {df.seconds.median():.1f}, max {df.seconds.max():.1f}; "
           f"thought median {df.thought_chars.median():.0f} chars")
out.append(f"Gate-chain violations (fixed in code, counted): {int((df.violations > 0).sum())} of {len(df)} answers")
out.append(f"Invented children/family mentions: {int(df.kids.sum())} of {len(df)}")
fails = (HERE / "failures.log").read_text().count("attempt") if (HERE / "failures.log").exists() else 0
out.append(f"Invalid replies retried: {fails}")

td = df[df.offer.str.startswith("TD")]
out.append("\n## Term deposits: AI vs. the answer key (means over 10 moments per customer)")
per = td.groupby(["type", "offer"]).agg(ai_read=("read", "mean"), true_read=("p_open", "mean"),
                                         ai_gates=("gates", "mean"), true_gates=("p_gates", "mean")).round(2)
out.append(per.to_string())
for gate, ai, truth in [("read", "read", "p_open"), ("understood | read", "und", "p_und"),
                        ("no deal-breaker | understood", "fit", "p_fit"), ("all gates", "gates", "p_gates")]:
    for offer, g in td.groupby("offer"):
        sub = g.dropna(subset=[ai])
        out.append(f"{offer:20s} {gate:30s} AI {sub[ai].astype(float).mean():.2f} vs true {sub[truth].mean():.2f} (n={len(sub)})")
pairs = td.groupby(["customer", "offer"])[["read", "p_open", "gates", "p_gates"]].mean()
out.append(f"\nAcross the 20 customer-offer pairs: read-rate correlation AI vs true "
           f"{np.corrcoef(pairs.read, pairs.p_open)[0, 1]:.2f}; all-gates correlation "
           f"{np.corrcoef(pairs.gates, pairs.p_gates)[0, 1]:.2f}; mean absolute error, all gates "
           f"{(pairs.gates - pairs.p_gates).abs().mean():.3f}")

loans = df[df.offer.str.startswith("LOAN")]
out.append("\n## Debt consolidation (no answer key): share interested, by whether the customer has loans")
out.append(loans.groupby(["offer", "has_loans"]).agg(read=("read", "mean"), understood=("und", "mean"),
                                                      interested=("interested", "mean"), n=("read", "size")).round(2).to_string())
(HERE / "summary.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))
