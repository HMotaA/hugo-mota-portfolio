"""M1 T-114: score the mismatch review (prereg Definitions and Amendment 3; judge-written).

Joins the reviewers' committed own readings and choices to the key in `~/gtm-private/review-keys/key.json` and
writes `results/extraction/review.json` and `reports/extraction/mismatch_review.csv`. Every verdict is labelled
"not independent of the Claude reader" (the reviewers are the same model family). A "truth wrong" verdict never
changes data; it is a proposed correction for Hugo.
"""

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
JUDGE = ROOT / "data/eval/judge"
KEY = Path.home() / "gtm-private/review-keys/key.json"
NUMBER = re.compile(r"^(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)$")
CHOICES = ("A", "B", "both wrong", "unreadable")
LABEL = "not independent of the Claude reader"


def parse_tsv(path: Path) -> dict[int, str]:
    """Return {item: second field} from a reviewer's tab-separated file."""
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            item, text = line.split("\t", 1)
            out[int(item)] = text.strip()
    return out


def own_value(text: str) -> int | None:
    """Return the reviewer's own reading as an integer, or None for '?' or anything not a number."""
    return int(text.replace(",", "")) if NUMBER.match(text) else None


def verdict(item: dict[str, Any], own: int | None, choice: str) -> str:
    """Return the Amendment 3 verdict for one item or control."""
    if choice not in CHOICES:
        return "no valid choice"
    if choice in ("both wrong", "unreadable"):
        return choice
    picked = item["candidates"][0 if choice == "A" else 1]
    if picked == item["truth"]:
        return "chose truth" if item["control"] else "reader wrong"
    if item["control"]:
        return "chose planted value"
    return "truth wrong" if own == item["reader_value"] else "unresolved"


def score(
    key: list[dict[str, Any]], own: dict[int, str], choice: dict[int, str]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Return the summary and one row per item."""
    rows = []
    for k in key:
        v = verdict(k, own_value(own.get(k["item"], "")), choice.get(k["item"], ""))
        rows.append(
            {
                "item": k["item"],
                "control": k["control"],
                "cell": k["cell"],
                "readers": "+".join(k["readers"]),
                "own_reading": own.get(k["item"], ""),
                "verdict": v,
            }
        )
    items = Counter(r["verdict"] for r in rows if not r["control"])
    ctrl = [r for r in rows if r["control"]]
    agree = sum(r["verdict"] == "chose truth" for r in ctrl)
    summary = {
        "label": LABEL,
        "items": sum(items.values()),
        "item_verdicts": dict(sorted(items.items())),
        "controls": len(ctrl),
        "controls_chose_truth": agree,
        "controls_verdicts": dict(sorted(Counter(r["verdict"] for r in ctrl).items())),
    }
    return summary, rows


def main() -> int:
    """CLI: score the committed review and write the result files."""
    key = json.loads(KEY.read_text(encoding="utf-8"))
    own: dict[int, str] = {}
    choice: dict[int, str] = {}
    for f in sorted((JUDGE / "own").glob("packet-*.tsv")):
        own |= parse_tsv(f)
        choice |= parse_tsv(JUDGE / "choice" / f.name)
    summary, rows = score(key, own, choice)
    (ROOT / "results/extraction/review.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    with (ROOT / "reports/extraction/mismatch_review.csv").open("w", encoding="utf-8", newline="") as fh:
        fh.write("# rule_commit 6e399ed (Amendment 3); " + LABEL + "\n")
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows([r for r in rows if not r["control"]])
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
