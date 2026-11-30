"""Persona types via latent class analysis (StepMix).

Identifies customer segments from categorical features using a probabilistic
model, then profiles each segment by acceptance rate and demographics.
"""

import json
import sys
from typing import Any

import numpy as np
import pandas as pd
from stepmix.stepmix import StepMix

from spike.src.clean import prepared_data
from spike.src.clustering import label_campaign_type, split_blocks
from spike.src.profile import NEVER_CONTACTED_PDAYS

N_TYPES = 10
N_INIT = 10
AGE_BINS = [16, 24, 34, 44, 54, 64, 120]
AGE_LABELS = ["17-24", "25-34", "35-44", "45-54", "55-64", "65+"]
TYPE_COLUMNS = ["job", "marital", "education", "default", "housing", "loan",
                "poutcome", "age_band", "never_contacted"]


def add_type_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Return a new DataFrame with 'age_band' and 'never_contacted' columns."""
    result = df.copy()
    result["age_band"] = pd.cut(df["age"], bins=AGE_BINS, labels=AGE_LABELS).astype(str)
    result["never_contacted"] = np.where(df["pdays"] == NEVER_CONTACTED_PDAYS, "yes", "no")
    return result


def fit_vocabulary(df: pd.DataFrame) -> dict[str, list[str]]:
    """For each TYPE_COLUMN, return the sorted list of distinct string values."""
    vocab: dict[str, list[str]] = {}
    for col in TYPE_COLUMNS:
        vals = sorted(df[col].astype(str).unique())
        vocab[col] = vals
    return vocab


def encode(df: pd.DataFrame, vocabulary: dict[str, list[str]]) -> np.ndarray:
    """Convert TYPE_COLUMNS to integer codes based on *vocabulary*.

    Raises ValueError whose message contains the column name if a value is
    not found in the vocabulary.
    """
    codes: list[np.ndarray] = []
    for col in TYPE_COLUMNS:
        vals = df[col].astype(str)
        val_to_idx = {v: j for j, v in enumerate(vocabulary[col])}
        unseen_mask = ~vals.isin(val_to_idx)
        if unseen_mask.any():
            bad_val = vals[unseen_mask].iloc[0]
            raise ValueError(f"Unseen value '{bad_val}' in column {col}")
        col_codes = np.array([val_to_idx[v] for v in vals], dtype=int)
        codes.append(col_codes)
    return np.column_stack(codes)


def fit_model(
    codes: np.ndarray, n_types: int = N_TYPES, seed: int = 0,
    n_init: int = N_INIT,
) -> StepMix:
    """Fit a StepMix latent class model and return the fitted instance."""
    model = StepMix(
        n_components=n_types, measurement="categorical", n_init=n_init,
        random_state=seed, max_iter=1000, verbose=0, progress_bar=0,
    )
    return model.fit(codes)


def order_by_yes_rate(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Reorder probability columns so types are sorted by ascending yes-rate.

    Each row's main type is argmax. A type with no rows gets rate -1.0
    (sorted to the front). Uses stable argsort so ties keep original order.
    """
    main_type = probs.argmax(axis=1)
    n_types = probs.shape[1]

    rates: list[float] = []
    for t in range(n_types):
        mask = main_type == t
        if mask.sum() > 0:
            rates.append(float(y[mask].mean()))
        else:
            rates.append(-1.0)

    new_order = np.argsort(rates, kind="stable")
    return probs[:, new_order]


def profile_types(df: pd.DataFrame, probs: np.ndarray) -> list[dict[str, Any]]:
    """Profile each type with summary statistics.

    Returns one dict per non-empty type, in ascending type order.
    """
    main_type = probs.argmax(axis=1)
    n_types = probs.shape[1]
    total_rows = len(df)

    profiles: list[dict[str, Any]] = []
    for t in range(n_types):
        mask = main_type == t
        size = int(mask.sum())
        if size == 0:
            continue

        type_rows = df[mask]

        vc = type_rows["job"].value_counts()
        top_job = str(vc.index[0])

        profiles.append({
            "type": t,
            "size": size,
            "share": float(size / total_rows),
            "yes_rate": float((type_rows["y"] == "yes").mean()),
            "median_age": float(type_rows["age"].median()),
            "top_job": top_job,
            "top_job_share": float(vc.iloc[0] / size),
            "married_share": float((type_rows["marital"] == "married").mean()),
            "university_share": float(
                (type_rows["education"] == "university.degree").mean()
            ),
            "previous_success_share": float(
                (type_rows["poutcome"] == "success").mean()
            ),
            "mean_membership": float(probs[mask, t].mean()),
        })

    return profiles


def fit_memberships(
    df: pd.DataFrame, n_types: int = N_TYPES, seed: int = 0,
    n_init: int = N_INIT,
) -> tuple[pd.DataFrame, np.ndarray]:
    """Fit persona types on the development block and return (dev, probs).

    Steps 1-5 of build_persona_types: add campaign_type if missing, split blocks,
    add type columns, fit vocabulary and model, order probabilities by yes-rate.

    Returns dev (with type columns, original index) and ordered probability array.
    """
    if "campaign_type" not in df.columns:
        df = label_campaign_type(df)

    dev, _ = split_blocks(df, seed)
    dev = add_type_columns(dev)

    vocabulary = fit_vocabulary(dev)
    codes = encode(dev, vocabulary)

    model = fit_model(codes, n_types, seed, n_init)

    y = (dev["y"] == "yes").astype(int).values
    probs_raw = model.predict_proba(codes)
    probs = order_by_yes_rate(probs_raw, y)

    return dev, probs


def membership_table(
    dev: pd.DataFrame, probs: np.ndarray,
) -> pd.DataFrame:
    """Build a membership table with customer_id and type probability columns.

    Columns are named type_00, type_01, etc. Rows sorted by customer_id,
    index reset to 0..n-1.
    """
    cols = ["customer_id"] + [f"type_{i:02d}" for i in range(probs.shape[1])]
    table = pd.DataFrame(probs, index=dev.index, columns=cols[1:])
    table.insert(0, "customer_id", dev.index)
    table = table.sort_values("customer_id").reset_index(drop=True)
    return table


def build_persona_types(
    df: pd.DataFrame, n_types: int = N_TYPES, seed: int = 0,
    n_init: int = N_INIT,
) -> dict[str, Any]:
    """Run the full persona types pipeline and return a JSON-serializable report.

    *df* should be the output of ``add_period`` (with or without campaign_type).
    """
    dev, probs = fit_memberships(df, n_types, seed, n_init)

    # Step 6: compute membership stats.
    top = probs.max(axis=1)

    return {
        "method": "latent class analysis (StepMix)",
        "n_types": n_types,
        "seed": seed,
        "n_init": n_init,
        "dev_rows": len(dev),
        "membership": {
            "mean_top_probability": float(top.mean()),
            "share_blended": float((top < 0.6).mean()),
        },
        "types": profile_types(dev, probs),
    }


def _main() -> None:
    """CLI entry point."""
    csv_path = sys.argv[1]
    output_path = sys.argv[2]

    report = build_persona_types(prepared_data(csv_path))

    with open(output_path, "w") as f:
        json.dump(report, f, indent=2)

    print(f"wrote {output_path}: {len(report['types'])} types")


if __name__ == "__main__":
    _main()
