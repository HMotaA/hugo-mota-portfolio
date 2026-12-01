import json, sys, pandas as pd
S = sys.argv[1]
def md(df):
    df = df.reset_index(); cols = [str(c) for c in df.columns]
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)])
def load(p):
    rows = []
    for l in open(p):
        r = json.loads(l); a = r["answer"]
        o = "not_understood" if a["understood"] is not True else "deal_breaker" if a["deal_breaker"] not in (None, "none") else "interested" if a.get("interested") else "not_interested"
        rows.append(dict(customer=r["customer"], offer=r["offer"], outcome=o, thought=a["thought"], n_debts=r.get("n_debts"), viol=len(r.get("chain_violations") or [])))
    return pd.DataFrame(rows)
v7 = load(f"{S}/pilot7/results.jsonl"); v6 = load("reports/pilots/ai-gates-v6-gate-v2/results.jsonl")
tr = pd.read_csv("generated/spike-v0.9/traits.csv.gz").set_index("customer_id")
v7["tier"] = v7.customer.map(tr.caution_tier_visible)
out = []; P = out.append
P("# Pilot v7 Part A: persona card v6 (caution tier + CRM notes), described\n")
P("Held-out: 30 customers (20 typical members of the types, 10 with two or more debts) x 3 messages x 8 moments = 720 decisions, world v0.9, local model Qwen3.6-27B. **Descriptive only**: no winner is called, and the synthetic answer key is our own assumption. Pilot v6 (card v5, a different 30 customers) is shown for context, not as a test.\n")
P("## Outcomes by message (% of decisions)\n")
for name, df in [("v7a (card v6)", v7), ("v6 (card v5)", v6)]:
    P(f"**{name}**\n\n" + md(pd.crosstab(df.offer, df.outcome, normalize="index").mul(100).round(0)) + "\n")
td = v7[v7.offer != "LOAN-one-option-app"]
P("## Interested by visible caution tier (the two savings messages)\n")
P(md(td.groupby("tier").outcome.apply(lambda s: round((s == "interested").mean() * 100)).to_frame("interested %")) + "\n")
loan = v7[v7.offer == "LOAN-one-option-app"]
P("## Loan consolidation: does it reach the people it applies to?\n")
P(md(loan.assign(debts=loan.n_debts.ge(2).map({True: "two or more debts", False: "fewer than two"})).groupby("debts").outcome.apply(lambda s: round((s == "interested").mean() * 100)).to_frame("interested %")) + "\n")
k = v7.groupby(["customer", "offer"]).outcome.nunique()
P(f"## Each customer answers in their own way\n\n{(k > 1).sum()} of {len(k)} customer x message pairs gave more than one kind of answer across the 8 moments.\n")
pt = v7.thought.str.contains(r"[ãçõâêô]|\b(?:não|já|dinheiro|saldo)\b", case=False, regex=True)
inc = (v7.outcome == "interested") & v7.thought.str.contains(r"can't|cannot|not a priority|tight|short on|not interested", case=False, regex=True)
mon = v7.thought.str.contains(r"every month|per month|monthly", case=False) & (v7.offer == "TD-goal-3m-sms")
P("## Sanity checks (inputs to the next refinement round)\n")
P(f"- Answers not in English: **{pt.sum()}** of 720")
P(f"- 'Interested' while the thought argues against it (keyword screen, to hand-check): **{inc.sum()}**")
P(f"- Savings SMS read as a monthly payment (keyword screen): **{mon.sum()}**")
P(f"- Gate-chain violations repaired in code: **{v7.viol.gt(0).sum()}**\n")
P("Examples from the contradiction screen:\n")
for t in v7[inc].thought.head(4): P(f"> {t}\n")
open(f"{S}/pilot7/part_a_report.md", "w").write("\n".join(out)); print("\n".join(out))
