"""Random forest feature engineering, CV splits, hyperparameter search and selection."""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
    roc_auc_score,
)
from sklearn.model_selection import (
    ParameterSampler,
    RepeatedStratifiedKFold,
    StratifiedKFold,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from spike.src.profile import NEVER_CONTACTED_PDAYS

CATEGORICAL = [
    "job", "marital", "education", "default", "housing", "loan",
    "poutcome", "contact", "campaign_type",
]
NUMERIC = ["age", "previous", "never_contacted"]
GRID = {
    "max_depth": [4, 6, 8, 12, 16, None],
    "min_samples_leaf": [5, 20, 50, 100, 200],
    "max_features": ["sqrt", 0.3, 0.5],
    "class_weight": [None, "balanced"],
}
N_ITER = 100
SEARCH_TREES = 300
TREE_COUNTS = [50, 100, 200, 300, 500, 750, 1000]
STABILITY_MAX_DIFF = 0.01


def feature_frame(dev: pd.DataFrame) -> pd.DataFrame:
    """Build a feature DataFrame from the development block."""
    out = dev[CATEGORICAL].astype(str).copy()
    out["age"] = dev["age"].astype(float)
    out["previous"] = dev["previous"].astype(float)
    out["never_contacted"] = (dev["pdays"] == NEVER_CONTACTED_PDAYS).astype(float)
    return out.reset_index(drop=True)


def target(dev: pd.DataFrame) -> np.ndarray:
    """Extract the binary target as an int numpy array."""
    return (dev["y"] == "yes").astype(int).to_numpy()


def make_pipeline(
    settings: dict, n_trees: int = 300, seed: int = 0, oob: bool = False, warm_start: bool = False
) -> Pipeline:
    """Create a preprocessing + RandomForest pipeline."""
    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
        ("num", "passthrough", NUMERIC),
    ])
    forest = RandomForestClassifier(
        n_estimators=n_trees, random_state=seed, n_jobs=-1, oob_score=oob, warm_start=warm_start, **settings
    )
    return Pipeline([("pre", pre), ("forest", forest)])


def cv_splits(dev: pd.DataFrame, n_splits: int = 5, n_repeats: int = 3, seed: int = 0) -> list:
    """Generate stratified CV splits by campaign_type × y."""
    key = (dev["campaign_type"].astype(str) + "|" + dev["y"].astype(str)).to_numpy()
    cv = RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=seed)
    return list(cv.split(np.zeros(len(key)), key))


def candidates(n_iter: int = N_ITER, seed: int = 0) -> list[dict]:
    """Generate candidate hyperparameter settings via random sampling."""
    return list(ParameterSampler(GRID, n_iter=n_iter, random_state=seed))


def search(
    X: pd.DataFrame, y: np.ndarray, splits: list, settings_list: list[dict],
    n_trees: int = SEARCH_TREES, seed: int = 0
) -> pd.DataFrame:
    """Evaluate candidate settings across CV splits and return a results DataFrame."""
    rows = []
    for i, settings in enumerate(settings_list):
        losses = [
            log_loss(y[test], make_pipeline(settings, n_trees, seed)
                     .fit(X.iloc[train], y[train])
                     .predict_proba(X.iloc[test])[:, 1], labels=[0, 1])
            for train, test in splits
        ]
        row = {"candidate": i, **settings}
        row["mean_log_loss"] = np.mean(losses)
        row["se_log_loss"] = np.std(losses, ddof=1) / np.sqrt(len(losses))
        rows.append(row)
    return pd.DataFrame(rows)


def _depth_key(depth: Any) -> float:
    """Convert max_depth to a sortable key (None/NaN → inf)."""
    return np.inf if pd.isna(depth) else float(depth)


def select(results: pd.DataFrame) -> dict:
    """Apply the one-standard-error rule and return the chosen hyperparameter dict."""
    best = results.loc[results["mean_log_loss"].idxmin()]
    near = results[results["mean_log_loss"] <= best["mean_log_loss"] + best["se_log_loss"]]
    near = near.copy()
    near["_depth_key"] = near["max_depth"].apply(_depth_key)
    chosen = near.sort_values(
        ["_depth_key", "min_samples_leaf", "mean_log_loss"], ascending=[True, False, True]
    ).iloc[0]

    result: dict[str, Any] = {}
    for k in GRID:
        v = chosen[k]
        if pd.isna(v):
            result[k] = None
        elif k in ("max_depth", "min_samples_leaf"):
            result[k] = int(v)
        else:
            result[k] = v
    return result


N_BOOTSTRAP_FORESTS = 20
STANDARD_CONTACT = "cellular"
STANDARD_CAMPAIGN = "targeted"


def standardized(X: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of X with contact and campaign_type set to standard values."""
    result = X.copy()
    result["contact"] = STANDARD_CONTACT
    result["campaign_type"] = STANDARD_CAMPAIGN
    return result


def tree_curve(
    X: pd.DataFrame, y: np.ndarray, settings: dict, counts=TREE_COUNTS, seed: int = 0
) -> tuple[int, list]:
    """Return the chosen tree count and OOB log-loss curve via warm-start fitting."""
    model = make_pipeline(settings, counts[0], seed, oob=True, warm_start=True)
    Xt = model.named_steps["pre"].fit(X).transform(X)
    forest = model.named_steps["forest"]
    curve = []
    for n in counts:
        forest.set_params(n_estimators=n)
        forest.fit(Xt, y)
        oob = forest.oob_decision_function_[:, 1]
        ok = ~np.isnan(oob)
        curve.append({
            "trees": n,
            "oob_log_loss": log_loss(y[ok], np.clip(oob[ok], 1e-6, 1 - 1e-6), labels=[0, 1]),
        })
    final_loss = curve[-1]["oob_log_loss"]
    chosen = next(c["trees"] for c in curve if c["oob_log_loss"] <= final_loss * 1.001)
    return chosen, curve


def calibrated_model(
    X: pd.DataFrame, y: np.ndarray, settings: dict, n_trees: int, seed: int = 0
) -> CalibratedClassifierCV:
    """Fit and return an isotonic-calibrated classifier using shuffled stratified CV."""
    folds = StratifiedKFold(5, shuffle=True, random_state=seed)
    return CalibratedClassifierCV(
        make_pipeline(settings, n_trees, seed), method="isotonic", cv=folds
    ).fit(X, y)


def seed_stability(
    X: pd.DataFrame, y: np.ndarray, settings: dict, n_trees: int, seeds=(0, 1, 2, 3, 4)
) -> dict:
    """Return mean absolute diffs vs seed-0 predictions and a pass flag."""
    preds = [calibrated_model(X, y, settings, n_trees, s).predict_proba(X)[:, 1] for s in seeds]
    diffs = [float(np.mean(np.abs(p - preds[0]))) for p in preds[1:]]
    return {"mean_abs_diff": diffs, "passed": max(diffs) < STABILITY_MAX_DIFF}


def bootstrap_predictions(
    X: pd.DataFrame, y: np.ndarray, settings: dict, n_trees: int,
    n_forests: int = N_BOOTSTRAP_FORESTS, X_predict: pd.DataFrame | None = None
) -> np.ndarray:
    """Return out-of-bag predicted probabilities from n_forests bootstrap samples.

    Training uses X and y with standard bootstrap sampling. When *X_predict* is
    provided, predictions are made on the left-out rows of X_predict instead of X.
    Must have the same length as X; otherwise raises ValueError.
    """
    if X_predict is None:
        X_predict = X
    if len(X_predict) != len(X):
        raise ValueError(
            f"X_predict has {len(X_predict)} rows, expected {len(X)}"
        )
    out = np.full((len(X), n_forests), np.nan)
    for s in range(n_forests):
        idx = np.random.default_rng(s).integers(0, len(X), len(X))
        left_out = np.setdiff1d(np.arange(len(X)), idx)
        model = calibrated_model(
            X.iloc[idx].reset_index(drop=True), y[idx], settings, n_trees, s
        )
        out[left_out, s] = model.predict_proba(X_predict.iloc[left_out])[:, 1]
    return out


def out_of_fold(
    X: pd.DataFrame, y: np.ndarray, settings: dict, n_trees: int, splits: list, n_splits: int = 5
) -> np.ndarray:
    """Return leave-one-repeat-out calibrated probabilities covering every sample."""
    probs = np.full(len(y), np.nan)
    for train, test in splits[:n_splits]:
        probs[test] = calibrated_model(
            X.iloc[train], y[train], settings, n_trees
        ).predict_proba(X.iloc[test])[:, 1]
    return probs


def held_out_quality(probs: np.ndarray, y: np.ndarray) -> dict:
    """Compute quality metrics and calibration table on held-out predictions."""
    deciles = pd.qcut(probs, 10, labels=False, duplicates="drop")
    table = pd.DataFrame({"decile": deciles, "p": probs, "y": y})
    cal_df = table.groupby("decile").agg(
        predicted=("p", "mean"), observed=("y", "mean"), n=("y", "size")
    ).sort_values("decile").reset_index()
    cal = [
        {"decile": int(r["decile"]), "predicted": float(r["predicted"]),
         "observed": float(r["observed"]), "n": int(r["n"])}
        for _, r in cal_df.iterrows()
    ]
    return {
        "log_loss": float(log_loss(y, probs)),
        "auc": float(roc_auc_score(y, probs)),
        "pr_auc": float(average_precision_score(y, probs)),
        "brier": float(brier_score_loss(y, probs)),
        "calibration": cal,
    }


def _label(value: Any) -> str:
    """Convert a hyperparameter value to its display label."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "None"
    if isinstance(value, float) and value == int(value):
        return str(int(value))
    return str(value)


def curves(results: pd.DataFrame) -> dict:
    """Return the best mean_log_loss per hyperparameter label for depth and leaf."""
    out = {}
    for col in ("max_depth", "min_samples_leaf"):
        labels = results[col].map(_label)
        best = pd.Series(results["mean_log_loss"].values, index=labels).groupby(level=0, sort=False).min()
        out[f"by_{col}"] = {k: float(v) for k, v in best.items()}
    return out
