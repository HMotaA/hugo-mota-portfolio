"""E1 step 2 (M6 plan, section 5): open the 2008-09 test block's outcomes ONCE and score the frozen predictions.

Rules, fixed in the plan before opening (point estimates decide; 95% ranges from 2,000 customer resamples, seed
20251207, are reported beside them):
- Ranking: AUC >= 0.70.
- Level: the mean prediction within +/-2 points of the real yes-rate.
- Calibration: deciles by predicted probability (pd.qcut(p, 10)); each decile's real rate within +/-5 points of its mean
  prediction.
Refuses to run if its result exists, if the predictions or their metadata aren't committed and unchanged, or if any
hash differs. Writes reports/e1/result_test_block.json. Whatever the result, it ships.

Run from the repo root:  .venv/bin/python reports/e1/score_test_block.py
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).parent
REPO = HERE.parents[1]
CSV = REPO / "data/raw/bank-additional-full.csv"
PRED, META = HERE / "predictions_test_block.csv", HERE / "predictions_test_block.json"
OUT = HERE / "result_test_block.json"
SEED, RESAMPLES = 20251207, 2000
AUC_BAR, LEVEL_BAR, DECILE_BAR = 0.70, 0.02, 0.05


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def guard() -> None:
    if OUT.exists():
        sys.exit(f"{OUT.relative_to(REPO)} exists: the test block was opened once already.")
    for f in (PRED, META, Path(__file__)):
        rel = f.relative_to(REPO)
        if subprocess.run(["git", "ls-files", "--error-unmatch", str(rel)], cwd=REPO, capture_output=True).returncode \
                or subprocess.run(["git", "diff", "--quiet", "HEAD", "--", str(rel)], cwd=REPO).returncode:
            sys.exit(f"{rel} must be committed and unchanged before the test block is opened.")
    meta = json.loads(META.read_text())
    if sha(PRED) != meta["predictions_sha256"]:
        sys.exit("predictions_test_block.csv does not match its recorded SHA-256.")
    current = {"data": sha(CSV), "forest_report": sha(REPO / "reports/forest.json"),
               "forest_code": sha(REPO / "spike/src/forest.py")}
    if current != meta["inputs_sha256"]:
        sys.exit("an input changed since the predictions were frozen.")


def outcomes(ids: np.ndarray) -> np.ndarray:
    """THE OPENING: the test block's real outcomes, read here and nowhere else."""
    raw = pd.read_csv(CSV, sep=";")
    return (raw.loc[ids, "y"] == "yes").astype(int).to_numpy()


def main() -> None:
    guard()
    pred = pd.read_csv(PRED)
    p = pred["forest"].to_numpy()
    y = outcomes(pred["customer_id"].to_numpy())
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(y), size=(RESAMPLES, len(y)))
    aucs = np.array([roc_auc_score(y[i], p[i]) for i in idx])
    gaps = np.array([p[i].mean() - y[i].mean() for i in idx])
    auc, gap = float(roc_auc_score(y, p)), float(p.mean() - y.mean())
    deciles = pd.DataFrame({"p": p, "y": y, "decile": pd.qcut(p, 10, labels=False, duplicates="drop")})
    calib = [{"decile": int(d), "predicted": float(g.p.mean()), "observed": float(g.y.mean()), "n": int(len(g)),
              "passes": bool(abs(g.y.mean() - g.p.mean()) <= DECILE_BAR)} for d, g in deciles.groupby("decile")]
    result = {
        "n_customers": int(len(y)), "observed_rate": float(y.mean()), "mean_predicted": float(p.mean()),
        "ranking": {"auc": auc, "auc_95": np.quantile(aucs, [0.025, 0.975]).tolist(), "bar": AUC_BAR,
                    "passes": auc >= AUC_BAR},
        "level": {"gap": gap, "gap_95": np.quantile(gaps, [0.025, 0.975]).tolist(), "bar": LEVEL_BAR,
                  "passes": abs(gap) <= LEVEL_BAR},
        "calibration": {"deciles": calib, "bar": DECILE_BAR, "passes": all(c["passes"] for c in calib)},
        "seed": SEED, "resamples": RESAMPLES,
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k]["passes"] for k in ("ranking", "level", "calibration")}), f"AUC {auc:.3f}",
          f"gap {gap:+.4f}")


if __name__ == "__main__":
    main()
