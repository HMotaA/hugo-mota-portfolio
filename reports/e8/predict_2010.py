"""E8 step 1: freeze every system's 2010 predictions, reading NO 2010 outcome.

Systems (docs/spike/e8-pass-rules.md, locked; amendment 1):
- forest: the tuned, calibrated forest from 2008-09 (settings in reports/forest.json), applied to 2010 rows with
  their real `contact` and `campaign_type = targeted`;
- types: each customer's persona-type membership x the type yes-rates in 2008-09 (membership-weighted);
- forest_types: the forest with the 10 type memberships added as features, tuned under the same rule on 2008-09
  (random search, 1-SE rule, tree curve, isotonic calibration: spike/src/forest.py unchanged);
- forest_ai: clip(F x g / g_bar_2008-09, 0, 1), g = the customer's AI gate-pass share over 3 moments
  (reports/e8/run/decisions.jsonl).

Outcomes: 2008-09 outcomes are used to fit (as in the spike); 2010 rows come from the E8 runner's reader, which
excludes the outcome column at parse time (asserted). Writes reports/e8/predictions_2010.csv and
reports/e8/predictions_2010.json (settings, checks, SHA-256 of every input and output).

Run from the repo root:  .venv/bin/python reports/e8/predict_2010.py
"""

import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))
from spike.src import forest as F  # noqa: E402
from spike.src import persona_types as T  # noqa: E402
from spike.src.clean import prepared_data  # noqa: E402
from spike.src.clustering import split_blocks  # noqa: E402

CSV = REPO / "data/raw/bank-additional-full.csv"
DECISIONS = HERE / "run/decisions.jsonl"
OUT_CSV, OUT_JSON = HERE / "predictions_2010.csv", HERE / "predictions_2010.json"
MEMBERSHIPS = REPO / "generated/simulator/memberships.csv.gz"
TYPE_COLS = [f"type_{i:02d}" for i in range(T.N_TYPES)]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows_2010() -> pd.DataFrame:
    """The 2,058 customers of 2010 without the outcome column (the E8 runner's reader)."""
    import ai_layer_run as R
    rows = R.rows_2010()
    assert "y" not in rows.columns and len(rows) == 2058
    rows["campaign_type"] = "targeted"                       # locked rule
    return rows


def type_model(dev_all: pd.DataFrame):
    """Refit the persona-type model exactly as spike/src/persona_types.fit_memberships, keeping the model."""
    dev, _ = split_blocks(dev_all, 0)
    dev = T.add_type_columns(dev)
    vocab = T.fit_vocabulary(dev)
    model = T.fit_model(T.encode(dev, vocab), T.N_TYPES, 0, T.N_INIT)
    raw = model.predict_proba(T.encode(dev, vocab))
    y = (dev["y"] == "yes").astype(int).to_numpy()
    ordered = T.order_by_yes_rate(raw, y)
    main = raw.argmax(1)                                     # the same ordering rule, to keep the permutation
    rates = [float(y[main == t].mean()) if (main == t).any() else -1.0 for t in range(raw.shape[1])]
    perm = np.argsort(rates, kind="stable")
    assert np.array_equal(raw[:, perm], ordered)
    return dev, vocab, model, perm, ordered


def encode_2010(rows: pd.DataFrame, vocab: dict) -> tuple[np.ndarray, list[str]]:
    """Encode 2010 rows; a value unseen in 2008-09 is reported, never silently mapped."""
    typed = T.add_type_columns(rows)
    unseen = [f"{c}={v}" for c in T.TYPE_COLUMNS for v in sorted(set(typed[c].astype(str)) - set(vocab[c]))]
    return (T.encode(typed, vocab) if not unseen else None), unseen


def tuned_forest(X: pd.DataFrame, y: np.ndarray, dev: pd.DataFrame, numeric: list[str]):
    """The spike's tuning rule, unchanged, with extra numeric features."""
    saved = F.NUMERIC
    F.NUMERIC = numeric                                      # make_pipeline reads the module constant
    try:
        splits = F.cv_splits(dev)
        results = F.search(X, y, splits, F.candidates())
        chosen = F.select(results)
        n_trees, _ = F.tree_curve(X, y, chosen)
        model = F.calibrated_model(X, y, chosen, n_trees)
    finally:
        F.NUMERIC = saved
    return model, chosen, n_trees, results


def main() -> None:
    t0 = time.time()
    data = prepared_data(CSV)
    dev_all = data[data.year.isin([2008, 2009])]             # 2010 outcomes never enter the fit
    dev, _ = split_blocks(data, 0)
    dev = dev.sort_index()
    rows = rows_2010()
    log = {}

    # 1. forest: the spike's chosen settings, refit on the development block
    spec = json.loads((REPO / "reports/forest.json").read_text())
    X, y = F.feature_frame(dev), F.target(dev)
    forest = F.calibrated_model(X, y, spec["chosen"], spec["n_trees"])
    p_forest = forest.predict_proba(F.feature_frame(rows))[:, 1]
    log["forest"] = {"settings": spec["chosen"], "n_trees": spec["n_trees"]}
    print(f"forest done {time.time() - t0:.0f}s", flush=True)

    # 2. persona types
    tdev, vocab, model, perm, ordered = type_model(dev_all)
    saved = pd.read_csv(MEMBERSHIPS).set_index("customer_id")[TYPE_COLS]
    refit = pd.DataFrame(ordered, index=tdev.index, columns=TYPE_COLS).loc[saved.index]
    drift = float(np.abs(refit.to_numpy() - saved.to_numpy()).max())
    assert drift < 1e-6, f"refit memberships differ from generated/simulator by {drift}"
    codes, unseen = encode_2010(rows, vocab)
    if unseen:
        sys.exit(f"2010 has values unseen in 2008-09: {unseen}. Stop: needs a rule decision with the user.")
    m10 = model.predict_proba(codes)[:, perm]
    ydev = (tdev.loc[saved.index, "y"] == "yes").astype(int).to_numpy()
    w = saved.to_numpy()
    type_rates = (w * ydev[:, None]).sum(0) / w.sum(0)
    p_types = m10 @ type_rates
    log["types"] = {"type_rates_2008_09": type_rates.round(6).tolist(), "membership_refit_max_diff": drift}
    print(f"types done {time.time() - t0:.0f}s", flush=True)

    # 3. forest + types, tuned under the same rule
    mdev = saved.loc[dev.index]
    Xt = pd.concat([X, mdev.reset_index(drop=True)], axis=1)
    ft_model, ft_chosen, ft_trees, ft_results = tuned_forest(Xt, y, dev, F.NUMERIC + TYPE_COLS)
    X10 = pd.concat([F.feature_frame(rows), pd.DataFrame(m10, columns=TYPE_COLS)], axis=1)
    p_ft = ft_model.predict_proba(X10)[:, 1]
    ft_results.to_csv(HERE / "forest_types_search.csv", index=False)
    log["forest_types"] = {"settings": ft_chosen, "n_trees": ft_trees,
                           "best_cv_log_loss": float(ft_results.mean_log_loss.min())}
    print(f"forest_types done {time.time() - t0:.0f}s", flush=True)

    # 4. forest + AI persona layer
    d = pd.DataFrame([json.loads(line) for line in DECISIONS.read_text().splitlines()])
    assert len(d) == 12348 and not d.duplicated(["group", "customer", "moment"]).any()
    g_bar = float(d[d.group == "2008-09"].gate_pass.mean())
    g = d[d.group == "2010"].groupby("customer").gate_pass.mean().reindex(rows.index)
    assert g.notna().all()
    p_ai = np.clip(p_forest * g.to_numpy() / g_bar, 0, 1)
    log["forest_ai"] = {"g_bar_2008_09": g_bar, "g_mean_2010": float(g.mean())}

    out = pd.DataFrame({"customer_id": rows.index, "main_type": m10.argmax(1), "forest": p_forest,
                        "types": p_types, "forest_types": p_ft, "forest_ai": p_ai, "g": g.to_numpy()})
    out.to_csv(OUT_CSV, index=False, float_format="%.8f")
    log["inputs_sha256"] = {"data": sha(CSV), "decisions": sha(DECISIONS), "memberships": sha(MEMBERSHIPS),
                            "forest_report": sha(REPO / "reports/forest.json")}
    log["predictions_sha256"] = sha(OUT_CSV)
    log["means"] = {k: float(out[k].mean()) for k in ("forest", "types", "forest_types", "forest_ai")}
    log["seconds"] = round(time.time() - t0)
    OUT_JSON.write_text(json.dumps(log, indent=2))
    print(json.dumps(log["means"]), log["predictions_sha256"])


if __name__ == "__main__":
    main()
