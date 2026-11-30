"""Pilot v4 analysis: comprehension and deal-breakers vs. the v0.7 answer key; loan interest by real debt."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
rows = [json.loads(line) for line in (HERE / "results.jsonl").read_text().splitlines()]
recs = []
for r in rows:
    a, t = r["answer"], r.get("truth") or {}
    und = a["understood"] is True
    fit = und and a["deal_breaker"] in (None, "none")
    recs.append({"customer": r["customer"], "offer": r["offer"], "two_loans": r["two_loans"], "seconds": r["seconds"],
                 "und": und, "fit": fit if und else np.nan, "interested": bool(a["interested"]) if fit else False,
                 "p_und": t.get("p_understand"), "p_fit": t.get("p_fit"), "violations": len(r["chain_violations"]),
                 "breaker": a["deal_breaker"] if und and a["deal_breaker"] not in (None, "none") else None})
df = pd.DataFrame(recs)
out = [f"Decisions: {len(df)}; seconds median {df.seconds.median():.1f}; chain violations fixed in code: "
       f"{int((df.violations > 0).sum())}"]
fails = (HERE / "failures.log").read_text().count("attempt") if (HERE / "failures.log").exists() else 0
out.append(f"Invalid replies retried: {fails}")
out.append("\n## Term deposits vs. the answer key (v0.7)")
for offer, g in df[df.offer.str.startswith("TD")].groupby("offer"):
    f = g.dropna(subset=["fit"])
    out.append(f"{offer:22s} understood: AI {g.und.mean():.2f} vs true {g.p_und.mean():.2f} (n={len(g)}) | "
               f"no deal-breaker | understood: AI {f.fit.astype(float).mean():.2f} vs true {f.p_fit.mean():.2f} (n={len(f)})")
    for seg, s in g.groupby("two_loans"):
        fs = s.dropna(subset=["fit"])
        out.append(f"    {'two loans' if seg else 'others   '}: understood AI {s.und.mean():.2f} vs {s.p_und.mean():.2f}; "
                   f"no deal-breaker AI {fs.fit.astype(float).mean():.2f} vs {fs.p_fit.mean():.2f} (n={len(fs)})")
pairs = df[df.offer.str.startswith("TD")].groupby(["customer", "offer"])[["und", "p_und"]].mean()
out.append(f"Comprehension, across {len(pairs)} customer x offer pairs: correlation {np.corrcoef(pairs.und, pairs.p_und)[0, 1]:.2f}")
fp = df[df.offer.str.startswith("TD")].dropna(subset=["fit"]).groupby(["customer", "offer"])[["fit", "p_fit"]].mean()
out.append(f"Deal-breakers, across {len(fp)} pairs: correlation {np.corrcoef(fp.fit.astype(float), fp.p_fit)[0, 1]:.2f}, "
           f"mean absolute error {(fp.fit.astype(float) - fp.p_fit).abs().mean():.3f}")
out.append("\n## Debt consolidation (one option, example payment, total cost): no answer key")
loan = df[df.offer == "LOAN-one-option-app"]
out.append(loan.groupby("two_loans").agg(understood=("und", "mean"), no_breaker=("fit", "mean"),
                                          interested=("interested", "mean"), n=("und", "size")).round(2).to_string())
out.append("\nMost common deal-breakers:")
out.append(df.breaker.dropna().str.lower().str.slice(0, 50).value_counts().head(10).to_string())
(HERE / "summary.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))
