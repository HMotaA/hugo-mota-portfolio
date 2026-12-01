"""Aggregate the rejection map: why personas refuse, by offer and by who they are, and which lever answers it.

Descriptive only: the themes come from the personas' own words (sorted by the local model, hand-checked on a
40-row sample); no rate here is a prediction of real customers.

Run from the repo root: .venv/bin/python reports/rejection-map/aggregate.py <rejections.csv> [hand-check notes]
Writes README.md next to this script.
"""

import ast
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent


def _literal(name: str) -> dict[str, str]:
    """A dict literal from rejection_map.py, read without importing it (it imports the scratchpad pilot code)."""
    tree = ast.parse((HERE / "rejection_map.py").read_text())
    node = next(n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == name)
    return ast.literal_eval(node.value)


THEMES, LEVERS = _literal("THEMES"), _literal("LEVERS")

# the hand check found the personas often give the three "money right now" reasons at once: read them as a family too
FAMILY = {"cash_timing": "money right now", "lock_in": "money right now", "cant_afford": "money right now",
          "minimum_too_high": "money right now", "not_relevant": "offer doesn't fit", "low_value": "offer doesn't fit",
          "debt_first": "offer doesn't fit", "not_interested": "offer doesn't fit",
          "not_understood": "the message", "distrust_scam": "the message", "wrong_channel_moment": "the message",
          "contacted_too_often": "the message"}
OFFER = {"TD-goal-3m-sms": "Plain savings SMS", "TD-jargon-12m-call": "Jargon savings call",
         "LOAN-one-option-app": "Loan consolidation, app", "TD-plain-3m-call": "Plain savings call"}


def md(df: pd.DataFrame) -> str:
    df = df.reset_index()
    cols = [str(c) for c in df.columns]
    rows = ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols), *rows])


def share(df: pd.DataFrame, by: str, top: int = 4) -> pd.DataFrame:
    """Top themes per group, as % of that group's refusals, with the group's size."""
    t = pd.crosstab(df[by], df.theme, normalize="index").mul(100).round(0)
    out = t.apply(lambda r: "; ".join(f"{k} {int(v)}%" for k, v in r.sort_values(ascending=False).head(top).items() if v),
                  axis=1).to_frame("top themes (% of the group's refusals)")
    out.insert(0, "refusals", df.groupby(by).size())
    return out


def main(path: str, check: str | None) -> None:
    d = pd.read_csv(path)
    # the caution tier was on the persona card only from card v6 (pilot v7a and R1); fill it from the traits there
    tiers = pd.read_csv(HERE.parents[1] / "generated/spike-v0.9/traits.csv.gz").set_index("customer_id").caution_tier_visible
    v6 = d.pilot.isin(["v7a", "r1"])
    d.loc[v6, "tier"] = d.loc[v6, "customer"].map(tiers)
    d.loc[~v6, "tier"] = None
    d["offer"] = d.offer.map(OFFER).fillna(d.offer)
    d["timing"] = pd.cut(d.days_since_pay, [-1, 7, 21, 40], labels=["0–7 days after pay", "8–21 days",
                                                                       "22+ days (before payday)"])
    out: list[str] = []
    P = out.append
    P("# Rejection map: why personas refuse, and which lever answers it\n")
    P(f"Every refusal from pilots v4–v7 and R1: **{len(d)}** decisions where a persona didn't understand, had a "
      "deal-breaker, or wasn't interested. The local model (Qwen3.6-27B) sorted each persona's own words into one of "
      f"{len(THEMES)} fixed themes; the judge hand-checked a random sample of 40. **Descriptive only**: these are "
      "AI personas on a synthetic background, not real customers, and no winner is called. Script: "
      "`rejection_map.py`; aggregation: `aggregate.py`.\n")
    if check:
        P(Path(check).read_text() + "\n")

    P("## All refusals, by theme, with the lever that would answer it\n")
    t = d.theme.value_counts().to_frame("refusals")
    t["%"] = (t.refusals / len(d) * 100).round(0).astype(int)
    t["lever"] = [LEVERS[k] for k in t.index]
    P(md(t) + "\n")

    P("## By family (the hand check's reading)\n")
    f = d.assign(family=d.theme.map(FAMILY)).family.value_counts().to_frame("refusals")
    f["%"] = (f.refusals / len(d) * 100).round(0).astype(int)
    P(md(f) + "\n")
    P("## By message\n")
    P(md(share(d, "offer")) + "\n")
    P("## By the stage where the persona stopped\n")
    P(md(share(d, "stage")) + "\n")
    for col, title in [("tier", "visible caution tier"), ("why_short", "why money is short (card v6 only)"),
                       ("two_debts", "two or more debts"), ("timing", "days since pay")]:
        sub = d.dropna(subset=[col])
        if len(sub) and sub[col].nunique() > 1:
            P(f"## By {title}\n")
            P(f"{len(sub)} refusals carry this field.\n")
            P(md(share(sub, col)) + "\n")

    P("## Reading it\n")
    P("- A theme is what the persona *said*, not a measured cause. The share depends on which messages and moments "
      "the pilots sent (many moments sit just before payday by design).")
    P("- Levers are hypotheses to test in the simulator (chapter 5) and, ultimately, a real pilot.")
    P("- **Timing moves the reason, it doesn't remove it:** cash timing is the most-cited reason just before payday, "
      "and still cited in the week after pay, where lock-in takes the lead (tables above). Sending after payday is "
      "one lever; a shorter or more flexible term is the next.")
    P("- **The loan offer mostly fails on relevance**, not on wording: most of its refusals say it doesn't apply "
      "(fewer than two debts). Targeting answers that, not copy.")
    (HERE / "README.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
