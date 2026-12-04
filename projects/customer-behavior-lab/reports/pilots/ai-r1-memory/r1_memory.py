"""Refinement R1 (docs/spike/ai-persona-gates.md §6g): memory across contacts.

20 held-out customers x 2 offers x 3 contacts about a week apart, with memory vs. without memory (same moments).
Contact 1 at a random timing, contact 2 at the other timing, contact 3 back at the first, so a "not before payday"
refusal can be seen to turn. Descriptive; the forest's probability is the same for every contact.
"""

import json
import random
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
SCRATCH = HERE.parent
sys.path.insert(0, str(SCRATCH / "pilot2"))
sys.path.insert(0, str(SCRATCH / "pilot5"))
sys.path.insert(0, str(SCRATCH / "pilot7"))
import ai_gates_pilot as P  # noqa: E402
import part_a as A  # noqa: E402  (card v6 pieces: money section, inferred literacy, caution text)
import pilot_v5 as V5  # noqa: E402

WORLD, SEED, N = "spike-v0.9", 20251206, 20
OFFERS = {
    "TD-goal-3m-sms": {"channel": "sms", "truth": V5.OFFERS["TD-goal-3m-sms"]["truth"],
                       "text": V5.OFFERS["TD-goal-3m-sms"]["text"]},
    "TD-plain-3m-call": {"channel": "call",
                         "truth": dict(rate_pct=2.0, clarity="plain", lock_in_months=3, channel="call", min_amount_eur=100),
                         "text": ("Phone call from your bank, the agent says: 'Hello, I'm calling about a simple savings "
                                  "option: you put aside from 100 euros for 3 months, it earns 2% a year, no fees, and "
                                  "you get it all back at the end. Would that interest you?'")},
}


def relationship(row: pd.Series) -> str:
    """The customer's real history with earlier campaigns (fields previous and poutcome)."""
    if int(row.previous) == 0:
        return "In earlier campaigns the bank had never contacted you."
    ending = {"success": "you said yes", "failure": "you said no", "nonexistent": "it didn't reach a decision"}
    return (f"In earlier campaigns the bank contacted you {int(row.previous)} time(s); the last one ended with "
            f"{ending.get(row.poutcome, row.poutcome)}.")


def moment_at(state: dict, row: pd.Series, channel: str, timing: str, month: int, catalogue: dict,
              rng: random.Random) -> tuple[dict, str]:
    """A dated moment with a given timing (payday-relative) and month."""
    offer = {"rate_pct": 2.0, "clarity": "plain", "lock_in_months": 3, "channel": channel, "timing": timing,
             "fees_eur": 0, "min_amount_eur": 100}
    ctx = P.send_context(state, offer, {**catalogue, "reference_month": f"2025-{month:02d}"})
    table = P.NOT_WORKING if row.job in ("retired", "unemployed", "student") else P.WORKING
    doing = rng.choice(table["morning"] if ctx["hour"] < 12 else table["evening"])
    since = "" if ctx["days_since_payday"] is None else f" It is {ctx['days_since_payday']} days since your last pay arrived."
    text = (f"It is {ctx['send_date'].strftime('%A %d %B')}, {ctx['hour']}:00. You are {doing}.{since} Your current account "
            f"balance is about EUR {round(ctx['balance_eur'], -1):.0f}.")
    return {"offer": offer, "ctx": ctx, "timing": timing, "month": month}, text


def memory_text(log: list[dict]) -> str:
    if not log:
        return ""
    lines = ["Earlier in this campaign the bank already contacted you about this:"]
    for e in log:
        decision = ("you didn't understand it" if not e["understood"] else
                    f"you said no ({e['deal_breaker']})" if e["deal_breaker"] not in (None, "none") else
                    "you were interested" if e["interested"] else "you weren't interested")
        lines.append(f"- {e['date']}: {decision}. You thought: \"{e['thought']}\"")
    return "\n".join(lines) + "\n\n"


def main() -> None:
    P.SCHEMA = V5.SCHEMA
    params, catalogue = P.load_params(), P.load_offers()
    dev = P.development_block(P.REPO / "data/raw/bank-additional-full.csv")
    traits = pd.read_csv(P.REPO / f"generated/{WORLD}/traits.csv.gz").set_index("customer_id")
    history = pd.read_csv(P.REPO / f"generated/{WORLD}/history.csv.gz")
    notes = pd.read_csv(P.REPO / f"generated/{WORLD}/notes.csv.gz")
    used = set()
    for f in list(SCRATCH.glob("pilot*/results.jsonl")) + [SCRATCH / "pilot7" / "part_b.jsonl"]:
        used |= {json.loads(line)["customer"] for line in f.read_text().splitlines()}
    rng = random.Random(SEED)
    customers = rng.sample(sorted(set(traits.index) - used), N)
    out = HERE / "results.jsonl"
    out.unlink(missing_ok=True)
    for cid in customers:
        row = dev.loc[cid].copy()
        for k, v in traits.loc[cid].items():
            row[k] = v
        state = P.make_state(pd.Series({"customer_id": cid, "loan": row.loan}), traits.loc[cid])
        hist = history[history.customer_id == cid]
        lines = P.card(row, hist).replace("last 16 messages", f"last {len(hist)} messages").split("\n")
        lines[1] = (A.money_section(row) + " " + A.inferred_literacy(row, hist) + " "
                    + A.TIER_TEXT[row.caution_tier_visible] + " " + relationship(row))
        mine = notes[notes.customer_id == cid].sort_values("note_id").text.tolist()
        if mine:
            lines.insert(3, "Recent contacts with the bank, as its staff noted them: " + "; ".join(mine) + ".")
        system = "\n".join(lines).replace(V5.PRIMING, V5.V4_GUIDE)
        for key, o in OFFERS.items():
            first = rng.choice(["before_payday", "after_payday"])
            other = "after_payday" if first == "before_payday" else "before_payday"
            month = rng.randint(1, 8)
            moments = [moment_at(state, row, o["channel"], t, month, catalogue, rng) for t in (first, other, first)]
            for cond in ("memory", "no_memory"):
                log: list[dict] = []
                for k, (mo, situation) in enumerate(moments):
                    prefix = memory_text(log) if cond == "memory" else ""
                    user = f"{prefix}{situation}\n\nThis arrives:\n{o['text']}\n\n{V5.INSTRUCTIONS}"
                    raw, secs = P.ask(system, user, SEED + cid + k)
                    answer, issues = V5.chain(raw)
                    accepted = answer["understood"] and answer["deal_breaker"] in (None, "none") and bool(answer["interested"])
                    rec = {"customer": cid, "offer": key, "condition": cond, "contact": k + 1, "timing": mo["timing"],
                           "previous": int(row.previous), "poutcome": row.poutcome, "tier": row.caution_tier_visible,
                           "situation": situation, "raw": raw, "answer": answer, "accepted": accepted,
                           "chain_violations": issues, "seconds": round(secs, 1)}
                    with out.open("a") as f:
                        f.write(json.dumps(rec, default=str) + "\n")
                    log.append({"date": mo["ctx"]["send_date"].strftime("%A %d %B"), "thought": raw["thought"],
                                **answer})
                    print(cid, key, cond, k + 1, accepted, answer["deal_breaker"], f"{secs:.1f}s", flush=True)


if __name__ == "__main__":
    main()
