"""M1 T-115: one CSV row per interval quoted in docs/results-extraction.md, read from the committed results."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows() -> list[dict[str, object]]:
    """Return name, estimate, low and high (shares, not percentages) for each quoted interval."""
    s = json.loads((ROOT / "results/extraction/run_result.json").read_text(encoding="utf-8"))
    c = json.loads((ROOT / "results/extraction/compensating.json").read_text(encoding="utf-8"))
    out: list[dict[str, object]] = [
        {
            "name": "H2 vote3 minus claude_blind, hard set",
            "est": s["H2"]["difference"],
            "low": s["H2"]["low"],
            "high": s["H2"]["high"],
        },
        {"name": "compensating pairs", "est": c["share"], "low": c["wilson"][0], "high": c["wilson"][1]},
    ]
    for name in ("columns_test", "columns_validation"):
        x = s[name]
        out.append(
            {
                "name": f"{name} accepted",
                "est": x["accepted"] / x["columns"],
                "low": x["wilson"][0],
                "high": x["wilson"][1],
            }
        )
    return out


if __name__ == "__main__":
    with (ROOT / "reports/extraction/intervals.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["name", "est", "low", "high"])
        w.writeheader()
        w.writerows(rows())
    (ROOT / "reports/extraction/intervals.csv.rule").write_text("rule_commit 6e399ed\n", encoding="utf-8")
