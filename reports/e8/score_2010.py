"""E8 step 2: open 2010 ONCE and score the frozen predictions with the locked rules.

Refuses to run unless reports/e8/predictions_2010.csv is committed, unchanged, and matches the SHA-256 recorded in
predictions_2010.json, and unless reports/e8/result_2010.json does not exist yet (opening happens once).

Rules (docs/spike/e8-pass-rules.md, locked 2026-11-30; amendment 1), all 2,058 customers, all four systems:
1. Level: predicted mean vs observed rate; Excellent within +-5 points, Close enough within +-10, else Miss;
   95% range from 2,000 customer bootstrap resamples.
2. Ranking: AUC >= 0.70; PR-AUC reported against the base rate.
3. Per type (main type, types with >= 50 customers in 2010): Spearman of predicted vs observed yes-rate >= 0.8;
   median absolute error <= 10 points.
4. Comparison: lowest 2010 log-loss; "no measurable difference" when the bootstrap range of the log-loss
   difference includes 0.

Run from the repo root:  .venv/bin/python reports/e8/score_2010.py
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import average_precision_score, log_loss, roc_auc_score

HERE = Path(__file__).parent
REPO = HERE.parents[1]
CSV = REPO / "data/raw/bank-additional-full.csv"
PRED, META, RESULT = HERE / "predictions_2010.csv", HERE / "predictions_2010.json", HERE / "result_2010.json"
SYSTEMS = ["forest", "types", "forest_types", "forest_ai"]
N_BOOT, SEED, MIN_TYPE = 2000, 20251207, 50


def guard() -> None:
    if RESULT.exists():
        sys.exit("2010 has already been opened (result_2010.json exists). It is opened once.")
    for f in (PRED, META, REPO / "docs/spike/e8-pass-rules.md", REPO / "docs/spike/e8-amendment-1.md"):
        rel = f.relative_to(REPO)
        if subprocess.run(["git", "ls-files", "--error-unmatch", str(rel)], cwd=REPO, capture_output=True).returncode \
                or subprocess.run(["git", "diff", "--quiet", "HEAD", "--", str(rel)], cwd=REPO).returncode:
            sys.exit(f"{rel} must be committed and unchanged before 2010 is opened.")
    if hashlib.sha256(PRED.read_bytes()).hexdigest() != json.loads(META.read_text())["predictions_sha256"]:
        sys.exit("predictions_2010.csv does not match its recorded SHA-256.")


def outcomes(ids: np.ndarray) -> np.ndarray:
    """THE OPENING: the real 2010 outcomes, read here and nowhere else."""
    raw = pd.read_csv(CSV, sep=";")
    return (raw.loc[ids, "y"] == "yes").astype(int).to_numpy()


def level_label(gap: float) -> str:
    return "Excellent" if abs(gap) <= 0.05 else "Close enough" if abs(gap) <= 0.10 else "Miss"


def main() -> None:
    guard()
    p = pd.read_csv(PRED)
    y = outcomes(p.customer_id.to_numpy())
    rng = np.random.default_rng(SEED)
    boots = [rng.integers(0, len(y), len(y)) for _ in range(N_BOOT)]
    eps = 1e-6
    res = {"n_customers": int(len(y)), "observed_rate": float(y.mean()), "systems": {}}

    counts = p.main_type.value_counts()
    big = sorted(int(t) for t in counts[counts >= MIN_TYPE].index)
    obs_type = {t: float(y[p.main_type == t].mean()) for t in big}
    res["types_scored"] = {str(t): {"n": int(counts[t]), "observed": obs_type[t]} for t in big}

    losses = {}
    for s in SYSTEMS:
        q = np.clip(p[s].to_numpy(), eps, 1 - eps)
        gap = float(q.mean() - y.mean())
        gaps = [q[b].mean() - y[b].mean() for b in boots]
        aucs = [roc_auc_score(y[b], q[b]) for b in boots[:500]]
        pred_type = {t: float(q[p.main_type == t].mean()) for t in big}
        errs = [abs(pred_type[t] - obs_type[t]) for t in big]
        rho = float(spearmanr([pred_type[t] for t in big], [obs_type[t] for t in big]).statistic)
        losses[s] = -(y * np.log(q) + (1 - y) * np.log(1 - q))
        res["systems"][s] = {
            "predicted_mean": float(q.mean()),
            "level": {"gap": gap, "gap_95": np.percentile(gaps, [2.5, 97.5]).tolist(), "label": level_label(gap)},
            "ranking": {"auc": float(roc_auc_score(y, q)), "auc_95": np.percentile(aucs, [2.5, 97.5]).tolist(),
                        "passes": bool(roc_auc_score(y, q) >= 0.70), "pr_auc": float(average_precision_score(y, q)),
                        "base_rate": float(y.mean())},
            "per_type": {"predicted": {str(t): pred_type[t] for t in big}, "spearman": rho,
                         "spearman_passes": bool(rho >= 0.8), "median_abs_error": float(np.median(errs)),
                         "median_error_passes": bool(np.median(errs) <= 0.10)},
            "log_loss": float(log_loss(y, q, labels=[0, 1])),
        }

    best = min(SYSTEMS, key=lambda s: res["systems"][s]["log_loss"])
    comp = {"lowest_log_loss": best, "differences_vs_lowest": {}}
    for s in SYSTEMS:
        if s == best:
            continue
        diff = losses[s] - losses[best]
        lo, hi = np.percentile([diff[b].mean() for b in boots], [2.5, 97.5])
        comp["differences_vs_lowest"][s] = {"mean": float(diff.mean()), "range_95": [float(lo), float(hi)],
                                            "verdict": "no measurable difference" if lo <= 0 <= hi
                                            else f"{best} closer to what happened"}
    res["comparison"] = comp
    res["far_below_observed_all"] = all(res["systems"][s]["level"]["label"] == "Miss" and
                                        res["systems"][s]["level"]["gap"] < 0 for s in SYSTEMS)
    RESULT.write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
