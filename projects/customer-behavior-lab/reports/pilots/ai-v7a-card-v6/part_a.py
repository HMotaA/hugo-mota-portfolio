"""Pilot v7 Part A (held-out, gate v2): persona card v6 = card v5 + the visible caution tier + the CRM notes.

30 held-out customers (20 typical members of the persona types + 10 with two or more debts) x 3 offers x 8 moments.
Answer key: world v0.8 (params v0.7). The marketer baseline is scored on the same moments (scorecard_v2.py).
"""

import json
import random
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "pilot2"))
sys.path.insert(0, str(HERE.parent / "pilot5"))
import ai_gates_pilot as P  # noqa: E402
import pilot_v5 as V5  # noqa: E402
from spike.src.generator.response import p_consolidation_fit, p_consolidation_interest  # noqa: E402

OUT = HERE / "results.jsonl"
WORLD = "spike-v0.9"
N_MOMENTS = 8
SEED = 20251205
N_TYPICAL, N_DEBTS = 20, 10

EDU = {"university.degree": 2, "professional.course": 1, "high.school": 1, "basic.9y": 0, "basic.6y": -1,
       "basic.4y": -1, "illiterate": -2, "unknown": 0}
JOB = {"management": 1, "admin.": 1, "technician": 1, "entrepreneur": 1, "blue-collar": -1, "housemaid": -1}


def inferred_literacy(row: pd.Series, hist: pd.DataFrame) -> str:
    """Published rule, bank-visible facts only: education, job, then behaviour (card overspending with late payments
    lowers it; having accepted a jargon-heavy offer raises it)."""
    score = EDU.get(row.education, 0) + JOB.get(row.job, 0)
    if row.revolving and row.late_payments_12m >= 1:
        score -= 1
    if (hist.opened & hist.accepted & (hist.clarity == "jargon")).any():
        score += 1
    if score >= 2:
        return "You are comfortable with financial terms and read the small print."
    if score >= 0:
        return "You understand everyday money matters, but financial jargon sometimes loses you."
    return "Bank jargon often confuses you; you prefer things explained simply."


TIER_TEXT = {
    "impulsive": "You tend to say yes quickly to things you like, sometimes before checking you can afford them.",
    "open": "You're open to new financial products when they make sense to you.",
    "balanced": "You consider offers on their merits and your budget.",
    "cautious": "You're careful with money and rarely commit to new products without a strong reason.",
    "ultra cautious": "You're very wary of new financial products and prefer to keep things as they are."}


def money_section(row: pd.Series) -> str:
    """What the bank can see about this person's money (amendment v0.7), in their own voice."""
    regular = {"salary": "a monthly salary", "pension": "a monthly pension", "benefit": "a monthly benefit",
               "transfer": "monthly transfers", "irregular": "an irregular income"}[row.pay_calendar]
    when = "" if pd.isna(row.payday_dom) else f", paid around day {int(row.payday_dom)}"
    parts = [f"Your money: about EUR {round(row.income_eur, -1):.0f} a month from {regular}{when}."]
    loans = row.mortgage_eur + row.personal_loan_eur
    if loans > 0:
        parts.append(f"Your loan payments take about EUR {round(loans, -1):.0f} a month.")
    parts.append(f"You have savings of about {row.buffer_months:.1f} months of expenses." if row.buffer_months >= 0.5
                 else "You have almost no savings.")
    if not row.has_card:
        parts.append("You have no credit card.")
    elif row.revolving:
        parts.append(f"You carry a credit-card balance of about EUR {round(row.card_balance_eur, -1):.0f} from month "
                     "to month.")
    else:
        parts.append("You have a credit card and pay it off in full each month.")
    parts.append("You paid no bill late in the last 12 months." if row.late_payments_12m == 0 else
                 f"You paid {int(row.late_payments_12m)} bill(s) late in the last 12 months.")
    if row.default == "unknown":
        parts.append("The bank has no record of your credit history.")
    return " ".join(parts)


def main() -> None:
    P.SCHEMA = V5.SCHEMA
    params, catalogue = P.load_params(), P.load_offers()
    dev = P.development_block(P.REPO / "data/raw/bank-additional-full.csv")
    traits = pd.read_csv(P.REPO / f"generated/{WORLD}/traits.csv.gz").set_index("customer_id")
    history = pd.read_csv(P.REPO / f"generated/{WORLD}/history.csv.gz")
    notes = pd.read_csv(P.REPO / f"generated/{WORLD}/notes.csv.gz")
    used = set()
    for f in [HERE.parent / p / "results.jsonl" for p in ("pilot", "pilot2", "pilot3", "pilot4", "pilot5", "pilot6")] + [HERE / "part_b.jsonl"]:
        if f.exists():
            used |= {json.loads(line)["customer"] for line in f.read_text().splitlines()}
    rng = random.Random(SEED)
    m = pd.read_csv(P.REPO / "generated/simulator/memberships.csv.gz").set_index("customer_id")
    types = pd.Series(m.to_numpy().argmax(1), index=m.index)
    top = pd.Series(m.to_numpy().max(1), index=m.index)
    customers: list[int] = []
    for i in range(N_TYPICAL):
        pool = sorted(set(top[(types == i % 10) & (top > 0.8)].index) - used - set(customers))
        customers.append(int(rng.choice(pool)))
    debts = sorted(set(traits[traits.n_debts >= 2].index) - used - set(customers))
    customers += rng.sample(debts, N_DEBTS)
    assert not set(customers) & used and len(set(customers)) == N_TYPICAL + N_DEBTS
    OUT.unlink(missing_ok=True)
    for cid in customers:
        row = dev.loc[cid].copy()
        for k, v in traits.loc[cid].items():
            row[k] = v
        state = P.make_state(pd.Series({"customer_id": cid, "loan": row.loan}), traits.loc[cid])
        hist = history[history.customer_id == cid]
        card = P.card(row, hist).replace("last 16 messages", f"last {len(hist)} messages")
        lines = card.split("\n")
        assert lines[1].startswith("Money:")       # v2's short money line is replaced by the v5 money section
        lines[1] = money_section(row) + " " + inferred_literacy(row, hist) + " " + TIER_TEXT[row.caution_tier_visible]
        mine = notes[notes.customer_id == cid].sort_values("note_id").text.tolist()
        if mine:
            lines.insert(3, "Recent contacts with the bank, as its staff noted them: " + "; ".join(mine) + ".")
        system = "\n".join(lines).replace(V5.PRIMING, V5.V4_GUIDE)
        (HERE / f"card_{cid}.txt").write_text(system)
        for key, o in V5.OFFERS.items():
            for mo_i in range(N_MOMENTS):
                moment_key = {"TD-goal-3m-sms": "TD-plain-3m-sms", "TD-jargon-12m-call": "TD-jargon-12m-call",
                              "LOAN-one-option-app": "LOAN-jargon-app"}[key]
                mo, situation = P.moment(state, moment_key, rng, row, catalogue)
                rec = {"customer": cid, "two_loans": bool(row.n_debts >= 2), "n_debts": int(row.n_debts),
                       "why_short": row.why_short, "offer": key, "moment": mo_i, "situation": situation,
                       "education": row.education, "job": row.job, "default": row.default,
                       "housing": row.housing, "loan": row.loan}
                if o["truth"]:
                    off = {**o["truth"], "timing": mo["timing"], "fees_eur": 0}
                    ctx = P.send_context(state, off, {**catalogue, "reference_month": f"2025-{mo['month']:02d}"})
                    rec["truth"] = {"p_understand": P.p_understand(state, off, params),
                                    "p_fit": P.p_fit(state, off, ctx, params)}
                else:
                    rec["truth"] = {"p_understand": None, "p_fit": None,
                                    "p_cons_fit": p_consolidation_fit(state, params),
                                    "p_cons_interest": p_consolidation_interest(state, params)}
                user = f"{situation}\n\nThis arrives:\n{o['text']}\n\n{V5.INSTRUCTIONS}"
                raw, secs = P.ask(system, user, SEED + cid + mo_i)
                answer, issues = V5.chain(raw)
                rec.update(raw=raw, answer=answer, chain_violations=issues, seconds=round(secs, 1))
                with OUT.open("a") as f:
                    f.write(json.dumps(rec, default=str) + "\n")
                print(cid, key, mo_i, answer["understood"], answer["deal_breaker"], answer["interested"],
                      f"{secs:.1f}s", flush=True)


if __name__ == "__main__":
    main()
