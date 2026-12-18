"""M2 T-206: score the reader network under docs/prereg-reader.md (judge-written; the rule's analysis script).

Reads the network's readings (`<runs>/<run>/preds.jsonl` and `card.json`, written by `scripts/m2_predict.py`), the
SVM baseline's readings (`<runs>/svm/preds.jsonl`), M1's readings and gates (`scripts/m1_score.py`), the cell index
and M1's sets. Writes `results/reader/run_result.json` and `reports/reader/{scores,seeds,robustness,error_types}.csv`
under the output root.

Usage: python scripts/m2_score.py [runs_root [out_root]]   (defaults: models/reader and the project folder)
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter, defaultdict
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


def main(argv: list[str]) -> int:  # noqa: PLR0915 - one linear report, step by step
    """CLI: score every run and write the results and reports."""
    runs = Path(argv[0]) if argv else ROOT / "models/reader"
    out_root = Path(argv[1]) if len(argv) > 1 else ROOT
    bars = yaml.safe_load((ROOT / "config/reader.yaml").read_text(encoding="utf-8"))["bars"]
    index = m1.jl("data/cells/index.jsonl")
    by_id = {r["cell_id"]: r for r in index}
    truth = {r["cell_id"]: r["value"] for r in index if r["value"] is not None}
    hard = m1.jl("data/eval/hard_set.jsonl")
    htruth = {r["cell_id"]: r["truth"] for r in hard}
    rep = [r["cell_id"] for r in m1.jl("data/eval/representative.jsonl")]
    pages_split = json.loads((ROOT / "data/eval/page_split.json").read_text(encoding="utf-8"))["pages"]
    read_list = {r["cell_id"]: r["crop"] for r in m1.jl("data/eval/read_list.jsonl")}
    test_cells = sorted(
        c
        for c, r in by_id.items()
        if pages_split.get(str(r["page"])) == "test"
        and r["box"] is not None
        and r["value"] is not None
        and str(r["estado"]).startswith("verificado")
    )
    hard_cells = [r["cell_id"] for r in hard if r["cell_id"] in read_list]
    nb = m1.neighbours(index)
    preds = {run: load_preds(runs, run) for run in RUNS}
    cards = {run: json.loads((runs / run / "card.json").read_text(encoding="utf-8")) for run in RUNS}
    svm = load_preds(runs, "svm")
    first_read = datetime.now(UTC).isoformat(timespec="seconds")

    def score(p: dict[str, dict[str, Any]]) -> dict[str, Any]:
        wrong = [int(not ev.right(p[c]["value"], truth[c])) for c in rep]
        err, upper = rate_upper(wrong, [by_id[c]["page"] for c in rep])
        hright = [int(ev.right(p[c]["value"], htruth[c])) for c in hard_cells]
        res: dict[str, Any] = {"rep_n": len(rep), "rep_wrong": sum(wrong), "rep_error": err, "rep_upper": upper}
        res |= {"hard_n": len(hard_cells), "hard_right": sum(hright), "hard_exact": sum(hright) / len(hard_cells)}
        for st in ("page 89", "other"):
            sub = [x for x, c in zip(hright, hard_cells, strict=True) if m1.by_hard(hard, c) == st]
            res[f"hard_{st.replace(' ', '')}"] = f"{sum(sub)} of {len(sub)}"
        if "prob" in next(iter(p.values())):
            probs = [p[c]["prob"] for c in test_cells]
            rights = [int(ev.right(p[c]["value"], truth[c])) for c in test_cells]
            res |= {"ece": ece(probs, rights), "mean_prob": float(np.mean(probs)), "accuracy": float(np.mean(rights))}
            res["ece_t1"] = ece([p[c]["prob_t1"] for c in test_cells], rights)
            res["test_cells"] = len(test_cells)
        return res

    scored = {run: score(preds[run]) for run in RUNS}
    svm_scored = score(svm)
    rep_err = {run: scored[run]["rep_error"] for run in SEEDS}
    order = sorted(SEEDS, key=lambda r: (rep_err[r], cards[r]["best_val_cer"], int(r[4:])))
    median = order[1]
    net = preds[median]
    s = scored[median]
    repeat_gap = abs(cards["seed1"]["best_val_cer"] - cards["seed1_repeat"]["best_val_cer"])

    # R4: the vote with the network against M1's vote (Amendment 4 masks)
    reads = m1.load_reads()
    rounds, _, counted = m1.gates(reads, truth)
    cell_set = {r["cell_id"]: "hard" for r in hard} | dict.fromkeys(rep, "representative")
    for name in ("columns_test", "columns_validation"):  # the same order as scripts/m1_score.py
        cell_set |= {c: name for col in m1.jl(f"data/eval/{name}.jsonl") for c in col["cell_ids"]}
    masked = m1.counting_reads(reads, rounds, counted, cell_set)
    old = [vote([masked[r].get(c) for r in ev.VOTERS]) for c in rep]
    new = [vote([*[masked[r].get(c) for r in ev.VOTERS], net[c]["value"]]) for c in rep]
    cov_old, cov_new = [int(v is not None) for v in old], [int(v is not None) for v in new]
    err_old = [int(not ev.right(v, truth[c])) for v, c in zip(old, rep, strict=True) if v is not None]
    err_new = [int(not ev.right(v, truth[c])) for v, c in zip(new, rep, strict=True) if v is not None]
    rep_pages = [by_id[c]["page"] for c in rep]
    cov_boot = ev.page_bootstrap(rep_pages, [cov_new, cov_old])
    e_old = sum(err_old) / len(err_old) if err_old else 0.0
    e_new = sum(err_new) / len(err_new) if err_new else 0.0
    r4: dict[str, Any] = {
        "covered_old": sum(cov_old),
        "covered_new": sum(cov_new),
        "coverage_diff_ci": [float(np.percentile(cov_boot, 2.5)), float(np.percentile(cov_boot, 97.5))],
        "error_old": e_old,
        "error_new": e_new,
    }
    r4["verdict"] = "pass" if r4["coverage_diff_ci"][0] > 0 and e_new - e_old <= R4_MARGIN else "miss"

    vision_hard = [int(not ev.right(reads.get("vision_ocr", {}).get(c), htruth[c])) for c in hard_cells]
    net_svm = ev.page_bootstrap(
        rep_pages,
        [
            [int(not ev.right(net[c]["value"], truth[c])) for c in rep],
            [int(not ev.right(svm[c]["value"], truth[c])) for c in rep],
        ],
    )
    diff = s["rep_error"] - svm_scored["rep_error"]
    lo, hi = float(np.percentile(net_svm, 2.5)), float(np.percentile(net_svm, 97.5))
    smallest = 0.005
    reading = (
        "no meaningful difference"
        if -smallest < lo and hi < smallest
        else ("meaningful difference" if hi < -smallest or lo > smallest else "inconclusive")
    )
    verdicts = {
        "R1": "pass"
        if s["rep_error"] <= bars["R1_error_max"] and s["rep_upper"] <= bars["R1_upper_ci_max"]
        else "miss",
        "R2": "pass" if s["hard_exact"] >= bars["R2_hard_exact_min"] else "miss",
        "R3": "pass" if s["ece"] <= bars["R3_ece_max"] else "miss",
        "R4": r4["verdict"],
        "R5": "pass" if 1 - s["hard_exact"] <= sum(vision_hard) / len(vision_hard) else "miss",
    }
    result: dict[str, Any] = {
        "rule_commit": RULE_COMMIT,
        "first_read_utc": first_read,
        "median_seed": median,
        "seed_order_by_rep_error": order,
        "repeatability": {"gap": repeat_gap, "within": repeat_gap <= REPEAT_MAX},
        "verdicts": verdicts,
        "network": s,
        "svm": svm_scored,
        "network_minus_svm": {"diff": diff, "ci": [lo, hi], "reading": reading},
        "vision_hard_error": sum(vision_hard) / len(vision_hard),
        "R4": r4,
        "speed": {run: json.loads((runs / run / "speed.json").read_text(encoding="utf-8")) for run in SEEDS},
        "preds_sha256": {
            run: hashlib.sha256((runs / run / "preds.jsonl").read_bytes()).hexdigest() for run in (*RUNS, "svm")
        },
    }

    # descriptive: error types, robustness rows, seeds
    types: list[dict[str, Any]] = []
    for name, p in ((median, net), ("svm", svm)):
        for set_name, cells, tr in (("representative", rep, truth), ("hard", hard_cells, htruth)):
            c_types = Counter(
                ev.error_type(tr[c], p[c]["value"], p[c].get("text", ""), nb.get(c))
                for c in cells
                if not ev.right(p[c]["value"], tr[c])
            )
            types += [{"reader": name, "set": set_name, "type": k, "count": v} for k, v in sorted(c_types.items())]
    robust: list[dict[str, Any]] = []

    def row(name: str, cells: list[str], p: dict[str, dict[str, Any]] = net) -> None:
        k = sum(int(not ev.right(p[c]["value"], truth[c])) for c in cells)
        robust.append({"check": name, "n": len(cells), "wrong": k, "error": k / len(cells) if cells else None})

    fams: dict[str, list[str]] = defaultdict(list)
    for c in rep:
        fams[by_id[c]["cuadro"][0]].append(c)
    for fam in sorted(fams):
        row(f"family {fam}", fams[fam])
    row("tilted pages", [c for c in rep if by_id[c]["tilted_page"]])
    row("straight pages", [c for c in rep if not by_id[c]["tilted_page"]])
    decoys = [d["cell_id"] for d in m1.jl("data/eval/decoys.jsonl") if d["cell_id"] in net and d["cell_id"] in truth]
    row("decoys", decoys)
    qe = [c for c in rep if reads.get("qwen", {}).get(c) != reads.get("claude_blind", {}).get(c)]
    row("Qwen and Claude disagree", qe)
    crops_dir = ROOT / "data/cells/crops"
    row("ink in the outer 2 columns", [c for c in rep if edge_ink(crops_dir / read_list[c])])
    row("seed1 without verificado A1", rep, preds["seed1_noa1"])
    row("seed1 repeat", rep, preds["seed1_repeat"])
    agree = [
        c
        for c in rep
        if not ev.right(net[c]["value"], truth[c])
        and net[c]["value"] is not None
        and net[c]["value"] == reads.get("qwen", {}).get(c) == reads.get("claude_blind", {}).get(c)
    ]
    result["misses_agreeing_with_qwen_and_claude"] = agree
    labels = [rd.label_text(truth[c]) for c in rep]
    from src.reader_train import char_error_rate  # noqa: PLC0415 - only needed here

    result["network"]["rep_cer"] = char_error_rate([net[c]["text"] for c in rep], labels)
    seeds_rows = [
        {
            "run": run,
            "rep_error": scored[run]["rep_error"],
            "rep_upper": scored[run]["rep_upper"],
            "hard_exact": scored[run]["hard_exact"],
            "ece": scored[run]["ece"],
            "best_val_cer": cards[run]["best_val_cer"],
            "best_epoch": cards[run]["best_epoch"],
            "temperature": cards[run]["temperature"],
        }
        for run in RUNS
    ]
    score_rows = [
        {
            "reader": f"network ({median})",
            **{k: s[k] for k in ("rep_n", "rep_wrong", "rep_error", "rep_upper")},
            "hard_exact": s["hard_exact"],
            "ece": s["ece"],
        },
        {
            "reader": "svm",
            **{k: svm_scored[k] for k in ("rep_n", "rep_wrong", "rep_error", "rep_upper")},
            "hard_exact": svm_scored["hard_exact"],
            "ece": "",
        },
    ]
    out = out_root / "results/reader"
    out.mkdir(parents=True, exist_ok=True)
    (out / "run_result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    write_csv(out_root / "reports/reader/scores.csv", score_rows)
    write_csv(out_root / "reports/reader/seeds.csv", seeds_rows)
    write_csv(out_root / "reports/reader/robustness.csv", robust)
    write_csv(out_root / "reports/reader/error_types.csv", types)
    print(json.dumps({"median_seed": median, **verdicts}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
