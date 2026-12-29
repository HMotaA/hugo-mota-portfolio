"""Judge check (M4): refit Part 2's 200 department-subset fits one per process, each with its own R stderr log.

Usage: .venv/bin/python scripts/m4_subset_check.py <scratch_dir> <out_json>
Writes one row per subset (id = position in src.part2.subsets order, from 0): departments left out, whether its R
stderr holds "NaNs produced", rows returned and whether every number is finite. Takes about 15 minutes.
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.part2 import DROP, N_SUB, SEED, fit, model_frame, model_specs, subsets
from src.themes import load_config

WORKERS = 12


def frame() -> pd.DataFrame:
    """Return Part 2's model frame on the published development data."""
    return model_frame(
        pd.read_csv("data/derived/dataset_dev.csv"),
        pd.read_csv("data/derived/geo_2002.csv"),
        load_config(Path("config/themes.json")),
    )


def one(job: tuple[int, tuple[int, ...], str]) -> dict[str, Any]:
    """Refit one subset with its own stderr log and return its check row."""
    i, drop, scratch = job
    log = Path(scratch) / f"s{i:03d}.log"
    os.environ["R_STDERR_LOG"] = str(log)
    data = frame()
    out = fit(data[~data["departamento"].isin(drop)], model_specs(), Path("src/glmm.R"), "bam")
    nums = out.select_dtypes("number").to_numpy()
    return {
        "subset": i,
        "departments_left_out": [int(d) for d in drop],
        "warned_nans_dev_resids": "NaNs produced" in log.read_text(encoding="utf-8"),
        "rows": len(out),
        "all_finite": bool(np.isfinite(nums).all()),
    }


def main(argv: list[str]) -> int:
    """Run every subset refit in parallel and write the check JSON."""
    if len(argv) != 2:  # noqa: PLR2004 - the two paths of the usage line
        print("usage: scripts/m4_subset_check.py <scratch_dir> <out_json>", file=sys.stderr)
        return 2
    scratch, out_json = argv[0], Path(argv[1])
    Path(scratch).mkdir(parents=True, exist_ok=True)
    drops = subsets(sorted(frame()["departamento"].unique().tolist()), N_SUB, DROP, SEED)
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        rows = list(pool.map(one, [(i, d, scratch) for i, d in enumerate(drops)]))
    out_json.write_text(json.dumps({"fits": rows}, indent=1) + "\n", encoding="utf-8")
    warned = [r["subset"] for r in rows if r["warned_nans_dev_resids"]]
    bad = [r["subset"] for r in rows if not r["all_finite"]]
    print(json.dumps({"fits": len(rows), "warned": warned, "nonfinite": bad}))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
