"""AI-persona scorecard, 1-100, from pilot v4's answers. Weights are a stated judgment (see WEIGHTS)."""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
WEIGHTS = {"reliability": 20, "grounding": 15, "evidence_accuracy": 35, "discrimination": 15, "assumption_agreement": 15}
MINIMUM = {"TD-goal-3m-sms": 100, "TD-jargon-12m-call": 500}
OWN_FACT = re.compile(r"(€|eur\b|euro|balance|pay ?day|paid|salary|pension|wage|loan|mortgage|income|budget)", re.I)
INVENTED = re.compile(r"\b(kids?|children|child|son|daughter|grandchild\w*|wife|husband)\b", re.I)
VALID_BREAKER = re.compile(r"^(?!yes$|no$|true$|false$).+", re.I)

rows = [json.loads(line) for line in (HERE / "results.jsonl").read_text().splitlines()]
recs = []
for r in rows:
    a, raw = r["answer"], r["raw"]
    bal = float(re.search(r"balance is about EUR (\d+)", r["situation"]).group(1))
    rejected = a["understood"] is True and a["deal_breaker"] not in (None, "none")
    malformed = False   # v5: the reason is its own field; format problems are counted as chain violations
    recs.append({
        "customer": r["customer"], "offer": r["offer"], "two_loans": r["two_loans"], "balance": bal,
        "ok_format": not r["chain_violations"] and not malformed,
        "grounded": bool(OWN_FACT.search(raw["thought"])), "invented": bool(INVENTED.search(raw["thought"])),
        "understood": a["understood"] is True, "rejected": rejected,
        "fit": (not rejected) if a["understood"] else np.nan,
        "interested": bool(a["interested"]),
        "p_und": (r.get("truth") or {}).get("p_understand"), "p_fit": (r.get("truth") or {}).get("p_fit"),
    })
df = pd.DataFrame(recs)


def score(d: pd.DataFrame) -> dict:
    """Component scores 0-100 and the weighted total for a set of answers (NaN parts are left out and reweighted)."""
    s = {"reliability": 100 * d.ok_format.mean(),
         "grounding": 100 * (d.grounded.mean() * (1 - d.invented.mean()))}
    checks = []
    below = d[d.offer.isin(MINIMUM) & (d.balance < d.offer.map(MINIMUM)) & d.understood]
    if len(below):
        checks.append(below.rejected.mean())                      # can't afford the minimum -> must say no
    loan = d[d.offer == "LOAN-one-option-app"]
    if len(loan[~loan.two_loans]):
        checks.append(1 - loan[~loan.two_loans].interested.mean())  # not paying two loans -> shouldn't want it
    if len(loan[loan.two_loans]) and len(loan[~loan.two_loans]):
        gap = loan[loan.two_loans].interested.mean() - loan[~loan.two_loans].interested.mean()
        checks.append(float(np.clip(gap / 0.3, 0, 1)))             # two-loan customers clearly more interested (30 pt = full)
    s["evidence_accuracy"] = 100 * float(np.mean(checks)) if checks else np.nan
    td = d[d.offer.isin(MINIMUM)].dropna(subset=["fit"])
    pairs = td.groupby(["customer", "offer"])[["fit", "p_fit"]].mean()
    s["discrimination"] = (100 * float(np.clip(np.corrcoef(pairs.fit.astype(float), pairs.p_fit)[0, 1], 0, 1))
                           if len(pairs) > 2 and pairs.p_fit.std() > 0 else np.nan)
    und = d[d.offer.isin(MINIMUM)]
    # per offer, then averaged: pooling offers would let over- and under-estimates cancel out
    errs = [abs(g.understood.mean() - g.p_und.mean()) for _, g in und.groupby("offer")]
    s["assumption_agreement"] = 100 * (1 - float(np.mean(errs))) if errs else np.nan
    w = {k: v for k, v in WEIGHTS.items() if not np.isnan(s[k])}
    s["total"] = max(1.0, sum(s[k] * w[k] for k in w) / sum(w.values()))
    return {k: round(v, 1) for k, v in s.items()}


overall = score(df)
lines = ["# AI-persona scorecard (pilot v5, held-out, 360 answers)", "", "Weights: " + ", ".join(f"{k} {v}" for k, v in WEIGHTS.items()), ""]
lines += [f"{k:22s} {v:6.1f}" for k, v in overall.items()]
lines += ["", "## Per persona (parts that can't be computed for one person are left out and reweighted)", ""]
per = pd.DataFrame({cid: score(g) for cid, g in df.groupby("customer")}).T
per.insert(0, "two_loans", df.groupby("customer").two_loans.first())
lines.append(per.sort_values("total", ascending=False).to_string())
(HERE / "scorecard.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
