"""AI-persona gate pilot (experiment, not product code).

3 real customers x 3 offers x 5 sampled moments. Each AI persona sees only what a bank could know (real
facts, message history, app use, payday, balance) and decides gate by gate: open, understand, deal-breaker,
interest. For the two term-deposit offers the answer key (sealed generator) gives each gate's true
probability in the same moment, so the AI can be scored.
"""

import json
import random
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

REPO = Path("/Users/hm/Documents/Claude Code/pm-portfolio/customer-behavior-lab")
sys.path.insert(0, str(REPO))
from spike.src.generator.cli import development_block  # noqa: E402
from spike.src.generator.inputs import load_params  # noqa: E402
from spike.src.generator.offers import late_context, load_offers, send_context  # noqa: E402
from spike.src.generator.response import p_decide, p_fit, p_read, p_understand  # noqa: E402
from spike.src.generator.sampling import make_state  # noqa: E402

URL = "http://localhost:1234/v1/chat/completions"
MODEL = "qwen3.6-27b-mlx"
OUT = Path(__file__).parent / "results.jsonl"
CUSTOMERS = [155, 736, 14430]
N_MOMENTS = 5
SEED = 20251130

OFFERS = {
    "TD-plain-3m-sms": {
        "catalogue": dict(rate_pct=2.0, clarity="plain", lock_in_months=3, channel="sms"),
        "product": "term deposit",
        "text": ("SMS from your bank: Put aside from EUR 500 for 3 months and earn 2.0% a year. "
                 "No fees. Your money comes back in full after 3 months. Reply SIM or open the app to start."),
    },
    "TD-jargon-12m-call": {
        "catalogue": dict(rate_pct=3.0, clarity="jargon", lock_in_months=12, channel="call"),
        "product": "term deposit",
        "text": ("Phone call from your bank, the agent reads: 'We have a non-mobilizable term deposit, 12-month "
                 "maturity, TANB 3.0% gross, minimum subscription EUR 500, early redemption subject to loss of "
                 "accrued interest and a mobilization penalty per the general conditions. Shall I proceed with "
                 "the subscription?'"),
    },
    "LOAN-consolidation-app": {
        "catalogue": None,
        "product": "debt consolidation loan",
        "text": ("App notification from your bank: Paying more than one loan? Combine them into one monthly "
                 "payment, from 7.9% APR, up to 84 months. See how much you could save each month."),
    },
}
DOING = {"morning": ["having breakfast", "on the way to work", "at work, busy"],
         "evening": ["at work, busy", "cooking dinner", "relaxing at home", "with family"]}


def card(row: pd.Series, hist: pd.DataFrame) -> str:
    """The persona's system prompt: real facts and observable behaviour only, no hidden traits."""
    opens = hist.groupby("channel")["opened"].agg(["sum", "count"])
    by_channel = ", ".join(f"{c}: opened {int(s)} of {int(n)}" for c, (s, n) in opens.iterrows())
    opened = hist[hist.opened]
    acc = int(hist.accepted.sum())
    jargon = opened[opened.clarity == "jargon"]
    plain = opened[opened.clarity == "plain"]
    edu = {"basic.4y": "4 years of school", "basic.6y": "6 years of school", "basic.9y": "9 years of school",
           "high.school": "secondary school", "university.degree": "a university degree",
           "professional.course": "a professional course"}.get(row.education, row.education)
    pay = "an irregular income" if pd.isna(row.payday_dom) else f"paid around day {int(row.payday_dom)} of the month"
    loans = [n for n, v in [("a housing loan", row.housing), ("a personal loan", row.loan)] if v == "yes"]
    lines = [
        f"You are a real bank customer in Portugal. You are {row.age} years old, {row.marital}, working as "
        f"{row.job.rstrip('.')}, with {edu}.",
        f"Money: you earn about EUR {round(row.income_eur, -1):.0f} a month, {pay}. "
        + (f"You are paying {' and '.join(loans)}." if loans else "You have no loans.")
        + (" Your credit history is unknown to the bank." if row.default == "unknown" else ""),
        f"Your habits with the bank (from its records): you log into the app about {row.app_logins_month:.0f} times a month. "
        f"Of the bank's last 16 messages, by channel: {by_channel}. You accepted {acc} offer(s) in total. "
        f"Of messages you opened, you accepted {int(plain.accepted.sum())} of {len(plain)} plain-language ones and "
        f"{int(jargon.accepted.sum())} of {len(jargon)} full of financial jargon.",
        "Answer as this person would, honestly, in this exact moment. Most people ignore most bank messages. "
        "Do not be helpful to the bank; be realistic.",
    ]
    return "\n".join(lines)


def moment(state: dict, offer_key: str, rng: random.Random, row: pd.Series, catalogue: dict) -> tuple[dict, str]:
    """Sample a moment: month and timing; the generator's send context gives date, hour and balance."""
    timing = rng.choice(["before_payday", "after_payday"])
    month = rng.randint(1, 9)
    cat = OFFERS[offer_key]["catalogue"] or dict(rate_pct=2.0, clarity="plain", lock_in_months=3, channel="app")
    offer = {**cat, "timing": timing, "fees_eur": 0, "min_amount_eur": 500}
    ctx = send_context(state, offer, {**catalogue, "reference_month": f"2025-{month:02d}"})
    doing = rng.choice(DOING[state["active_hours"]] if ctx["hour"] < 12 else DOING["evening"])
    when = ctx["send_date"].strftime("%A %d %B")
    since = "" if ctx["days_since_payday"] is None else f" It is {ctx['days_since_payday']} days since your last pay arrived."
    text = (f"It is {when}, {ctx['hour']}:00. You are {doing}.{since} Your current account balance is about "
            f"EUR {round(ctx['balance_eur'], -1):.0f}.")
    return {"offer": offer, "ctx": ctx, "timing": timing, "month": month, "doing": doing}, text


SCHEMA = {"type": "json_schema", "json_schema": {"name": "gates", "schema": {
    "type": "object", "additionalProperties": False,
    "properties": {
        "thought": {"type": "string", "description": "First, two or three sentences in your own voice: what you notice, what you think"},
        "read_it": {"type": "boolean", "description": "Gate 1. SMS or app: did you actually read it? Call: did you answer and listen?"},
        "understood": {"type": ["boolean", "null"], "description": "Gate 2, only if read_it: do you understand what is offered and its terms? Else null"},
        "deal_breaker": {"type": ["string", "null"], "description": "Gate 3, only if understood: a reason it cannot work for you now, or the word none. Else null"},
        "interested": {"type": ["boolean", "null"], "description": "Only if no deal-breaker: would you want it? Else null"}},
    "required": ["thought", "read_it", "understood", "deal_breaker", "interested"]}}}

INSTRUCTIONS = ("Go through the gates in order. If a gate closes, the later fields are null: someone who didn't read "
                "a message can't judge its terms.")


def ask(system: str, user: str, seed: int) -> tuple[dict, float]:
    for attempt in range(3):   # retry an invalid reply; every failure is logged
        try:
            return _ask(system, user, seed + attempt * 1000)
        except (json.JSONDecodeError, KeyError) as err:
            with (Path(__file__).parent / "failures.log").open("a") as f:
                f.write(f"seed {seed} attempt {attempt}: {err}\n")
    raise RuntimeError("three invalid replies")


def _ask(system: str, user: str, seed: int) -> tuple[dict, float]:
    body = {"model": MODEL, "temperature": 0.8, "seed": seed, "max_tokens": 900, "response_format": SCHEMA,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user},
                         {"role": "assistant", "content": "<think>\n\n</think>\n\n"}]}   # skip hidden reasoning
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    while subprocess.run(["bash", "-c", f"source '{REPO}/scripts/lms_guard.sh'; reelsaver_busy"]).returncode == 0:
        time.sleep(30)   # ReelSaver has priority on this Mac
    t = time.time()
    with urllib.request.urlopen(req, timeout=300) as r:
        out = json.load(r)
    return json.loads(out["choices"][0]["message"]["content"]), time.time() - t


def main() -> None:
    params, catalogue = load_params(), load_offers()
    dev = development_block(REPO / "data/raw/bank-additional-full.csv")
    traits = pd.read_csv(REPO / "generated/spike-v0.6/traits.csv.gz").set_index("customer_id")
    history = pd.read_csv(REPO / "generated/spike-v0.6/history.csv.gz")
    rng = random.Random(SEED)
    OUT.unlink(missing_ok=True)
    for cid in CUSTOMERS:
        row = dev.loc[cid].copy()
        for k, v in traits.loc[cid].items():
            row[k] = v
        state = make_state(pd.Series({"customer_id": cid, "loan": row.loan}), traits.loc[cid])
        system = card(row, history[history.customer_id == cid])
        for key, o in OFFERS.items():
            for m in range(N_MOMENTS):
                mo, situation = moment(state, key, rng, row, catalogue)
                user = f"{situation}\n\nThis arrives:\n{o['text']}\n\n{INSTRUCTIONS}"
                answer, secs = ask(system, user, SEED + cid + m)
                rec = {"customer": cid, "offer": key, "moment": m, "situation": situation, "answer": answer,
                       "seconds": round(secs, 1), "timing": mo["timing"]}
                if o["catalogue"]:   # the answer key, for term deposits only
                    off, ctx = mo["offer"], mo["ctx"]
                    pr = p_read(state, off, ctx, params)
                    rec["truth"] = {"p_open": pr + params["read"]["late_read_probability"] * (1 - pr),
                                    "p_understand": p_understand(state, off, params),
                                    "p_fit": p_fit(state, off, ctx, params),
                                    "p_decide": p_decide(state, off, ctx, params)}
                with OUT.open("a") as f:
                    f.write(json.dumps(rec, default=str) + "\n")
                print(cid, key, m, answer["read_it"], answer["understood"], answer["deal_breaker"],
                      answer["interested"], f"{secs:.1f}s", flush=True)
        if cid == CUSTOMERS[0]:
            (Path(__file__).parent / f"card_{cid}.txt").write_text(system)


if __name__ == "__main__":
    main()
