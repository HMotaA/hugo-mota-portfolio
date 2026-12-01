"""Describe refinement R1 (memory across contacts), docs/spike/ai-persona-gates.md §6g.

Descriptive only: no winner is called; the synthetic answer key is not used. The forest's probability is shown
beside the personas and is the same for every contact.

Run from the repo root: .venv/bin/python reports/pilots/ai-r1-memory/describe_r1.py <results.jsonl>
Writes README.md next to this script.
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
REPO = HERE.parents[2]
RECALL = re.compile(r"\b(?:again|earlier (?:offer|call|sms|message|contact)|last (?:week|time|message|sms|call)|"
                    r"previous(?:ly)? (?:offer|call|sms|message|contact)|second time|third time|"
                    r"another (?:sms|call|message|offer)|keep (?:calling|sending)|"
                    r"already (?:said|turned|declined|told|got|received|refused)|like last time|"
                    r"same (?:offer|message|call))\b", re.I)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def date_of(situation: str) -> tuple[int, int]:
    m = re.search(r"(\d{1,2}) (\w+), \d", situation)
    return (MONTHS.index(m.group(2)), int(m.group(1))) if m else (-1, -1)
NON_EN = re.compile(r"[ãçõâêô]|\b(?:não|já|dinheiro|saldo)\b", re.I)
MONTHLY = re.compile(r"every month|per month|monthly", re.I)


def outcome(a: dict) -> str:
    if a["understood"] is not True:
        return "not_understood"
    if a["deal_breaker"] not in (None, "none"):
        return "deal_breaker"
    return "interested" if a.get("interested") else "not_interested"


def md(df: pd.DataFrame) -> str:
    df = df.reset_index()
    cols = [str(c) for c in df.columns]
    rows = ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols), *rows])


def pct(s: pd.Series) -> int:
    return round(s.mean() * 100)


def main(path: str) -> None:
    rows = []
    for line in open(path):
        r = json.loads(line)
        a = r["answer"]
        rows.append(dict(customer=r["customer"], offer=r["offer"], cond=r["condition"], contact=r["contact"],
                         timing=r["timing"], previous=r["previous"], poutcome=r["poutcome"], tier=r["tier"],
                         outcome=outcome(a), deal_breaker=a["deal_breaker"], accepted=r["accepted"],
                         thought=r["raw"]["thought"], viol=len(r.get("chain_violations") or []),
                         seconds=r["seconds"], date=date_of(r["situation"])))
    d = pd.DataFrame(rows)
    f = pd.read_csv(REPO / "generated/simulator/standardized_forest.csv.gz").set_index("customer_id")
    d["forest"] = d.customer.map(f.mean(axis=1, skipna=True))
    n_c = d.customer.nunique()
    mem, nom = d[d.cond == "memory"], d[d.cond == "no_memory"]

    out: list[str] = []
    P = out.append
    P("# Refinement R1: memory across contacts, described\n")
    P(f"{n_c} held-out customers × 2 offers (plain savings SMS, plain savings call) × 3 contacts (planned about a week apart; the dates did not follow, see section 5) × "
      f"2 conditions (the persona remembers its earlier contacts and reactions / it doesn't; same moments) = "
      f"{len(d)} decisions. Persona card v6 plus one line on the customer's real history with earlier campaigns. "
      "World v0.9, local model Qwen3.6-27B. Contact 1 is at a random payday timing, contact 2 at the other, "
      "contact 3 back at the first. Design: `docs/spike/ai-persona-gates.md` §6g; script: `r1_memory.py`.\n")
    P("## What it shows (descriptive)\n")
    P("- **With memory, personas hold their position.** They repeat their earlier refusal and its reason (\"I already "
      "said no because…\"); more series give the same kind of answer at all three contacts, and fewer refusals turn "
      "when the payday timing changes (sections 3–4). Without memory, each contact is a fresh decision and the "
      "timing moves answers more.")
    P("- **Interest is lower with memory and lowest at contact 3** (section 1). That points the same way as the "
      "real-data fatigue association, but contact 3 repeated contact 1's date, so part of it may be the confusing "
      "timeline rather than fatigue. Not separable in this run.")
    P("- **Recall is correct in substance**; dates are not (section 4).")
    P("- **Relationship with the bank: not described**: no sampled customer had an earlier campaign (section 2).")
    P("- **Hard facts hold** apart from the known 'every month' misreading (section 5).\n")
    P("**Descriptive only.** No winner is called and the synthetic answer key is not used. The forest's probability "
      "is shown beside the personas; it is the same for every contact by construction.\n")

    P("## 1. Across the three contacts (fatigue)\n")
    P("Interested, % of decisions. Real-data grounding (association, not cause): within a 2008–09 campaign, more "
      "calls go with fewer yes (6.9% at one call, 4.6% at 6–10).\n")
    t = d.groupby(["cond", "contact"]).accepted.apply(pct).unstack("contact")
    t.columns = [f"contact {c}" for c in t.columns]
    P(md(t.rename(index={"memory": "with memory", "no_memory": "without memory"})) + "\n")
    t = d.groupby(["offer", "cond", "contact"]).accepted.apply(pct).unstack("contact")
    t.columns = [f"contact {c}" for c in t.columns]
    P("By message:\n\n" + md(t) + "\n")
    P(f"Forest, mean over these {n_c} customers: **{d.drop_duplicates('customer').forest.mean() * 100:.1f}%** at "
      "every contact.\n")
    o = pd.crosstab([d.cond, d.contact], d.outcome, normalize="index").mul(100).round(0)
    P("All outcomes, % of decisions:\n\n" + md(o) + "\n")

    P("## 2. Earlier campaigns (relationship)\n")
    P("Real-data grounding: across 2008–09, customers contacted in earlier campaigns said yes far more often "
      "(8% none, 16% one, 33% two, 51% three or more).\n")
    d["history"] = d.poutcome.map({"success": "earlier yes", "failure": "earlier no",
                                   "nonexistent": "never contacted"}).fillna(d.poutcome)
    t = d.groupby(["history", "cond"]).agg(customers=("customer", "nunique"), interested=("accepted", pct),
                                           forest=("forest", lambda s: round(s.mean() * 100, 1)))
    if d.history.nunique() == 1:
        P(f"**Not described: all {n_c} sampled customers are '{d.history.iloc[0]}'** (in the real data about 14% of "
          "customers had an earlier campaign). The random sample happened to contain none, so 'warmer after an earlier "
          "yes' cannot be seen here. To test it, sample customers stratified by earlier outcome (a later round or the "
          f"E8 run). The forest gives these customers {d.forest.mean() * 100:.1f}% on average.\n")
    else:
        P(md(t) + "\n")
        P("The groups are small (see the customers column): read the direction, not the size.\n")

    P("## 3. Payday flips\n")
    P("A deal-breaker at one contact (any reason; most are cash before payday), followed by a different answer when "
      "the next contact falls at the other payday timing.\n")
    flips = []
    for (cid, off, cond), g in d.sort_values("contact").groupby(["customer", "offer", "cond"]):
        g = g.reset_index(drop=True)
        for k in range(len(g) - 1):
            a, b = g.loc[k], g.loc[k + 1]
            if a.timing != b.timing and a.outcome == "deal_breaker" and b.outcome != "deal_breaker":
                flips.append(dict(cond=cond, frm=a.timing, to=b.timing, then=b.outcome, a=a.thought, b=b.thought,
                                  cid=cid, off=off))
    fl = pd.DataFrame(flips)
    if len(fl):
        P(md(fl.groupby(["cond", "frm", "then"]).size().to_frame("flips")) + "\n")
        P("Examples (with memory):\n")
        for r in fl[fl.cond == "memory"].head(3).itertuples():
            P(f"- {r.off}, {r.frm} → {r.to}:\n  > {r.a}\n  >\n  > → {r.b}")
        P("")
    else:
        P("None observed.\n")
    stuck = d.groupby(["customer", "offer", "cond"]).outcome.agg(lambda s: s.nunique() == 1)
    P(f"Customer × message × condition series that gave the same kind of answer at all three contacts: "
      f"**{stuck.sum()} of {len(stuck)}** (with memory {stuck.xs('memory', level='cond').sum()}, without "
      f"{stuck.xs('no_memory', level='cond').sum()}).\n")

    P("## 4. Recall: does the persona refer to its earlier contacts?\n")
    later = d[d.contact > 1].assign(recall=lambda x: x.thought.str.contains(RECALL))
    P(md(later.groupby("cond").recall.apply(pct).to_frame("thoughts that mention earlier contacts, %")) + "\n")
    P("Keyword screen; 'without memory' gives its false-positive floor (0). **Hand-checked: all matches with memory "
      "(18) refer correctly to the persona's own earlier answer and its reason.** The timing they give is not reliable "
      "(\"last week\", \"twice this week\") because the contact dates were not in order (section 5). Examples:\n")
    for r in later[(later.cond == "memory") & later.recall].head(5).itertuples():
        P(f"> contact {r.contact}, {r.offer}: {r.thought}\n")

    P("## 5. Hard facts and sanity checks\n")
    series = d[d.cond == "memory"].sort_values("contact").groupby(["customer", "offer"]).date.apply(list)
    back = series[series.apply(lambda ds: any(b <= a for a, b in zip(ds, ds[1:])))]
    same13 = series.apply(lambda ds: len(ds) == 3 and ds[0] == ds[2]).sum()
    P(f"- **Contacts not in date order** (a later contact dated on or before an earlier one): **{len(back)} of "
      f"{len(series)}** customer × message series. Contact 3 repeats contact 1's exact date in **{same13} of "
      f"{len(series)}**, and contact 2 is earlier than contact 1 whenever contact 1 falls after payday. Cause: the "
      "script fixes one month per series and takes each date from the payday timing alone, so the planned 'about a "
      "week apart' never happened. Personas that remember notice it (\"this timeline is confusing\"), which also "
      "colours the fatigue numbers in section 1. **A design flaw in R1**, to fix (dates strictly increasing, about "
      "a week apart) before the E8 runner reuses the memory log.")
    P(f"- Answers not in English: **{d.thought.str.contains(NON_EN).sum()}** of {len(d)}")
    P(f"- Savings message read as a monthly payment (keyword screen): **{d.thought.str.contains(MONTHLY).sum()}**")
    P(f"- Gate-chain violations repaired in code: **{d.viol.gt(0).sum()}**")
    P(f"- Seconds per decision: median {d.seconds.median():.0f}, with memory {mem.seconds.median():.0f}, without "
      f"{nom.seconds.median():.0f}\n")

    (HERE / "README.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1])
