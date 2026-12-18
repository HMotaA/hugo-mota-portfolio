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


def main() -> int:
    """Write the gallery."""
    result = json.loads((ROOT / "results/reader/run_result.json").read_text(encoding="utf-8"))
    run = result["median_seed"]
    preds = {r["cell_id"]: r for r in jl(f"models/reader/{run}/preds.jsonl")}
    crops = {r["cell_id"]: r["crop"] for r in jl("data/eval/read_list.jsonl")}
    truth = {r["cell_id"]: r["value"] for r in jl("data/cells/index.jsonl")}
    rep = [r["cell_id"] for r in jl("data/eval/representative.jsonl")]
    hard = {r["cell_id"]: r["truth"] for r in jl("data/eval/hard_set.jsonl") if r["cell_id"] in crops}
    rng = np.random.default_rng(SEED)
    groups = [
        ("Representative cells read wrong", draw(rng, [c for c in rep if preds[c]["value"] != truth[c]], 10), truth),
        ("Hard cells read right", draw(rng, [c for c, t in hard.items() if preds[c]["value"] == t], 5), hard),
        ("Hard cells read wrong", draw(rng, [c for c, t in hard.items() if preds[c]["value"] != t], 5), hard),
    ]
    out = ROOT / "reports/reader/gallery"
    out.mkdir(parents=True, exist_ok=True)
    lines = [
        f"rule_commit: {result['rule_commit']}",
        "",
        f"# Reader network gallery ({run}, descriptive)",
        "",
        f"Drawn with seed {SEED} by `scripts/m2_gallery.py`. Probability is at the fitted temperature.",
    ]
    for title, cells, labels in groups:
        lines += ["", f"## {title}", "", "| Crop | Printed | Network read | Probability |", "|---|---|---|---|"]
        for c in cells:
            name = hashlib.sha256(c.encode("utf-8")).hexdigest()[:20] + ".png"
            shutil.copyfile(ROOT / "data/cells/crops" / crops[c], out / name)
            p = preds[c]
            lines.append(f"| ![crop](gallery/{name}) | {labels[c]:,} | {p['text'] or '(nothing)'} | {p['prob']:.3f} |")
    (ROOT / "reports/reader/gallery.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"gallery: {sum(len(g[1]) for g in groups)} crops")
    return 0


if __name__ == "__main__":
    sys.exit(main())
