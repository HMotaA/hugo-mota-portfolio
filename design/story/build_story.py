"""Builds design/story/story.json for the v0.0 story preview (plan v4.7).

Real: persona types, sizes, yes-rates, the standardized forest probability per customer and per type (bootstrap
forests), customers' bank fields (age, job, ...). Synthetic, labelled: open rates and channel funnels (decision A),
the configured persona background (money, caution, notes). Recorded AI: persona answers from the pilots
(reports/pilots/*/results.jsonl), written once by the local model.
Run: .venv/bin/python design/story/build_story.py
"""

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from spike.src.generator.cli import development_block

REPO = Path(__file__).resolve().parents[2]
ART = REPO / "design" / "art-directions"
OUT = REPO / "design" / "story" / "story.json"
WORLD = REPO / "generated" / "spike-v0.9"
PILOTS = ["ai-gates-v6-gate-v2", "ai-v7a-card-v6"]       # the latest persona cards (v6: money, caution, notes)
OFFERS = {
    "TD-goal-3m-sms": "SMS from your bank: Saving for the holidays? Put aside from EUR 100 for 3 months and earn 2.0% a "
                      "year. No fees, and your money comes back in full. To start, open your bank app (we never send "
                      "links).",
    "TD-jargon-12m-call": "Phone call from your bank, the agent reads: 'We have a non-mobilizable term deposit, 12-month "
                          "maturity, TANB 3.0% gross, minimum subscription EUR 500, early redemption subject to loss of "
                          "accrued interest.'",
    "LOAN-one-option-app": "App notification from your bank: Paying two loans? Join them into one. Example: two loans "
                           "costing EUR 310 a month could become one payment of EUR 240 a month over 6 years (7.9% APR); "
                           "you see your own payment and the total cost before you decide. Tap to see yours.",
}


EDU = {"university.degree": 2, "professional.course": 1, "high.school": 1, "basic.9y": 0, "basic.6y": -1,
       "basic.4y": -1, "illiterate": -2, "unknown": 0}
JOB = {"management": 1, "admin.": 1, "technician": 1, "entrepreneur": 1, "blue-collar": -1, "housemaid": -1}
JOB_LABEL = {"admin.": "office worker", "blue-collar": "manual worker", "housemaid": "housekeeper", "services": "services worker"}
LITERACY = {"high": "Comfortable with financial terms; reads the small print",
            "everyday": "Understands everyday money matters; jargon sometimes loses them",
            "low": "Bank jargon often confuses them; prefers things explained simply"}


def inferred_literacy(row: pd.Series, tr: pd.Series, hist: pd.DataFrame) -> dict:
    """The persona's inferred financial literacy (financial-background.md section 3, the rule used by card v6):
    bank-visible facts only. The hidden literacy score stays hidden."""
    why = [(f"education: {row.education.replace('.', ' ')}", EDU.get(row.education, 0)),
           (f"job: {JOB_LABEL.get(row.job, row.job)}", JOB.get(row.job, 0)),
           ("card balance rolls over and late payments", -1 if tr.revolving and tr.late_payments_12m >= 1 else 0),
           ("accepted a jargon-heavy offer before",
            1 if (hist.opened & hist.accepted & (hist.clarity == "jargon")).any() else 0)]
    score = sum(v for _, v in why)
    level = "high" if score >= 2 else "everyday" if score >= 0 else "low"
    return {"level": level, "text": LITERACY[level], "why": [f"{k} ({v:+d})" for k, v in why if v]}


CAUTION_TEXT = {  # card v6's caution sentences (pilot7/part_a.py TIER_TEXT)
    "You tend to say yes quickly": "impulsive", "You're open to new financial products": "open",
    "You consider offers on their merits": "balanced", "You're careful with money": "cautious",
    "You're very wary of new financial products": "ultra cautious"}
LITERACY_TEXT = {"You are comfortable with financial terms": "high", "You understand everyday money matters": "everyday",
                 "Bank jargon often confuses you": "low"}


def card_sections(text: str) -> list[dict]:
    """The recorded persona card (the exact text the AI received), split into sections. Every line and every sentence
    of the money line must be classified, so the page can't silently drop part of what the persona was told."""
    import re
    out: list[dict] = []
    for line in [ln for ln in text.splitlines() if ln.strip()]:
        if line.startswith("You are a real bank customer"):
            out.append({"key": "who", "title": "Who they are", "source": "real", "text": line})
        elif line.startswith("Your money:"):
            money, extra = [], []
            for s in re.split(r"(?<=\.) (?=[A-Z])", line[len("Your money: "):]):
                lit = next((v for k, v in LITERACY_TEXT.items() if s.startswith(k)), None)
                cau = next((v for k, v in CAUTION_TEXT.items() if s.startswith(k)), None)
                if lit:
                    extra.append({"key": "literacy", "title": "Financial literacy", "source": "inferred", "level": lit, "text": s})
                elif cau:
                    extra.append({"key": "caution", "title": "Caution", "source": "configured", "level": cau, "text": s})
                elif s.startswith("In earlier campaigns"):
                    extra.append({"key": "relationship", "title": "Earlier campaigns", "source": "real", "text": s})
                else:
                    money.append(s)
            out.append({"key": "money", "title": "Money", "source": "configured", "text": " ".join(money)})
            out += extra
        elif line.startswith("Your habits with the bank"):
            out.append({"key": "habits", "title": "Habits with the bank", "source": "configured", "text": line.split(": ", 1)[1]})
        elif line.startswith("Recent contacts with the bank"):
            out.append({"key": "notes", "title": "Staff notes", "source": "configured", "text": line.split(": ", 1)[1]})
        elif line.startswith("Answer as this person would"):
            out.append({"key": "guidance", "title": "How it is told to answer", "source": "instructions", "text": line})
        elif line.startswith("Don't invent facts"):
            out.append({"key": "rule", "title": "Rule", "source": "instructions", "text": line})
        else:
            raise ValueError(f"unclassified persona-card line: {line[:60]}")
    return out


def outcome(a: dict) -> str:
    if a["understood"] is not True:
        return "not_understood"
    if a["deal_breaker"] not in (None, "none"):
        return "deal_breaker"
    return "interested" if a.get("interested") else "not_interested"


def forest_per_customer() -> pd.Series:
    f = pd.read_csv(REPO / "generated/simulator/standardized_forest.csv.gz").set_index("customer_id")
    return f.mean(axis=1, skipna=True)                       # mean over the forests that didn't train on the customer


def type_rates() -> np.ndarray:
    m = pd.read_csv(REPO / "generated/simulator/memberships.csv.gz").sort_values("customer_id")
    f = pd.read_csv(REPO / "generated/simulator/standardized_forest.csv.gz").sort_values("customer_id")
    W, P = m.filter(like="type_").to_numpy(float), f.filter(like="forest_").to_numpy(float)
    seen = ~np.isnan(P)
    return (np.where(seen, P, 0.0).T @ W) / (seen.T.astype(float) @ W)      # (forests, types), as in decision B


THEME_LABEL = {   # the rejection map's themes in plain words, with the lever each one points to (reports/rejection-map)
    "cash_timing": ("Short of money until payday", "send just after payday"),
    "lock_in": ("Doesn't want money tied up", "shorter term or easy access"),
    "cant_afford": ("Can't afford the amount", "lower the minimum, or target savers"),
    "minimum_too_high": ("Minimum too high", "lower the minimum"),
    "not_understood": ("Didn't understand the wording", "plain words and one example"),
    "not_relevant": ("Doesn't apply to them", "target only people it fits"),
    "distrust_scam": ("Distrusts the message", "say how to check it's the bank"),
    "wrong_channel_moment": ("Wrong moment or channel", "change the channel or hour"),
    "contacted_too_often": ("Contacted too often", "space contacts out"),
    "low_value": ("Not worth it", "a clearer benefit"),
    "debt_first": ("Debts come first", "offer debt help first"),
    "not_interested": ("Just not interested", "a different product"),
}


def rejection_map() -> dict:
    """Per story offer: refusal themes (share of that offer's refusals), sorted, with their levers."""
    rej = pd.read_csv(REPO / "reports/rejection-map/rejections.csv")
    out = {}
    for offer in OFFERS:
        r = rej[rej.offer == offer]
        counts = r.theme.value_counts()
        out[offer] = {"n": int(len(r)), "themes": [{"theme": t, "label": THEME_LABEL[t][0], "lever": THEME_LABEL[t][1],
                                                    "n": int(k), "share": round(k / len(r), 4)} for t, k in counts.items()]}
    return out


def e8_result() -> dict:
    """The 2010 challenge, quoted from reports/e8 (written once by score_2010.py; never rerun here), plus the timing
    split of the frozen AI answers (Synthetic/AI: the real data has no payday)."""
    res = json.loads((REPO / "reports/e8/result_2010.json").read_text())
    names = {"types": "Persona types", "forest": "Forest", "forest_types": "Forest + types",
             "forest_ai": "Forest + AI persona layer"}
    systems = [{"key": k, "name": names[k], "mean": round(v["predicted_mean"], 4), "label": v["level"]["label"],
                "gap95": [round(x, 4) for x in v["level"]["gap_95"]], "auc": round(v["ranking"]["auc"], 3),
                "auc95": [round(x, 3) for x in v["ranking"]["auc_95"]]}
               for k, v in res["systems"].items()]
    d = pd.read_json(REPO / "reports/e8/decisions_2010_run.jsonl.gz", lines=True)
    by = d.groupby("timing")["gate_pass"].mean()
    both = d.groupby(["customer", "group", "timing"])["gate_pass"].mean().unstack().dropna()
    return {"observed": round(res["observed_rate"], 4), "n": res["n_customers"], "systems": systems,
            "closest": res["comparison"]["lowest_log_loss"],
            "timing": {"answers": len(d), "after": round(float(by["after_payday"]), 4),
                       "before": round(float(by["before_payday"]), 4), "both_n": len(both),
                       "within": round(float((both["after_payday"] - both["before_payday"]).mean()), 4)}}


def main() -> None:
    galaxy = json.loads((ART / "galaxy.json").read_text())
    data = json.loads((ART / "data.json").read_text())
    hues = {t: (20 + i * 3 * 36) % 360 for i, t in enumerate(galaxy["order"])}
    F = type_rates()
    types = [{**{k: t[k] for k in ("name", "size", "share", "yes", "std", "std_lo", "std_hi", "median_age", "job")},
              "hue": hues[i], "forests": [round(float(x), 4) for x in F[:, i]]} for i, t in enumerate(data["types"])]

    dev = development_block(REPO / "data/raw/bank-additional-full.csv")
    traits = pd.read_csv(WORLD / "traits.csv.gz").set_index("customer_id")
    notes = pd.read_csv(WORLD / "notes.csv.gz")
    member = pd.read_csv(REPO / "generated/simulator/memberships.csv.gz").set_index("customer_id")
    fp = forest_per_customer()
    history = pd.read_csv(WORLD / "history.csv.gz")

    answers = []
    for name in PILOTS:
        path = REPO / "reports/pilots" / name / "results.jsonl"
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            r = json.loads(line)
            if r["offer"] not in OFFERS:
                continue
            answers.append({"pilot": name, "customer": int(r["customer"]), "offer": r["offer"], "moment": r.get("moment", 0),
                            "situation": r.get("situation", ""), "outcome": outcome(r["answer"]),
                            "thought": r["answer"]["thought"], "reason": r["answer"]["deal_breaker"]})
    pilot_of = {a["customer"]: a["pilot"] for a in answers}
    customers = {}
    for cid in sorted({a["customer"] for a in answers}):
        card_file = REPO / "reports/pilots" / pilot_of[cid] / f"card_{cid}.txt"
        sections = card_sections(card_file.read_text())
        row, tr = dev.loc[cid], traits.loc[cid]
        customers[cid] = {
            "real": {"age": int(row.age), "job": row.job, "marital": row.marital, "education": row.education,
                     "housing_loan": row.housing, "personal_loan": row.loan, "previous": int(row.previous),
                     "poutcome": row.poutcome, "type": int(member.loc[cid].to_numpy().argmax()),
                     "forest": round(float(fp.loc[cid]), 4),
                     "forest_rank": round(float((fp < fp.loc[cid]).mean()), 4)},
            "card": {"pilot": pilot_of[cid], "version": "v6" if pilot_of[cid] == "ai-v7a-card-v6" else "v5",
                     "sections": sections},
            "configured": {"income_eur": round(float(tr.income_eur), -1), "pay": tr.pay_calendar,
                           "buffer_months": round(float(tr.buffer_months), 1), "n_debts": int(tr.n_debts),
                           "late_payments_12m": int(tr.late_payments_12m), "has_card": bool(tr.has_card),
                           "revolving": bool(tr.revolving), "caution": tr.caution_tier_visible,
                           "literacy": inferred_literacy(row, tr, history[history.customer_id == cid]),
                           "notes": notes[notes.customer_id == cid].sort_values("note_id").text.tolist()}}
    edges = np.geomspace(0.01, 0.8, 41)                      # log bins of the forest's probability, all customers (real)
    hist = np.histogram(fp.clip(0.01, 0.8).to_numpy(), bins=edges)[0]
    story_hist = {"edges": [round(float(e), 5) for e in edges], "counts": hist.tolist()}
    story = {"forest_hist": story_hist, "types": types, "funnel": data["funnel"], "fan": data["fan"], "fan_offer": data["fan_offer"], "offers": OFFERS,
             "rejections": rejection_map(), "e8": e8_result(),
             "customers": customers, "answers": answers,
             "provenance": {"real": "UCI Bank Marketing, 2008-09 development block (CC BY 4.0)",
                            "synthetic": f"world {WORLD.name}: configured persona background, open rates, funnels",
                            "recorded_ai": "Qwen3.6-27B (local), persona answers recorded once in the pilots"}}
    shutil.copy(ART / "galaxy.json", OUT.parent / "galaxy.json")      # the opener's precomputed positions
    OUT.write_text(json.dumps(story, separators=(",", ":"), default=str))
    print(f"{OUT.relative_to(REPO)}: {len(customers)} customers, {len(answers)} answers, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
