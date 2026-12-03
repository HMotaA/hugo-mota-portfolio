"""E1 step 1 (M6 plan, section 5): the forest predicts the 2008-09 test block, reading NO test-block outcome.

The forest is refit exactly as the 2010 run did (reports/e8/predict_2010.py): forest.json's chosen settings and tree
count, on the full 2008-09 development block, through spike/src/forest.py unchanged. The test block is
split_blocks(data, 0)[1]; its outcome column is dropped before anything else touches it. Writes
reports/e1/predictions_test_block.csv and reports/e1/predictions_test_block.json (SHA-256 of every input and output),
to be committed before step 2 opens the outcomes.

Run from the repo root:  .venv/bin/python reports/e1/predict_test_block.py
"""

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
from spike.src import forest as F  # noqa: E402
from spike.src.clean import prepared_data  # noqa: E402
from spike.src.clustering import split_blocks  # noqa: E402

CSV = REPO / "data/raw/bank-additional-full.csv"
FOREST = REPO / "reports/forest.json"
OUT_CSV, OUT_JSON = HERE / "predictions_test_block.csv", HERE / "predictions_test_block.json"
SITE = REPO / "site/public/data/v1"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def shown_on_site() -> set[int]:
    """Every customer id the site shows (chapters 2 and 3)."""
    ids: set[int] = set()
    for name in ("types", "persona"):
        doc = json.loads((SITE / f"{name}.json").read_text())
        ids |= {c["customer_id"] for t in doc["types"] for c in t["customers"]}
    return ids


def main() -> None:
    if OUT_CSV.exists():
        sys.exit(f"{OUT_CSV.relative_to(REPO)} exists: step 1 runs once.")
    data = prepared_data(CSV)
    dev, test = split_blocks(data, 0)
    test = test.drop(columns=["y"])                                    # no outcome from here on
    assert "y" not in test.columns and len(test) == 7824, len(test)
    assert not set(test.index) & set(dev.index), "test block overlaps the development block"
    assert not set(test.index) & shown_on_site(), "a test-block customer is shown on the site"
    dev = dev.sort_index()
    spec = json.loads(FOREST.read_text())
    model = F.calibrated_model(F.feature_frame(dev), F.target(dev), spec["chosen"], spec["n_trees"])
    p = model.predict_proba(F.feature_frame(test))[:, 1]
    pd.DataFrame({"customer_id": test.index, "forest": p}).to_csv(OUT_CSV, index=False, float_format="%.8f")
    OUT_JSON.write_text(json.dumps({
        "rows": int(len(test)), "mean_predicted": float(p.mean()),
        "settings": spec["chosen"], "n_trees": spec["n_trees"],
        "inputs_sha256": {"data": sha(CSV), "forest_report": sha(FOREST),
                          "forest_code": sha(REPO / "spike/src/forest.py")},
        "predictions_sha256": sha(OUT_CSV)}, indent=2) + "\n")
    print(f"{len(test)} predictions, mean {p.mean():.4f}")


if __name__ == "__main__":
    main()
