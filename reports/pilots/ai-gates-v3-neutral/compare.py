"""Paired comparison on identical moments: v2 prompt (primed towards no) vs. v3 neutral prompt vs. the answer key."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

rows = [json.loads(line) for line in (Path(__file__).parent / "results.jsonl").read_text().splitlines()]


def gates(a: dict) -> dict:
    read = bool(a["read_it"])
    und = read and a["understood"] is True
    fit = und and a["deal_breaker"] in (None, "none")
    return {"read": read, "und": und if read else np.nan, "fit": fit if und else np.nan, "all": fit}


recs = []
for r in rows:
    t = r["truth"]
    for version, a in (("v2 primed", r["v2_answer"]), ("v3 neutral", r["answer"])):
        recs.append({"version": version, "offer": r["offer"], "customer": r["customer"], **gates(a),
                     "p_open": t["p_open"], "p_und": t["p_understand"], "p_fit": t["p_fit"],
                     "p_all": t["p_open"] * t["p_understand"] * t["p_fit"]})
df = pd.DataFrame(recs)
lines = [f"Decisions: {len(rows)} paired (same customers, offers and moments)", ""]
lines.append(f"{'offer':20s} {'gate':28s} {'v2 primed':>10s} {'v3 neutral':>11s} {'true':>6s}")
for offer, g in df.groupby("offer"):
    for gate, truth in [("read", "p_open"), ("und", "p_und"), ("fit", "p_fit"), ("all", "p_all")]:
        name = {"read": "read", "und": "understood | read", "fit": "no deal-breaker | understood", "all": "all gates"}[gate]
        v2 = g[g.version == "v2 primed"].dropna(subset=[gate])
        v3 = g[g.version == "v3 neutral"].dropna(subset=[gate])
        lines.append(f"{offer:20s} {name:28s} {v2[gate].astype(float).mean():>6.2f} (n={len(v2):3d}) "
                     f"{v3[gate].astype(float).mean():>5.2f} (n={len(v3):3d}) {g[truth].mean():>5.2f}")
pairs = df.groupby(["version", "customer", "offer"])[["all", "p_all"]].mean().reset_index()
for v, g in pairs.groupby("version"):
    lines.append(f"\n{v}: all-gates correlation with truth {np.corrcoef(g['all'], g.p_all)[0, 1]:.2f}, "
                 f"mean absolute error {(g['all'] - g.p_all).abs().mean():.3f}")
(Path(__file__).parent / "summary.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
