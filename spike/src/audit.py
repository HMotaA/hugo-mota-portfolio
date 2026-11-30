"""Audit statistics — Wilson intervals, informative unknowns, rare levels, PSI."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score

from spike.src.clean import (
    TEXT_COLUMNS,
    drop_exact_duplicates,
    file_sha256,
    prepared_data,
    validate,
)
from spike.src.clustering import split_blocks
from spike.src.profile import add_period, load_raw

TEXT_FEATURES = ["job", "marital", "education", "default", "housing", "loan", "contact", "poutcome"]
NUMERIC_FEATURES = ["age", "previous"]
NEAR_DUPLICATE_EXCLUDE = [
    "duration", "campaign", "month", "day_of_week", "emp.var.rate", "cons.price.idx",
    "cons.conf.idx", "euribor3m", "nr.employed", "y", "year", "period", "campaign_type"
]
MIN_POSITIVES = 30
RARE_LEVEL_ROWS = 30

NEAR_DUPLICATE_DEFINITIONS = {
    "customer_attributes_only": NEAR_DUPLICATE_EXCLUDE,
    "all_but_duration_campaign": ["duration", "campaign", "y", "year", "period", "campaign_type"],
    "all_but_duration": ["duration", "y", "year", "period", "campaign_type"],
}

LOOK_ALIKE_COLUMNS = ["age", "job", "marital", "education", "default", "housing", "loan", "contact", "previous",
                      "poutcome", "pdays"]


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson 95% CI for k successes out of n; returns (nan, nan) when n == 0."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    centre = (p + z2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denom
    return (float(centre - half), float(centre + half))


def unknown_tests(dev: pd.DataFrame) -> dict:
    """Return per-column stats for 'unknown' values with Holm-corrected p-values."""
    rows = []
    for col in TEXT_FEATURES:
        if "unknown" not in dev[col].values:
            continue
        unknown = dev[col] == "unknown"
        yes = dev["y"] == "yes"
        k1, n1 = int((yes & unknown).sum()), int(unknown.sum())
        k0, n0 = int((yes & ~unknown).sum()), int((~unknown).sum())
        enough = k1 >= MIN_POSITIVES and k0 >= MIN_POSITIVES
        p = stats.chi2_contingency([[k1, n1 - k1], [k0, n0 - k0]])[1] if enough else float("nan")
        rows.append({
            "column": col,
            "n_unknown": n1,
            "yes_rate_unknown": k1 / n1 if n1 else float("nan"),
            "ci_unknown": wilson(k1, n1),
            "yes_rate_known": k0 / n0 if n0 else float("nan"),
            "ci_known": wilson(k0, n0),
            "enough_positives": enough,
            "p": p,
        })

    # Holm-Bonferroni correction over rows with enough positives only
    enough_rows = [r for r in rows if r["enough_positives"]]
    m = len(enough_rows)

    for row in rows:
        if not row["enough_positives"]:
            row["p_holm"] = float("nan")

    if m > 0:
        sorted_rows = sorted(enough_rows, key=lambda r: r["p"])
        adjusted = [min(1.0, (m - i) * r["p"]) for i, r in enumerate(sorted_rows)]
        # Running max enforces non-decreasing order (standard Holm step-up)
        cur = 0.0
        for i, val in enumerate(adjusted):
            cur = max(cur, val)
            sorted_rows[i]["p_holm"] = cur

    for row in rows:
        ph = row["p_holm"] if row["enough_positives"] else float("nan")
        row["informative"] = bool(row["enough_positives"] and ph < 0.05)

    return {"comparisons": m, "results": rows}


def rare_levels(dev: pd.DataFrame, min_rows: int = RARE_LEVEL_ROWS) -> dict:
    """Return levels with fewer than min_rows occurrences per text-feature column."""
    result = {}
    for col in TEXT_FEATURES:
        rare = {lvl: int(c) for lvl, c in dev[col].value_counts().items() if c < min_rows}
        if rare:
            result[col] = rare
    return result


def psi(dev_values, test_values, bins: int = 10) -> float:
    """Population Stability Index between dev and test distributions."""
    dev_values = pd.Series(dev_values)
    test_values = pd.Series(test_values)

    if pd.api.types.is_numeric_dtype(dev_values):
        edges = np.unique(np.quantile(dev_values, np.linspace(0, 1, bins + 1)))
        edges[0] = -np.inf
        edges[-1] = np.inf
        dev_binned = pd.Series(pd.cut(dev_values, bins=edges))
        test_binned = pd.Series(pd.cut(test_values, bins=edges))
        categories = list(dev_binned.cat.categories)
        dev_shares = [
            dev_binned.value_counts(sort=False).reindex(categories, fill_value=0).get(c, 0) / len(dev_values)
            for c in categories
        ]
        test_shares = [
            test_binned.value_counts(sort=False).reindex(categories, fill_value=0).get(c, 0) / len(test_values)
            for c in categories
        ]
    else:
        all_levels = sorted(set(list(dev_values.unique()) + list(test_values.unique())))
        dev_shares = [dev_values.value_counts().get(l, 0) / len(dev_values) for l in all_levels]
        test_shares = [test_values.value_counts().get(l, 0) / len(test_values) for l in all_levels]

    d = np.array(dev_shares) + 1e-6
    t = np.array(test_shares) + 1e-6
    return float(np.sum((t - d) * np.log(t / d)))


def near_duplicates_across(dev: pd.DataFrame, test: pd.DataFrame,
                           exclude: list[str] = NEAR_DUPLICATE_EXCLUDE) -> dict:
    """Count test rows that exactly match a dev row on the non-excluded columns."""
    cols = sorted(c for c in dev.columns if c not in exclude)
    keys = {tuple(row) for row in dev[cols].astype(str).itertuples(index=False)}
    count = sum(1 for row in test[cols].astype(str).itertuples(index=False) if row in keys)
    return {"columns": cols, "test_rows_matching_a_dev_row": count}


def adversarial_auc(dev: pd.DataFrame, test: pd.DataFrame, seed: int = 0) -> float:
    """Train a classifier to distinguish dev from test rows; return mean AUC."""
    both = pd.concat([dev, test], ignore_index=True)
    X = pd.concat([pd.get_dummies(both[TEXT_FEATURES], dtype=float),
                   both[NUMERIC_FEATURES].astype(float)], axis=1)
    X = X.fillna(0)
    label = [0] * len(dev) + [1] * len(test)
    return float(
        cross_val_score(
            RandomForestClassifier(200, min_samples_leaf=20, random_state=seed, n_jobs=-1),
            X.to_numpy(), label, cv=StratifiedKFold(5, shuffle=True, random_state=seed),
            scoring="roc_auc",
        ).mean()
    )


def data_quality_report(csv_path: str | Path, seed: int = 0) -> dict:
    """Produce a full data-quality report covering source, schema, drift and more."""
    csv_path = Path(csv_path)
    raw = load_raw(csv_path)
    _, dropped = drop_exact_duplicates(add_period(raw))
    df = prepared_data(csv_path)
    dev, test = split_blocks(df, seed)
    locked = df[df["year"] == 2010]

    psis = {c: psi(dev[c], test[c]) for c in TEXT_FEATURES + NUMERIC_FEATURES}
    adv = adversarial_auc(dev, test, seed)

    return {
        "source": {
            "files": [{"name": csv_path.name, "sha256": file_sha256(csv_path), "rows": len(raw)}],
            "license": "CC BY 4.0",
            "citation": "Moro, Cortez & Rita (2014), Decision Support Systems",
            "overlapping_files": ["bank-additional.csv is a random 10% of the full file: never used"],
        },
        "schema": {"passed": not validate(raw), "problems": validate(raw)},
        "missing": {
            "nan_cells": int(raw.isna().sum().sum()),
            "sentinels": {
                **({"pdays": {"value": 999, "count": int((raw["pdays"] == 999).sum())}} if "pdays" in raw.columns else {}),
                **{col: {"value": "unknown", "count": int((raw[col] == "unknown").sum())}
                   for col in TEXT_COLUMNS if (col in raw.columns and (raw[col] == "unknown").sum() > 0)},
            },
        },
        "duplicates": {
            "exact_dropped": len(dropped),
            "dropped_row_ids": dropped,
            "look_alike_rows": int(raw.duplicated(LOOK_ALIKE_COLUMNS, keep=False).sum()),
            "look_alike_columns": LOOK_ALIKE_COLUMNS,
        },
        "order_and_entities": {
            "ordered_by": "date, May 2008 to November 2010",
            "entity_key": None,
            "limitation": "No client id; returning clients (previous > 0) cannot be grouped.",
        },
        "split": {
            "method": "2008-09 stratified 80/20 on campaign_type and y; 2010 locked",
            "reason": "2010 is the time holdout (challenge E8); macro indicators are excluded from models",
            "seed": seed,
            "rows": {"dev": len(dev), "test": len(test), "locked": len(locked)},
            "near_duplicates_across_split": {
                name: near_duplicates_across(dev, test, excl)["test_rows_matching_a_dev_row"]
                for name, excl in NEAR_DUPLICATE_DEFINITIONS.items()
            },
        },
        "drift": {
            "psi": psis,
            "max_psi": max(psis.values()),
            "adversarial_auc": adv,
            "passed": bool(max(psis.values()) < 0.1 and adv < 0.6),
        },
        "dev_only": {
            "unknown_tests": unknown_tests(dev),
            "rare_levels": rare_levels(dev),
            "leakage_dropped": ["duration", "campaign"],
            "base_rate": float((dev["y"] == "yes").mean()),
        },
    }


def main() -> None:
    """CLI entry point: generate a data-quality report from a CSV."""
    parser = argparse.ArgumentParser(description="Data quality report")
    parser.add_argument("csv", help="Path to the CSV file")
    parser.add_argument("--out", default="reports/data_quality.json", help="Output JSON path")
    args = parser.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    report = data_quality_report(args.csv)
    out.write_text(json.dumps(report, indent=2))

    schema_status = "passed" if report["schema"]["passed"] else "FAILED"
    drift_status = "passed" if report["drift"]["passed"] else "FAILED"
    print(f"wrote {out}: schema {schema_status}, {report['duplicates']['exact_dropped']} duplicates dropped, drift {drift_status}")


if __name__ == "__main__":
    main()
