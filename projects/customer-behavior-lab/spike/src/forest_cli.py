"""Command-line entry point for the random forest pipeline."""

import argparse
import json
import os

import pandas as pd

from spike.src import forest as F
from spike.src.generator.cli import development_block


def run(
    csv_path: str,
    out_dir: str,
    report_path: str,
    n_iter: int = F.N_ITER,
    n_repeats: int = 3,
    search_trees: int = F.SEARCH_TREES,
    tree_counts: list = F.TREE_COUNTS,
    n_forests: int = F.N_BOOTSTRAP_FORESTS,
    limit: int | None = None,
) -> dict:
    """Run the full forest pipeline and write outputs to disk."""
    dev = development_block(csv_path)
    if limit:
        dev = dev.sample(limit, random_state=0).sort_index()

    X, y = F.feature_frame(dev), F.target(dev)
    splits = F.cv_splits(dev, n_repeats=n_repeats)

    results = F.search(X, y, splits, F.candidates(n_iter), n_trees=search_trees)
    chosen = F.select(results)
    n_trees, curve = F.tree_curve(X, y, chosen, counts=tree_counts)
    oof = F.out_of_fold(X, y, chosen, n_trees, splits)
    boot = F.bootstrap_predictions(X, y, chosen, n_trees, n_forests)
    stability = F.seed_stability(X, y, chosen, n_trees)

    os.makedirs(out_dir, exist_ok=True)
    ids = dev.index.to_numpy()

    pd.DataFrame({"customer_id": ids, "p_yes": oof}).to_csv(
        os.path.join(out_dir, "oof_predictions.csv.gz"), index=False
    )

    boot_cols = {f"forest_{i:02d}": boot[:, i] for i in range(n_forests)}
    pd.concat(
        [pd.Series(ids, name="customer_id")] + [
            pd.Series(v, name=k) for k, v in boot_cols.items()
        ],
        axis=1,
    ).to_csv(
        os.path.join(out_dir, "bootstrap_predictions.csv.gz"),
        index=False,
        na_rep="",
    )

    results.to_csv(os.path.join(out_dir, "search_results.csv"), index=False)

    report = {
        "n_customers": len(dev),
        "n_candidates": len(results),
        "n_folds": 5,
        "chosen": chosen,
        "n_trees": n_trees,
        "tree_curve": curve,
        "curves": F.curves(results),
        "held_out": F.held_out_quality(oof, y),
        "stability": stability,
        "base_rate": float(y.mean()),
        "mean_p_yes": float(oof.mean()),
    }

    os.makedirs(os.path.dirname(os.path.abspath(report_path)), exist_ok=True)
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    return report


def main() -> None:
    """Parse args, run the pipeline, and print a one-line summary."""
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("out_dir")
    ap.add_argument("--report", default="reports/forest.json")
    args = ap.parse_args()

    report = run(args.csv, args.out_dir, args.report)
    chosen = report["chosen"]
    depth = "None" if chosen["max_depth"] is None else chosen["max_depth"]
    print(
        f"forest: depth {depth}, leaf {chosen['min_samples_leaf']}, "
        f"{report['n_trees']} trees; held-out AUC {report['held_out']['auc']:.3f}, "
        f"log-loss {report['held_out']['log_loss']:.4f}"
    )


if __name__ == "__main__":
    main()
