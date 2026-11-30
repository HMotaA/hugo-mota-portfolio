"""Pilot v3: the same customers, offers and moments as v2 (term deposits, moments 0-4), with a neutral
persona prompt. Only the wording changes: the line priming the persona towards "no" is removed."""

import json
import sys
from pathlib import Path

import pandas as pd

V2 = Path(__file__).parent.parent / "pilot2"
sys.path.insert(0, str(V2))
import ai_gates_pilot as P  # noqa: E402

PRIMING = ("Answer as this person would, honestly, in this exact moment. Most people ignore most bank messages. "
           "Do not be helpful to the bank; be realistic.")
NEUTRAL = "Answer as this person would, honestly, in this exact moment."
OUT = Path(__file__).parent / "results.jsonl"


def main() -> None:
    dev = P.development_block(P.REPO / "data/raw/bank-additional-full.csv")
    traits = pd.read_csv(P.REPO / "generated/spike-v0.6/traits.csv.gz").set_index("customer_id")
    history = pd.read_csv(P.REPO / "generated/spike-v0.6/history.csv.gz")
    v2 = [json.loads(line) for line in (V2 / "results.jsonl").read_text().splitlines()]
    todo = [r for r in v2 if r["offer"].startswith("TD") and r["moment"] < 5]
    OUT.unlink(missing_ok=True)
    cards = {}
    for r in todo:
        cid = r["customer"]
        if cid not in cards:
            row = dev.loc[cid].copy()
            for k, v in traits.loc[cid].items():
                row[k] = v
            card = P.card(row, history[history.customer_id == cid])
            assert PRIMING in card
            cards[cid] = card.replace(PRIMING, NEUTRAL)
        user = f"{r['situation']}\n\nThis arrives:\n{P.OFFERS[r['offer']]['text']}\n\n{P.INSTRUCTIONS}"
        raw, secs = P.ask(cards[cid], user, P.SEED + cid + r["moment"])
        answer, issues = P.enforce_chain(raw)
        rec = {**{k: r[k] for k in ("customer", "type", "offer", "moment", "situation", "truth")},
               "raw": raw, "answer": answer, "chain_violations": issues, "seconds": round(secs, 1),
               "v2_answer": r["answer"]}
        with OUT.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(cid, r["offer"], r["moment"], answer["read_it"], answer["understood"], answer["deal_breaker"],
              f"{secs:.1f}s", flush=True)


if __name__ == "__main__":
    main()
