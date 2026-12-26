"""M2 T-206: score the reader network under docs/prereg-reader.md (judge-written; the rule's analysis script).

Reads the network's readings (`<runs>/<run>/preds.jsonl` and `card.json`, written by `scripts/m2_predict.py`), the
SVM baseline's readings (`<runs>/svm/preds.jsonl`), M1's readings and gates (`scripts/m1_score.py`), the cell index
and M1's sets. Writes `results/reader/run_result.json` and `reports/reader/{scores,seeds,robustness,error_types}.csv`
under the output root.

Usage: python scripts/m2_score.py [runs_root [out_root]]   (defaults: models/reader and the project folder)
"""

import csv
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import eval_extraction as ev  # noqa: E402 - after the path insert
from src import reader_data as rd  # noqa: E402

_spec = importlib.util.spec_from_file_location("m1_score", ROOT / "scripts" / "m1_score.py")
if _spec is None or _spec.loader is None:
    raise ImportError("scripts/m1_score.py not found")
m1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m1)

RULE_FILE = "docs/prereg-reader.md"


def rule_commit() -> str:
    """Return the short hash of the commit that first added the rule file (git ancestry is the proof)."""
    out = subprocess.run(  # noqa: S603 - fixed arguments
        ["git", "log", "--diff-filter=A", "--format=%h", "--", RULE_FILE],  # noqa: S607 - git on the PATH
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    if not out:
        raise ValueError(f"{RULE_FILE} is not committed: no result without its rule")
    return out[-1]


RULE_COMMIT = rule_commit()
SEEDS = ("seed1", "seed2", "seed3")
RUNS = (*SEEDS, "seed1_repeat", "seed1_noa1")
ECE_BINS = 15
REPEAT_MAX = 0.001
R4_MARGIN = 0.001
SMALLEST = 0.005  # the smallest difference in error that matters
EDGE_COLS, INK = 2, 140


def load_preds(runs: Path, run: str) -> dict[str, dict[str, Any]]:
    """Return {cell id: reading} for one run folder."""
    path = runs / run / "preds.jsonl"
    return {r["cell_id"]: r for r in (json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x)}


def rate_upper(wrong: list[int], pages: list[int]) -> tuple[float, float]:
    """Return the error and its upper bound: the larger of the Wilson bound and the page bootstrap's 97.5th."""
    k, n = sum(wrong), len(wrong)
    upper = ev.wilson(k, n)[1]
    if k:
        upper = max(upper, float(np.percentile(ev.page_bootstrap(pages, [wrong]), 97.5)))
    return k / n, upper


def ece(probs: list[float], rights: list[int], bins: int = ECE_BINS) -> float:
    """Return the expected calibration error over equal-width probability bins."""
    p, r = np.asarray(probs, dtype=float), np.asarray(rights, dtype=float)
    idx = np.minimum((p * bins).astype(int), bins - 1)
    total = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            total += m.mean() * abs(p[m].mean() - r[m].mean())
    return float(total)


def vote(readings: list[int | None]) -> int | None:
    """Return the value given by at least two readers and by more readers than any other value, else None."""
    counts = Counter(v for v in readings if v is not None).most_common()
    if not counts or counts[0][1] < 2 or (len(counts) > 1 and counts[1][1] == counts[0][1]):  # noqa: PLR2004
        return None
    return counts[0][0]


def edge_ink(crop: Path) -> bool:
    """Return True when the crop has ink in its outer EDGE_COLS columns on either side."""
    a = np.asarray(Image.open(crop).convert("L"))
    return bool((a[:, :EDGE_COLS] < INK).any() or (a[:, -EDGE_COLS:] < INK).any())


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    """Write rows (same keys) as CSV with a rule_commit column."""
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = ["rule_commit", *rows[0].keys()] if rows else ["rule_commit"]
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({"rule_commit": RULE_COMMIT, **r})


Preds = dict[str, dict[str, Any]]  # cell id -> one reading: value, text and, for the network, its probabilities


@dataclass
class Sets:
    """The cells each rule is read on, with their truth."""

    by_id: dict[str, dict[str, Any]]
    truth: dict[str, int]
    hard: list[dict[str, Any]]
    hard_cells: list[str]
    rep: list[str]
    test_cells: list[str]
    crops: dict[str, str]
    neighbours: dict[str, dict[str, set[int]]]

    @property
    def htruth(self) -> dict[str, int]:
        """The hard set's truth per cell."""
        return {r["cell_id"]: r["truth"] for r in self.hard}

    @property
    def rep_pages(self) -> list[int]:
        """The page of each representative cell."""
        return [self.by_id[c]["page"] for c in self.rep]

    def rep_wrong(self, p: Preds) -> list[int]:
        """Return 1 per representative cell read wrong, else 0."""
        return [int(not ev.right(p[c]["value"], self.truth[c])) for c in self.rep]


def is_test_cell(r: dict[str, Any], pages_split: dict[str, str]) -> bool:
    """Return True for a verified cell with a box on a test page."""
    if pages_split.get(str(r["page"])) != "test" or r["box"] is None or r["value"] is None:
        return False
    return str(r["estado"]).startswith("verificado")


def load_sets() -> Sets:
    """Read the cell index, M1's sets, the read list and the page split."""
    index = m1.jl("data/cells/index.jsonl")
    pages_split = json.loads((ROOT / "data/eval/page_split.json").read_text(encoding="utf-8"))["pages"]
    crops = {r["cell_id"]: r["crop"] for r in m1.jl("data/eval/read_list.jsonl")}
    hard = m1.jl("data/eval/hard_set.jsonl")
    return Sets(
        by_id={r["cell_id"]: r for r in index},
        truth={r["cell_id"]: r["value"] for r in index if r["value"] is not None},
        hard=hard,
        hard_cells=[r["cell_id"] for r in hard if r["cell_id"] in crops],
        rep=[r["cell_id"] for r in m1.jl("data/eval/representative.jsonl")],
        test_cells=sorted({r["cell_id"] for r in index if is_test_cell(r, pages_split)}),
        crops=crops,
        neighbours=m1.neighbours(index),
    )


def score(sets: Sets, p: Preds) -> dict[str, Any]:
    """Return one run's errors on the representative and hard sets and, with probabilities, its calibration."""
    wrong = sets.rep_wrong(p)
    err, upper = rate_upper(wrong, sets.rep_pages)
    htruth, n_hard = sets.htruth, len(sets.hard_cells)
    hright = [int(ev.right(p[c]["value"], htruth[c])) for c in sets.hard_cells]
    res: dict[str, Any] = {"rep_n": len(sets.rep), "rep_wrong": sum(wrong), "rep_error": err, "rep_upper": upper}
    res |= {"hard_n": n_hard, "hard_right": sum(hright), "hard_exact": sum(hright) / n_hard}
    for st in ("page 89", "other"):
        sub = [x for x, c in zip(hright, sets.hard_cells, strict=True) if m1.by_hard(sets.hard, c) == st]
        res[f"hard_{st.replace(' ', '')}"] = f"{sum(sub)} of {len(sub)}"
    if "prob" in next(iter(p.values())):
        cells = sets.test_cells
        probs = [p[c]["prob"] for c in cells]
        rights = [int(ev.right(p[c]["value"], sets.truth[c])) for c in cells]
        res |= {"ece": ece(probs, rights), "mean_prob": float(np.mean(probs)), "accuracy": float(np.mean(rights))}
        res |= {"ece_t1": ece([p[c]["prob_t1"] for c in cells], rights), "test_cells": len(cells)}
    return res


def masked_reads(sets: Sets, reads: dict[str, dict[str, int | None]]) -> dict[str, dict[str, int | None]]:
    """Return the voters' readings that count (M1's Amendment 4 masks)."""
    rounds, _, counted = m1.gates(reads, sets.truth)
    cell_set = {r["cell_id"]: "hard" for r in sets.hard} | dict.fromkeys(sets.rep, "representative")
    for name in ("columns_test", "columns_validation"):  # the same order as scripts/m1_score.py
        cell_set |= {c: name for col in m1.jl(f"data/eval/{name}.jsonl") for c in col["cell_ids"]}
    return dict(m1.counting_reads(reads, rounds, counted, cell_set))


def vote_error(sets: Sets, values: list[int | None]) -> float:
    """Return the share wrong among the representative cells the vote covers (0 when it covers none)."""
    wrong = [int(not ev.right(v, sets.truth[c])) for v, c in zip(values, sets.rep, strict=True) if v is not None]
    return sum(wrong) / len(wrong) if wrong else 0.0


def r4(sets: Sets, masked: dict[str, dict[str, int | None]], net: Preds) -> dict[str, Any]:
    """Return R4: the vote with the network against M1's vote."""
    old = [vote([masked[r].get(c) for r in ev.VOTERS]) for c in sets.rep]
    new = [vote([*[masked[r].get(c) for r in ev.VOTERS], net[c]["value"]]) for c in sets.rep]
    cov_old, cov_new = [int(v is not None) for v in old], [int(v is not None) for v in new]
    boot = ev.page_bootstrap(sets.rep_pages, [cov_new, cov_old])
    e_old, e_new = vote_error(sets, old), vote_error(sets, new)
    low, high = float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))
    return {
        "covered_old": sum(cov_old),
        "covered_new": sum(cov_new),
        "coverage_diff_ci": [low, high],
        "error_old": e_old,
        "error_new": e_new,
        "verdict": "pass" if low > 0 and e_new - e_old <= R4_MARGIN else "miss",
    }


def against_svm(sets: Sets, net: Preds, svm: Preds, diff: float) -> dict[str, Any]:
    """Return the network's error minus the SVM's, its page-bootstrap interval and its reading in words."""
    boot = ev.page_bootstrap(sets.rep_pages, [sets.rep_wrong(net), sets.rep_wrong(svm)])
    lo, hi = float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))
    reading = "inconclusive"
    if lo > -SMALLEST and hi < SMALLEST:
        reading = "no meaningful difference"
    elif hi < -SMALLEST or lo > SMALLEST:
        reading = "meaningful difference"
    return {"diff": diff, "ci": [lo, hi], "reading": reading}


def vision_error(sets: Sets, vision: dict[str, int | None]) -> float:
    """Return Vision OCR's error on the hard cells; raise when it did not read them all (R5 would pass on no data)."""
    missing = [c for c in sets.hard_cells if c not in vision]
    if missing:
        raise ValueError(f"vision_ocr has no reading of {len(missing)} of {len(sets.hard_cells)} hard cells")
    htruth = sets.htruth
    return sum(not ev.right(vision[c], htruth[c]) for c in sets.hard_cells) / len(sets.hard_cells)


def rule_verdicts(s: dict[str, Any], bars: dict[str, float], vote_verdict: str, vision: float) -> dict[str, str]:
    """Return the verdict of every rule R1 to R5."""
    held = {
        "R1": s["rep_error"] <= bars["R1_error_max"] and s["rep_upper"] <= bars["R1_upper_ci_max"],
        "R2": s["hard_exact"] >= bars["R2_hard_exact_min"],
        "R3": s["ece"] <= bars["R3_ece_max"],
        "R4": vote_verdict == "pass",
        "R5": 1 - s["hard_exact"] <= vision,
    }
    return {rule: "pass" if ok else "miss" for rule, ok in held.items()}


def error_types(sets: Sets, readers: dict[str, Preds]) -> list[dict[str, Any]]:
    """Return error_types.csv: the kinds of wrong readings per reader and set."""
    out: list[dict[str, Any]] = []
    for name, p in readers.items():
        for set_name, cells, tr in (
            ("representative", sets.rep, sets.truth),
            ("hard", sets.hard_cells, sets.htruth),
        ):
            kinds = Counter(
                ev.error_type(tr[c], p[c]["value"], p[c].get("text", ""), sets.neighbours.get(c))
                for c in cells
                if not ev.right(p[c]["value"], tr[c])
            )
            out += [{"reader": name, "set": set_name, "type": k, "count": v} for k, v in sorted(kinds.items())]
    return out


def rep_parts(sets: Sets, reads: dict[str, dict[str, int | None]]) -> dict[str, list[str]]:
    """Return the parts of the representative set: table family, page tilt, readers in dispute, ink at the edge."""
    parts: dict[str, list[str]] = defaultdict(list)
    qwen, claude = reads.get("qwen", {}), reads.get("claude_blind", {})
    for c in sets.rep:
        cell = sets.by_id[c]
        parts[f"family {cell['cuadro'][0]}"].append(c)
        parts["tilted pages" if cell["tilted_page"] else "straight pages"].append(c)
        if qwen.get(c) != claude.get(c):
            parts["Qwen and Claude disagree"].append(c)
        if edge_ink(ROOT / "data/cells/crops" / sets.crops[c]):
            parts["ink in the outer 2 columns"].append(c)
    return parts


def robustness(
    sets: Sets, reads: dict[str, dict[str, int | None]], preds: dict[str, Preds], net: Preds
) -> list[dict[str, Any]]:
    """Return robustness.csv: the network's error on parts of the representative set, and two other runs' on all."""
    named = rep_parts(sets, reads)
    named["decoys"] = [
        d["cell_id"] for d in m1.jl("data/eval/decoys.jsonl") if d["cell_id"] in net and d["cell_id"] in sets.truth
    ]
    families = sorted(k for k in named if k.startswith("family "))
    order = ("tilted pages", "straight pages", "decoys", "Qwen and Claude disagree", "ink in the outer 2 columns")
    parts = [(k, named.get(k, []), net) for k in (*families, *order)]
    parts += [
        ("seed1 without verificado A1", sets.rep, preds["seed1_noa1"]),
        ("seed1 repeat", sets.rep, preds["seed1_repeat"]),
    ]
    out = []
    for name, cells, p in parts:
        k = sum(not ev.right(p[c]["value"], sets.truth[c]) for c in cells)
        out.append({"check": name, "n": len(cells), "wrong": k, "error": k / len(cells) if cells else None})
    return out


def shared_misses(sets: Sets, reads: dict[str, dict[str, int | None]], net: Preds) -> list[str]:
    """Return the representative cells the network misses with the very value Qwen and Claude also gave."""
    qwen, claude = reads.get("qwen", {}), reads.get("claude_blind", {})
    missed = [c for c, wrong in zip(sets.rep, sets.rep_wrong(net), strict=True) if wrong]
    return [c for c in missed if net[c]["value"] is not None and net[c]["value"] == qwen.get(c) == claude.get(c)]


def seed_table(scored: dict[str, dict[str, Any]], cards: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Return seeds.csv: every run's scores beside its training card."""
    return [
        {
            "run": run,
            **{k: scored[run][k] for k in ("rep_error", "rep_upper", "hard_exact", "ece")},
            **{k: cards[run][k] for k in ("best_val_cer", "best_epoch", "temperature")},
        }
        for run in RUNS
    ]


def score_table(median: str, s: dict[str, Any], svm: dict[str, Any]) -> list[dict[str, Any]]:
    """Return scores.csv: the median network and the SVM baseline."""
    keys = ("rep_n", "rep_wrong", "rep_error", "rep_upper", "hard_exact")
    return [
        {"reader": f"network ({median})", **{k: s[k] for k in keys}, "ece": s["ece"]},
        {"reader": "svm", **{k: svm[k] for k in keys}, "ece": ""},
    ]


def run_files(runs: Path) -> dict[str, Any]:
    """Return each seed's speed record and the hash of every run's readings."""
    hashes = {run: hashlib.sha256((runs / run / "preds.jsonl").read_bytes()).hexdigest() for run in (*RUNS, "svm")}
    speed = {run: json.loads((runs / run / "speed.json").read_text(encoding="utf-8")) for run in SEEDS}
    return {"speed": speed, "preds_sha256": hashes}


def main(argv: list[str]) -> int:
    """CLI: score every run and write the results and reports."""
    from src.reader_train import char_error_rate  # noqa: PLC0415 - imports torch, which only scoring needs

    runs = Path(argv[0]) if argv else ROOT / "models/reader"
    out_root = Path(argv[1]) if len(argv) > 1 else ROOT
    bars = yaml.safe_load((ROOT / "config/reader.yaml").read_text(encoding="utf-8"))["bars"]
    sets = load_sets()
    preds = {run: load_preds(runs, run) for run in RUNS}
    cards = {run: json.loads((runs / run / "card.json").read_text(encoding="utf-8")) for run in RUNS}
    svm = load_preds(runs, "svm")
    first_read = datetime.now(UTC).isoformat(timespec="seconds")
    scored = {run: score(sets, preds[run]) for run in RUNS}
    svm_scored = score(sets, svm)
    order = sorted(SEEDS, key=lambda r: (scored[r]["rep_error"], cards[r]["best_val_cer"], int(r[4:])))
    median = order[1]
    net, s = preds[median], scored[median]
    gap = abs(cards["seed1"]["best_val_cer"] - cards["seed1_repeat"]["best_val_cer"])
    reads = m1.load_reads()
    vision = vision_error(sets, reads.get("vision_ocr", {}))
    with_vote = r4(sets, masked_reads(sets, reads), net)
    verdicts = rule_verdicts(s, bars, with_vote["verdict"], vision)
    cer = char_error_rate([net[c]["text"] for c in sets.rep], [rd.label_text(sets.truth[c]) for c in sets.rep])
    result: dict[str, Any] = {
        "rule_commit": RULE_COMMIT,
        "first_read_utc": first_read,
        "median_seed": median,
        "seed_order_by_rep_error": order,
        "repeatability": {"gap": gap, "within": gap <= REPEAT_MAX},
        "verdicts": verdicts,
        "network": {**s, "rep_cer": cer},
        "svm": svm_scored,
        "network_minus_svm": against_svm(sets, net, svm, s["rep_error"] - svm_scored["rep_error"]),
        "vision_hard_error": vision,
        "R4": with_vote,
        **run_files(runs),
        "misses_agreeing_with_qwen_and_claude": shared_misses(sets, reads, net),
    }
    out = out_root / "results/reader"
    out.mkdir(parents=True, exist_ok=True)
    (out / "run_result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    reports = out_root / "reports/reader"
    write_csv(reports / "scores.csv", score_table(median, s, svm_scored))
    write_csv(reports / "seeds.csv", seed_table(scored, cards))
    write_csv(reports / "robustness.csv", robustness(sets, reads, preds, net))
    write_csv(reports / "error_types.csv", error_types(sets, {median: net, "svm": svm}))
    print(json.dumps({"median_seed": median, **verdicts}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
