"""M2 T-207 (judge-written): the 20-crop gallery of the median seed, descriptive (docs/prereg-reader.md Results).

Draws, with seed 20261218, 10 of the representative cells the network read wrong, 5 hard-set cells it read right and
5 it read wrong; copies their crops to reports/reader/gallery/ and writes reports/reader/gallery.md with the printed
value, the network's reading and its probability. Usage: python scripts/m2_gallery.py
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261218


def jl(rel: str) -> list[dict]:
    """Return the rows of a JSON-lines file under the project folder."""
    return [json.loads(x) for x in (ROOT / rel).read_text(encoding="utf-8").splitlines() if x]


def draw(rng: np.random.Generator, cells: list[str], k: int) -> list[str]:
    """Return k cells drawn without replacement, in sorted order (all of them when there are k or fewer)."""
    return sorted(rng.choice(sorted(cells), min(k, len(cells)), replace=False).tolist())


def groups(preds: dict[str, dict], crops: dict[str, str]) -> list[tuple[str, list[str], dict[str, int]]]:
    """Return the three drawn groups: title, cells and the printed value of every cell of its set."""
    truth = {r["cell_id"]: r["value"] for r in jl("data/cells/index.jsonl")}
    rep = [r["cell_id"] for r in jl("data/eval/representative.jsonl")]
    hard = {r["cell_id"]: r["truth"] for r in jl("data/eval/hard_set.jsonl") if r["cell_id"] in crops}
    hard_right = [c for c, t in hard.items() if preds[c]["value"] == t]
    rng = np.random.default_rng(SEED)
    return [
        ("Representative cells read wrong", draw(rng, [c for c in rep if preds[c]["value"] != truth[c]], 10), truth),
        ("Hard cells read right", draw(rng, hard_right, 5), hard),
        ("Hard cells read wrong", draw(rng, sorted(set(hard) - set(hard_right)), 5), hard),
    ]


def section(
    title: str, cells: list[str], labels: dict[str, int], preds: dict[str, dict], images: dict[str, str]
) -> list[str]:
    """Return one group's lines of the page: title, table head and a row per cell."""
    lines = ["", f"## {title}", "", "| Crop | Printed | Network read | Probability |", "|---|---|---|---|"]
    for c in cells:
        p = preds[c]
        read = p["text"] or "(nothing)"
        lines.append(f"| ![crop](gallery/{images[c]}) | {labels[c]:,} | {read} | {p['prob']:.3f} |")
    return lines


def main() -> int:
    """Write the gallery."""
    result = json.loads((ROOT / "results/reader/run_result.json").read_text(encoding="utf-8"))
    run = result["median_seed"]
    preds = {r["cell_id"]: r for r in jl(f"models/reader/{run}/preds.jsonl")}
    crops = {r["cell_id"]: r["crop"] for r in jl("data/eval/read_list.jsonl")}
    drawn = groups(preds, crops)
    images = {c: hashlib.sha256(c.encode("utf-8")).hexdigest()[:20] + ".png" for _, cells, _ in drawn for c in cells}
    out = ROOT / "reports/reader/gallery"
    out.mkdir(parents=True, exist_ok=True)
    for c, name in images.items():
        shutil.copyfile(ROOT / "data/cells/crops" / crops[c], out / name)
    lines = [
        f"rule_commit: {result['rule_commit']}",
        "",
        f"# Reader network gallery ({run}, descriptive)",
        "",
        f"Drawn with seed {SEED} by `scripts/m2_gallery.py`. Probability is at the fitted temperature.",
    ]
    for title, cells, labels in drawn:
        lines += section(title, cells, labels, preds, images)
    (ROOT / "reports/reader/gallery.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"gallery: {sum(len(g[1]) for g in drawn)} crops")
    return 0


if __name__ == "__main__":
    sys.exit(main())
