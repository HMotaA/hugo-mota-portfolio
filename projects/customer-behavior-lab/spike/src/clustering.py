"""Clustering pilot: assess whether customer persona types are stable."""

import json
import sys
from collections.abc import Iterable
from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score

from spike.src.profile import NEVER_CONTACTED_PDAYS

MASS_THRESHOLD = 1000
MIN_ARI = 0.75

CATEGORICAL = ["job", "marital", "education", "default", "housing", "loan", "poutcome"]
NUMERIC = ["age", "previous"]


def _to_native(value: Any) -> Any:
    """Convert numpy scalars to plain Python types for JSON serialization."""
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    return value


def label_campaign_type(df: pd.DataFrame) -> pd.DataFrame:
    """Return a new DataFrame with 'campaign_type' column.

    Periods with >= MASS_THRESHOLD rows are labelled 'mass', the rest 'targeted'.
    """
    result = df.copy()
    period_sizes = result.groupby("period")["period"].transform("size")
    result["campaign_type"] = period_sizes.apply(
        lambda s: "mass" if s >= MASS_THRESHOLD else "targeted"
    )
    return result


def split_blocks(df: pd.DataFrame, seed: int = 0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split data into dev (80%) and test (20%), keeping only years 2008-2009.

    Stratifies on campaign_type|y so both splits preserve response rates and
    mass/targeted mix. Original index is kept; 2010 rows are excluded entirely.
    """
    from sklearn.model_selection import train_test_split

    filtered = df[df["year"].isin([2008, 2009])].copy()
    stratify_key = filtered["campaign_type"] + "|" + filtered["y"]

    dev, test = train_test_split(
        filtered, test_size=0.2, random_state=seed, stratify=stratify_key
    )
    return dev, test


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build a numeric feature matrix from dev/test data.

    Returns standardized age/previous, never_contacted flag, and one-hot encoded
    categorical columns. Same row count and index as *df*.
    """
    features = pd.DataFrame(index=df.index)

    # Standardize numeric columns (population std, ddof=0).
    for col in NUMERIC:
        mean = df[col].mean()
        std = df[col].std(ddof=0)
        features[col] = ((df[col] - mean) / std).astype(float)

    # Derived binary feature.
    features["never_contacted"] = (df["pdays"] == NEVER_CONTACTED_PDAYS).astype(float)

    # One-hot encode the categorical columns.
    dummies = pd.get_dummies(df[CATEGORICAL], dtype=float)
    features = pd.concat([features, dummies], axis=1)

    return features


def stability(X: np.ndarray, k: int, n_boot: int = 10, seed: int = 0) -> float:
    """Compute bootstrapped stability (mean ARI) for *k* clusters.

    Each bootstrap fit on 80% of the data is compared against a reference
    KMeans fit on the full dataset via adjusted Rand index.
    """
    ref = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(X)
    ref_labels = ref.labels_

    rng = np.random.default_rng(seed)
    scores: list[float] = []
    for b in range(n_boot):
        idx = rng.choice(len(X), int(0.8 * len(X)), replace=False)
        model = KMeans(n_clusters=k, n_init=10, random_state=seed + b + 1).fit(X[idx])
        score = adjusted_rand_score(ref_labels, model.predict(X))
        scores.append(float(score))

    return float(np.mean(scores))


def choose_k(results: list[dict], min_ari: float = MIN_ARI) -> int | None:
    """Pick the best *k* among clusters that meet the stability threshold.

    Returns the k with the highest silhouette; ties go to the smaller k.
    Returns None when no entry qualifies.
    """
    stable = [r for r in results if r["stability"] >= min_ari]
    if not stable:
        return None
    best = max(stable, key=lambda r: (r["silhouette"], -r["k"]))
    return best["k"]


def run_pilot(
    df: pd.DataFrame,
    ks: Iterable[int] = range(4, 13),
    seed: int = 0,
    n_boot: int = 10,
) -> dict:
    """Run the full clustering pilot and return a JSON-serializable report.

    *df* should be the output of ``add_period`` (with or without campaign_type).
    """
    # Ensure campaign_type is present.
    if "campaign_type" not in df.columns:
        df = label_campaign_type(df)

    # Split and build feature matrix from the dev set.
    dev, test = split_blocks(df, seed)
    X = build_features(dev).to_numpy()

    # Evaluate each candidate k.
    results: list[dict] = []
    for k in ks:
        labels = KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(X)
        sil = float(silhouette_score(X, labels, sample_size=5000, random_state=seed))
        stab = stability(X, k, n_boot, seed)
        results.append({"k": int(k), "silhouette": sil, "stability": stab})

    # Select the best k.
    chosen_k = choose_k(results)

    # Describe clusters if a winner was found.
    clusters: list[dict] = []
    if chosen_k is not None:
        model = KMeans(n_clusters=chosen_k, n_init=10, random_state=seed).fit(X)
        labels = model.labels_

        for cluster_id in range(chosen_k):
            mask = labels == cluster_id
            cluster_rows = dev[mask]

            size = int(mask.sum())
            yes_rate = float((cluster_rows["y"] == "yes").mean())
            mean_age = _to_native(cluster_rows["age"].mean())
            top_job = str(cluster_rows["job"].mode().iloc[0])
            prev_success = float((cluster_rows["poutcome"] == "success").mean())

            clusters.append({
                "cluster": int(cluster_id),
                "size": size,
                "yes_rate": yes_rate,
                "mean_age": mean_age,
                "top_job": top_job,
                "previous_success_share": prev_success,
            })

    # Campaign type counts in the dev set.
    campaign_types: dict[str, int] = {}
    for ct in ("mass", "targeted"):
        campaign_types[ct] = int((dev["campaign_type"] == ct).sum())

    return {
        "dev_rows": len(dev),
        "test_rows": len(test),
        "min_ari": MIN_ARI,
        "results": results,
        "chosen_k": chosen_k,
        "clusters": clusters,
        "campaign_types": campaign_types,
    }


def _main() -> None:
    """CLI entry point."""
    csv_path = sys.argv[1]
    output_path = sys.argv[2]

    from spike.src.clean import (
        prepared_data,  # imported here: clean.py imports this module
    )

    report = run_pilot(prepared_data(csv_path))

    with open(output_path, "w") as f:
        json.dump(report, f, indent=2)

    print(f"wrote {output_path}: chosen k {report['chosen_k']}")


if __name__ == "__main__":
    _main()
