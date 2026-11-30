"""AI-persona pilot v4 (experiment): the AI owns comprehension and deal-breakers only (design v0.2).

15 real customers (the 10 typical members of v2 + 5 who pay two loans) x 3 evidence-based offers x 8 moments.
Reading is statistical now, so every persona is told it has read the message. Answer key: the sealed generator,
params v0.6 (synthetic world v0.7).
"""

import json
import random
import sys
from pathlib import Path

import pandas as pd

V2 = Path(__file__).parent.parent / "pilot2"
sys.path.insert(0, str(V2))
import ai_gates_pilot as P  # noqa: E402

OUT = Path(__file__).parent / "results.jsonl"
N_MOMENTS = 8
SEED = 20251201
PRIMING = ("Answer as this person would, honestly, in this exact moment. Most people ignore most bank messages. "
           "Do not be helpful to the bank; be realistic.")
V4_GUIDE = (
    "Answer as this person would, honestly, in this exact moment. What is known about people like you, as general "
    "tendencies (use only what fits your own facts): most people think in monthly budgets and leave savings in their "
    "current account out of habit; being short of money before payday is common mainly for people paying loans, on a "
    "low income, unemployed or in manual jobs; people paying loans look at the monthly payment more than the interest "
    "rate; older and less-educated people tend to be more careful with banks and wary of scams.")

OFFERS = {
    "TD-goal-3m-sms": {
        "truth": dict(rate_pct=2.0, clarity="plain", lock_in_months=3, channel="sms", min_amount_eur=100),
        "text": ("SMS from your bank: Saving for the holidays? Put aside from EUR 100 for 3 months and earn 2.0% a "
                 "year. No fees, and your money comes back in full. To start, open your bank app (we never send links)."),
    },
    "TD-jargon-12m-call": {
        "truth": dict(rate_pct=3.0, clarity="jargon", lock_in_months=12, channel="call", min_amount_eur=500),
        "text": P.OFFERS["TD-jargon-12m-call"]["text"],
    },
    "LOAN-one-option-app": {
        "truth": None,
        "text": ("App notification from your bank: Paying two loans? Join them into one. Example: two loans costing "
                 "EUR 310 a month could become one payment of EUR 240 a month over 6 years (7.9% APR); you see your "
                 "own payment and the total cost before you decide. Tap to see yours."),
    },
}

SCHEMA = {"type": "json_schema", "json_schema": {"name": "gates", "schema": {
    "type": "object", "additionalProperties": False,
    "properties": {
        "thought": {"type": "string", "maxLength": 320,
                    "description": "First, at most 2 short sentences in your own voice"},
        "understood": {"type": "boolean", "description": "Do you know what is being offered and its main terms, even if you don't want it?"},
        "deal_breaker": {"type": ["string", "null"], "description": "Only if understood: a reason you can't or won't do it now (money, timing, lock-in, not for me), or the word none. Else null"},
        "interested": {"type": ["boolean", "null"], "description": "Only if there is no deal-breaker: would you want it? Else null"}},
    "required": ["thought", "understood", "deal_breaker", "interested"]}}}
INSTRUCTIONS = ("You have read this message. Keep the thought to 2 short sentences. 'understood' only asks whether you "
                "grasp what it is; not wanting it, or not affording it, is a deal_breaker. If you didn't understand, "
                "deal_breaker and interested are null.")


def chain(a: dict) -> tuple[dict, list[str]]:
    a, issues = dict(a), []
    if a.get("deal_breaker") in ("", "none", "None", "null"):
        a["deal_breaker"] = "none" if a["understood"] else None
    if not a["understood"]:
        issues += [f for f in ("deal_breaker", "interested") if a.get(f) not in (None, "none")]
        a.update(deal_breaker=None, interested=None)
    elif a["deal_breaker"] not in (None, "none"):
        issues += ["interested"] if a.get("interested") else []
        a["interested"] = None
    return a, issues


def main() -> None:
    P.SCHEMA = SCHEMA
    params, catalogue = P.load_params(), P.load_offers()
    dev = P.development_block(P.REPO / "data/raw/bank-additional-full.csv")
    traits = pd.read_csv(P.REPO / "generated/spike-v0.7/traits.csv.gz").set_index("customer_id")
    history = pd.read_csv(P.REPO / "generated/spike-v0.7/history.csv.gz")
    v2_customers = sorted({json.loads(line)["customer"] for line in (V2 / "results.jsonl").read_text().splitlines()})
    rng = random.Random(SEED)
    two_loans = sorted(dev[(dev.housing == "yes") & (dev.loan == "yes")].index.intersection(traits.index))
    customers = v2_customers + rng.sample(two_loans, 5)
    OUT.unlink(missing_ok=True)
    for cid in customers:
        row = dev.loc[cid].copy()
        for k, v in traits.loc[cid].items():
            row[k] = v
        state = P.make_state(pd.Series({"customer_id": cid, "loan": row.loan}), traits.loc[cid])
        hist = history[history.customer_id == cid]
        card = P.card(row, hist).replace("last 16 messages", f"last {len(hist)} messages")   # v0.7 has 32
        assert PRIMING in card
        system = card.replace(PRIMING, V4_GUIDE)
        (Path(__file__).parent / f"card_{cid}.txt").write_text(system)
        for key, o in OFFERS.items():
            for m in range(N_MOMENTS):
                # the moment's channel (and so its hour) follows the offer: SMS, call or app
                moment_key = {"TD-goal-3m-sms": "TD-plain-3m-sms", "TD-jargon-12m-call": "TD-jargon-12m-call",
                              "LOAN-one-option-app": "LOAN-jargon-app"}[key]
                mo, situation = P.moment(state, moment_key, rng, row, catalogue)
                rec = {"customer": cid, "two_loans": row.housing == "yes" and row.loan == "yes", "offer": key,
                       "moment": m, "situation": situation}
                if o["truth"]:
                    off = {**o["truth"], "timing": mo["timing"], "fees_eur": 0}
                    ctx = P.send_context(state, off, {**catalogue, "reference_month": f"2025-{mo['month']:02d}"})
                    rec["truth"] = {"p_understand": P.p_understand(state, off, params),
                                    "p_fit": P.p_fit(state, off, ctx, params)}
                user = f"{situation}\n\nThis arrives:\n{o['text']}\n\n{INSTRUCTIONS}"
                raw, secs = P.ask(system, user, SEED + cid + m)
                answer, issues = chain(raw)
                rec.update(raw=raw, answer=answer, chain_violations=issues, seconds=round(secs, 1))
                with OUT.open("a") as f:
                    f.write(json.dumps(rec, default=str) + "\n")
                print(cid, key, m, answer["understood"], answer["deal_breaker"], answer["interested"], f"{secs:.1f}s",
                      flush=True)


if __name__ == "__main__":
    main()
