"""Pilot v7, Part B (gate v3, pre-registered in docs/spike/ai-persona-gates.md §6e): can the AI read CRM notes better
than keywords? An analyst prompt labels (1) an upcoming expense and (2) the caution tier for 100 held-out customers.
Truth: hidden liquidity need > 0.6, and the hidden caution tier (with its noise)."""

import json
import random
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "pilot2"))
import ai_gates_pilot as P  # noqa: E402

WORLD = "spike-v0.9"
N, SEED, N_BOOT = 100, 20251204, 1000
TIERS = ["impulsive", "open", "balanced", "cautious", "ultra cautious"]
UPCOMING = re.compile(r"repair|wedding|withdraw|\bcar\b|roof|transfer clears", re.I)
MORE_CAUTIOUS = re.compile(r"guarantee|keep cash|can'?t withdraw|confirm a call|really from the bank", re.I)
MORE_OPEN = re.compile(r"better rate|savings goal|higher-rate|options", re.I)

SCHEMA = {"type": "json_schema", "json_schema": {"name": "analyst", "schema": {
    "type": "object", "additionalProperties": False,
    "properties": {
        "reasoning": {"type": "string", "maxLength": 400},
        "upcoming_expense": {"type": "boolean"},
        "caution_tier": {"type": "string", "enum": TIERS}},
    "required": ["reasoning", "upcoming_expense", "caution_tier"]}}}
SYSTEM = ("You are a bank analyst. From a customer's bank records and the free-text notes staff wrote after contacts, "
          "judge two things. (1) Does the customer have a significant expense coming up soon that would make them want "
          "to keep money accessible? (2) How cautious are they with money: impulsive, open, balanced, cautious or "
          "ultra cautious? Notes are often routine and sometimes misleading; weigh them with the records. Answer with "
          "JSON.")


def record(row: pd.Series, notes: list[str]) -> str:
    loans = row.mortgage_eur + row.personal_loan_eur
    card = ("no credit card" if not row.has_card else
            f"credit card, carries about EUR {round(row.card_balance_eur, -1):.0f}" if row.revolving else
            "credit card, paid in full monthly")
    facts = (f"Age {row.age}, {row.marital}, {row.job}, education {row.education}. Income about EUR "
             f"{round(row.income_eur, -1):.0f}/month ({row.pay_calendar}). Loan payments EUR {round(loans, -1):.0f}/month. "
             f"Savings {row.buffer_months:.1f} months of expenses. {card}. Late payments in 12 months: "
             f"{int(row.late_payments_12m)}. Previous campaign outcome: {row.poutcome}. Bank's own caution estimate: "
             f"{row.caution_tier_visible}.")
    body = "\n".join(f"- {n}" for n in notes) if notes else "- (no notes)"
    return f"Records: {facts}\nStaff notes:\n{body}"


def keyword_baseline(row: pd.Series, notes: list[str]) -> tuple[bool, str]:
    text = " ".join(notes)
    i = TIERS.index(row.caution_tier_visible)
    if MORE_CAUTIOUS.search(text):
        i = min(4, i + 1)
    if MORE_OPEN.search(text):
        i = max(0, i - 1)
    return bool(UPCOMING.search(text)), TIERS[i]


def macro(y_true: list, y_pred: list, labels: list) -> float:
    return 100 * f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)


def score(df: pd.DataFrame, prefix: str) -> float:
    return (macro(df.true_up, df[f"{prefix}_up"], [True, False]) + macro(df.true_tier, df[f"{prefix}_tier"], TIERS)) / 2


def main() -> None:
    dev = P.development_block(P.REPO / "data/raw/bank-additional-full.csv")
    traits = pd.read_csv(P.REPO / f"generated/{WORLD}/traits.csv.gz").set_index("customer_id")
    notes = pd.read_csv(P.REPO / f"generated/{WORLD}/notes.csv.gz")
    used = set()
    for prev in ("pilot", "pilot2", "pilot3", "pilot4", "pilot5", "pilot6"):
        f = HERE.parent / prev / "results.jsonl"
        if f.exists():
            used |= {json.loads(line)["customer"] for line in f.read_text().splitlines()}
    pool = sorted(set(traits.index) - used)
    customers = random.Random(SEED).sample(pool, N)
    out = HERE / "part_b.jsonl"
    out.unlink(missing_ok=True)
    for cid in customers:
        row = dev.loc[cid].copy()
        for k, v in traits.loc[cid].items():
            row[k] = v
        ns = notes[notes.customer_id == cid].sort_values("note_id").text.tolist()
        P.SCHEMA = SCHEMA
        ans, secs = P.ask(SYSTEM, record(row, ns), SEED + cid)
        kw_up, kw_tier = keyword_baseline(row, ns)
        rec = {"customer": cid, "notes": ns, "true_up": bool(row.liquidity_need > 0.6), "true_tier": row.caution_tier,
               "ai_up": bool(ans["upcoming_expense"]), "ai_tier": ans["caution_tier"], "kw_up": kw_up, "kw_tier": kw_tier,
               "st_up": False, "st_tier": row.caution_tier_visible, "reasoning": ans["reasoning"], "seconds": round(secs, 1)}
        with out.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(cid, rec["true_up"], rec["ai_up"], rec["kw_up"], "|", rec["true_tier"], rec["ai_tier"], rec["kw_tier"], f"{secs:.1f}s", flush=True)
    df = pd.DataFrame([json.loads(line) for line in out.read_text().splitlines()])
    rng = np.random.default_rng(0)
    pts = {p: score(df, p) for p in ("ai", "kw", "st")}
    diffs = []
    for _ in range(N_BOOT):
        b = df.iloc[rng.integers(0, len(df), len(df))]
        diffs.append(score(b, "ai") - score(b, "kw"))
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    passed = pts["ai"] - pts["kw"] >= 5 and lo > 0
    lines = ["# Gate v3: reading the CRM notes (held-out, 100 customers)", "",
             f"Average macro-F1: AI {pts['ai']:.1f} | keywords {pts['kw']:.1f} | structured rules {pts['st']:.1f}",
             f"Upcoming expense F1: AI {macro(df.true_up, df.ai_up, [True, False]):.1f} | keywords {macro(df.true_up, df.kw_up, [True, False]):.1f} | structured {macro(df.true_up, df.st_up, [True, False]):.1f}",
             f"Caution tier F1: AI {macro(df.true_tier, df.ai_tier, TIERS):.1f} | keywords {macro(df.true_tier, df.kw_tier, TIERS):.1f} | structured {macro(df.true_tier, df.st_tier, TIERS):.1f}",
             f"AI - keywords: {pts['ai'] - pts['kw']:.1f}, 95% range [{lo:.1f}, {hi:.1f}]",
             f"GATE v3: {'PASS' if passed else 'FAIL'} (needs >= 5 with the range above 0)"]
    (HERE / "gate_v3.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
