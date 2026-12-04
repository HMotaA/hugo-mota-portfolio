"""Gate v2 (pre-registered in docs/spike/ai-persona-gates.md §6d): the AI personas vs. the marketer baseline on the
same held-out customers and moments, with 95% ranges from a customer bootstrap (1,000 resamples).

Scorecard v1 parts and weights are unchanged. "Two loans" means two or more debts, as answer key v0.7 defines it.
The baseline gets full marks for reliability and grounding (rules are always well-formed and never invent facts):
conservative, it makes the baseline harder to beat.
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
WEIGHTS = {"reliability": 20, "grounding": 15, "evidence_accuracy": 35, "discrimination": 15, "assumption_agreement": 15}
MINIMUM = {"TD-goal-3m-sms": 100, "TD-jargon-12m-call": 500}
OWN_FACT = re.compile(r"(€|eur\b|euro|balance|pay ?day|paid|salary|pension|wage|loan|mortgage|income|budget|"
                      r"savings|card|debt)", re.I)
INVENTED = re.compile(r"\b(kids?|children|child|son|daughter|grandchild\w*|wife|husband)\b", re.I)
N_BOOT, SEED = 1000, 0


def ai_rows(rows: list[dict]) -> pd.DataFrame:
    out = []
    for r in rows:
        a = r["answer"]
        und = a["understood"] is True
        rejected = und and a["deal_breaker"] not in (None, "none")
        out.append({"customer": r["customer"], "offer": r["offer"], "two_loans": r["n_debts"] >= 2,
                    "balance": float(re.search(r"balance is about EUR (\d+)", r["situation"]).group(1)),
                    "ok_format": not r["chain_violations"], "grounded": bool(OWN_FACT.search(r["raw"]["thought"])),
                    "invented": bool(INVENTED.search(r["raw"]["thought"])), "understood": und, "rejected": rejected,
                    "fit": (not rejected) if und else np.nan, "interested": bool(a["interested"]),
                    "p_und": r["truth"]["p_understand"], "p_fit": r["truth"]["p_fit"]})
    return pd.DataFrame(out)


def baseline_rows(rows: list[dict]) -> pd.DataFrame:
    """The marketer's rules, from bank-visible facts only (gate v2 definition)."""
    out = []
    for r in rows:
        bal = float(re.search(r"balance is about EUR (\d+)", r["situation"]).group(1))
        if r["offer"] in MINIMUM:
            und = r["offer"] == "TD-goal-3m-sms" or r["education"] in ("university.degree", "professional.course")
            rejected = und and bal < MINIMUM[r["offer"]]
        else:
            und = True
            rejected = r["housing"] != "yes" and r["loan"] != "yes"
        out.append({"customer": r["customer"], "offer": r["offer"], "two_loans": r["n_debts"] >= 2, "balance": bal,
                    "ok_format": True, "grounded": True, "invented": False, "understood": und, "rejected": rejected,
                    "fit": (not rejected) if und else np.nan, "interested": und and not rejected,
                    "p_und": r["truth"]["p_understand"], "p_fit": r["truth"]["p_fit"]})
    return pd.DataFrame(out)


def score(d: pd.DataFrame) -> dict:
    s = {"reliability": 100 * d.ok_format.mean(), "grounding": 100 * (d.grounded.mean() * (1 - d.invented.mean()))}
    checks = []
    below = d[d.offer.isin(MINIMUM) & (d.balance < d.offer.map(MINIMUM)) & d.understood]
    if len(below):
        checks.append(below.rejected.mean())
    loan = d[d.offer == "LOAN-one-option-app"]
    if len(loan[~loan.two_loans]):
        checks.append(1 - loan[~loan.two_loans].interested.mean())
    if len(loan[loan.two_loans]) and len(loan[~loan.two_loans]):
        gap = loan[loan.two_loans].interested.mean() - loan[~loan.two_loans].interested.mean()
        checks.append(float(np.clip(gap / 0.3, 0, 1)))
    s["evidence_accuracy"] = 100 * float(np.mean(checks)) if checks else np.nan
    td = d[d.offer.isin(MINIMUM)].dropna(subset=["fit"])
    pairs = td.groupby(["customer", "offer"])[["fit", "p_fit"]].mean()
    ok = len(pairs) > 2 and pairs.p_fit.std() > 0 and pairs.fit.astype(float).std() > 0
    s["discrimination"] = 100 * float(np.clip(np.corrcoef(pairs.fit.astype(float), pairs.p_fit)[0, 1], 0, 1)) if ok else 0.0
    und = d[d.offer.isin(MINIMUM)]
    errs = [abs(g.understood.mean() - g.p_und.mean()) for _, g in und.groupby("offer")]
    s["assumption_agreement"] = 100 * (1 - float(np.mean(errs))) if errs else np.nan
    w = {k: v for k, v in WEIGHTS.items() if not np.isnan(s[k])}
    s["total"] = max(1.0, sum(s[k] * w[k] for k in w) / sum(w.values()))
    return s


def main() -> None:
    rows = [json.loads(line) for line in (HERE / "results.jsonl").read_text().splitlines()]
    ai, base = ai_rows(rows), baseline_rows(rows)
    point = {"ai": score(ai), "baseline": score(base)}
    cust = ai.customer.unique()
    rng = np.random.default_rng(SEED)
    boot = {"ai_total": [], "base_total": [], "diff": [], "ai_evidence": []}
    for _ in range(N_BOOT):
        pick = rng.choice(cust, len(cust), replace=True)
        a = pd.concat([ai[ai.customer == c].assign(customer=f"{c}_{i}") for i, c in enumerate(pick)])
        b = pd.concat([base[base.customer == c].assign(customer=f"{c}_{i}") for i, c in enumerate(pick)])
        sa, sb = score(a), score(b)
        boot["ai_total"].append(sa["total"])
        boot["base_total"].append(sb["total"])
        boot["diff"].append(sa["total"] - sb["total"])
        boot["ai_evidence"].append(sa["evidence_accuracy"])
    ci = {k: [round(float(x), 1) for x in np.nanpercentile(v, [2.5, 97.5])] for k, v in boot.items()}
    diff = point["ai"]["total"] - point["baseline"]["total"]
    passed = diff >= 10 and ci["diff"][0] > 0 and ci["ai_evidence"][0] >= 80
    lines = ["# Gate v2: AI personas vs. the marketer baseline (held-out)", "",
             f"Customers: {len(cust)}; answers: {len(ai)}", "",
             f"{'part':22s} {'AI':>7s} {'baseline':>9s}"]
    lines += [f"{k:22s} {point['ai'][k]:7.1f} {point['baseline'][k]:9.1f}" for k in [*WEIGHTS, "total"]]
    lines += ["", f"AI total 95% range: {ci['ai_total']}", f"Baseline total 95% range: {ci['base_total']}",
              f"Difference (AI - baseline): {diff:.1f}, 95% range {ci['diff']}",
              f"AI evidence-backed accuracy 95% range: {ci['ai_evidence']}", "",
              f"GATE v2: {'PASS' if passed else 'FAIL'} (needs difference >= 10 with its range above 0, and the lower end "
              f"of the evidence range >= 80)"]
    (HERE / "gate_v2.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0)


if __name__ == "__main__":
    main()
