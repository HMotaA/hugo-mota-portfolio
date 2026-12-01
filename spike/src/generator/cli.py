"""Command-line interface: generate synthetic data and run all checks."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from spike.src.clean import prepared_data
from spike.src.clustering import split_blocks

from .effects import (
    NOT_VISIBLE,
    add_flags,
    build_passed,
    history_exact,
    public_report,
    recoverability,
    states_of,
    switch_off_effects,
)
from .inputs import SEALED_PARAMS, load_params, select_inputs, write_meta
from .leak import leak_alarm
from .notes import generate_notes, note_features
from .offers import load_offers
from .sampling import generate_history, generate_responses
from .traits import generate_traits


def development_block(csv_path: str | Path) -> pd.DataFrame:
    """Load raw data and return the 2008-09 development block."""
    dev, _ = split_blocks(prepared_data(csv_path), seed=0)
    return dev.sort_index()


def run(
    csv_path: str | Path,
    out_dir: str | Path,
    reports_dir: str | Path,
    known_effects_path: str | Path,
    limit: int | None = None,
) -> tuple[bool, dict[str, Any]]:
    """Generate all synthetic data and run checks for the development block."""
    params = load_params()
    catalogue = load_offers()
    dev = development_block(csv_path)

    if limit is not None:
        dev = dev.iloc[:limit]

    inputs = select_inputs(dev)
    traits = generate_traits(inputs, params)
    history = generate_history(inputs, traits, catalogue, params)
    responses = generate_responses(inputs, traits, catalogue, params)

    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    notes, note_sources = generate_notes(traits, params)
    for name, frame in [("traits.csv.gz", traits), ("history.csv.gz", history),
                         ("responses.csv.gz", responses), ("notes.csv.gz", notes),
                         ("note_sources.csv.gz", note_sources)]:
        frame.to_csv(str(out_path / name), index=False)

    meta = write_meta(out_dir, SEALED_PARAMS, params["noise_scale"], len(inputs), params["global_seed"])

    states = states_of(inputs, traits)
    results = recoverability(add_flags(history, history_exact(states, catalogue, params), inputs, traits, params))
    effects = switch_off_effects(states, catalogue, params)
    leak = leak_alarm(inputs, traits, (dev["y"] == "yes").to_numpy(),
                      note_counts=note_features(note_sources, traits["customer_id"].to_numpy()))

    Path(known_effects_path).parent.mkdir(parents=True, exist_ok=True)
    with open(Path(known_effects_path), "w") as f:
        json.dump({"params_sha256": meta["params_sha256"], "switch_off": effects, "contrasts": results},
                  f, indent=2)

    public = {
        "params_sha256": meta["params_sha256"],
        "n_customers": len(inputs),
        "recoverability": public_report(results),
        "leak_alarm": {"passed": leak["passed"], "lo_95": leak["lo_95"], "hi_95": leak["hi_95"]},
    }

    Path(reports_dir).mkdir(parents=True, exist_ok=True)
    with open(Path(reports_dir) / "generator_checks.json", "w") as f:
        json.dump(public, f, indent=2)

    passed = build_passed(results, leak["passed"])

    return passed, public


def main() -> None:
    """Parse CLI arguments and run the generator pipeline."""
    parser = argparse.ArgumentParser(description="Generate synthetic data and run checks")
    parser.add_argument("csv", help="Path to raw bank-additional-full.csv")
    parser.add_argument("out_dir", help="Output directory for generated data")
    parser.add_argument("--reports", default="reports", help="Directory for public reports (default: reports)")
    parser.add_argument("--known-effects", default="sealed/known_effects.json",
                        help="Path for sealed known effects JSON (default: sealed/known_effects.json)")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of customers (default: all)")
    args = parser.parse_args()

    passed, public = run(args.csv, args.out_dir, args.reports, args.known_effects, args.limit)

    n = public["n_customers"]
    failed_recoverability = [name for name, r in public["recoverability"].items() if not r["passed"]]
    leak_failed = not public["leak_alarm"]["passed"]

    if passed:
        hidden = [name for name, r in public["recoverability"].items() if r["verdict"] == NOT_VISIBLE]
        note = f"; {NOT_VISIBLE}: {', '.join(hidden)}" if hidden else ""
        print(f"generated {n} customers; checks PASSED{note}")
    else:
        parts = list(failed_recoverability)
        if leak_failed:
            parts.append("LEAK ALARM")
        print(f"generated {n} customers; checks FAILED (failed: {', '.join(parts)})")

    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
