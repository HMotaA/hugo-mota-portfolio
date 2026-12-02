"""Simulator inputs export: reads only real data and the forest report.

Never imports spike.src.generator or touches restricted model artifacts.
"""

import argparse
import json
import os
from typing import Any

import pandas as pd

from spike.src import forest as F
from spike.src.clean import file_sha256, prepared_data
from spike.src.persona_types import N_INIT, N_TYPES, fit_memberships, membership_table


def run_export(
    csv_path: str, out_dir: str, forest_report_path: str,
    n_types: int = N_TYPES, n_init: int = N_INIT,
    n_forests: int = F.N_BOOTSTRAP_FORESTS,
) -> dict[str, Any]:
    """Export persona-type memberships and standardized forest predictions.

    Writes memberships.csv.gz, standardized_forest.csv.gz and meta.json to out_dir.
    Returns the metadata dict written to meta.json.
    """
    # 1. Read forest report
    with open(forest_report_path) as f:
        report = json.load(f)
    settings = report["chosen"]
    n_trees = report["n_trees"]

    # 2. Fit memberships
    dev, probs = fit_memberships(prepared_data(csv_path), n_types, 0, n_init)
    memberships = membership_table(dev, probs)

    # 3. Standardized forest predictions
    dev_sorted = dev.sort_index()
    customer_ids = list(dev_sorted.index)
    X, y = F.feature_frame(dev_sorted), F.target(dev_sorted)
    boot = F.bootstrap_predictions(
        X, y, settings, n_trees, n_forests, X_predict=F.standardized(X),
    )

    # 4. Build forest table
    fcols = [f"forest_{i:02d}" for i in range(n_forests)]
    forest_df = pd.DataFrame(boot, columns=fcols)
    forest_df.insert(0, "customer_id", customer_ids)

    # 5. Write CSVs
    os.makedirs(out_dir, exist_ok=True)
    memberships.to_csv(os.path.join(out_dir, "memberships.csv.gz"), index=False)
    forest_df.to_csv(
        os.path.join(out_dir, "standardized_forest.csv.gz"), index=False, na_rep="",
    )

    # 6. Write and return meta.json
    meta = {
        "synthetic": False,
        "n_customers": len(dev),
        "n_types": n_types,
        "n_init": n_init,
        "n_forests": n_forests,
        "standard": {
            "contact": F.STANDARD_CONTACT,
            "campaign_type": F.STANDARD_CAMPAIGN,
        },
        "forest_settings": settings,
        "n_trees": n_trees,
        "source_sha256": file_sha256(csv_path),
    }
    with open(os.path.join(out_dir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    return meta


def main() -> None:
    """CLI entry point for simulator inputs export."""
    parser = argparse.ArgumentParser(description="Export simulator inputs")
    parser.add_argument("csv", help="Path to the raw CSV file")
    parser.add_argument("out_dir", help="Output directory for exported files")
    parser.add_argument(
        "--forest-report", default="reports/forest.json",
        help="Path to the forest report JSON (default: reports/forest.json)",
    )
    args = parser.parse_args()

    result = run_export(args.csv, args.out_dir, args.forest_report)
    print(
        f"simulator inputs: {result['n_customers']} customers, "
        f"{result['n_types']} types, {result['n_forests']} standardized forests "
        f"-> {args.out_dir}"
    )


if __name__ == "__main__":
    main()
