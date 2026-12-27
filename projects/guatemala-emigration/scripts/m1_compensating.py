"""M1 T-113: compensating-error rate by planted pairs (prereg Amendment 2; descriptive, no bar).

Reads the 120 test columns, the published values (`data/cells/index.jsonl`), the cell neighbours as the scorer
defines them, and the measured error types (`reports/extraction/error_types.csv`, representative and hard sets, pooled
over the single readers). Writes `results/extraction/compensating.json`.
"""

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import m1_score as ms  # noqa: E402 - after the path insert

from src import eval_compensating as ec  # noqa: E402
from src import eval_extraction as ev  # noqa: E402

SINGLE = ("vision_ocr", "qwen", "claude_blind", "row_qwen")


def type_counts(path: Path) -> dict[str, int]:
    """Return the pooled count per error type over the single readers' representative and hard sets."""
    counts: Counter[str] = Counter()
    lines = [x for x in path.read_text(encoding="utf-8").splitlines() if x and not x.startswith("#")]
    for line in lines[1:]:
        reader, set_name, kind, n = line.rsplit(",", 3)
        if reader in SINGLE and set_name in ("representative", "hard"):
            counts[kind] += int(n)
    return dict(counts)


def check_columns(cols: list[dict[str, Any]], values: dict[str, int]) -> None:
    """Raise when a test column's published values do not sum to its printed check."""
    off = [c for c in cols if sum(values[i] for i in c["cell_ids"]) != c["printed_check"]]
    if off:
        raise ValueError(f"{len(off)} test columns whose published values do not sum to the printed check")


def main(out_root: Path = ROOT) -> dict[str, object]:
    """Compute the rate and write compensating.json; return it."""
    index = ms.jl("data/cells/index.jsonl")
    values = {r["cell_id"]: r["value"] for r in index}
    nb = {k: {"row": sorted(v["row"]), "column": sorted(v["column"])} for k, v in ms.neighbours(index).items()}
    cols = ms.jl("data/eval/columns_test.jsonl")
    check_columns(cols, values)
    counts = type_counts(ROOT / "reports/extraction/error_types.csv")
    got = ec.rate(cols, values, nb, counts)
    lo, hi = ev.wilson(int(got["unchanged"]), int(got["pairs"]))
    res = {
        "rule_commit": "6e399ed",
        "amendment": 2,
        "label": "descriptive, no bar",
        "seed": ec.SEED,
        "columns": len(cols),
        "type_counts": {k: counts[k] for k in sorted(counts)},
        "planted_types": sorted(k for k in counts if k not in ec.SKIP and counts[k] > 0),
        **got,
        "wilson": [lo, hi],
    }
    out = out_root / "results/extraction"
    out.mkdir(parents=True, exist_ok=True)
    (out / "compensating.json").write_text(json.dumps(res, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: r[k] for k in ("pairs", "unchanged", "share", "wilson")}))
