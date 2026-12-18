"""M1 T-112: score every reader on the M1 sets with src/eval_extraction.py (judge-written).

Writes results/extraction/summary.json (H1, H2, H3, gates, columns, speed; `rule_commit` cites the prereg) and
reports/extraction/{readers,strata,errors,gates}.csv. A reader whose reads file is missing is reported as "not run".
Rules: docs/prereg-extraction.md (6e399ed, Amendment 1 at 240bcbb). Scores only; no reading is changed.
"""

import csv
import json
import sys
from collections import Counter, defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import eval_extraction as ev  # noqa: E402 - after the path insert

RULE_COMMIT = "6e399ed"
READS = {
    "vision_ocr": "data/eval/reads/vision/reads.jsonl",
    "qwen": "data/eval/reads/qwen/reads.jsonl",
    "claude_blind": "data/eval/reads/claude/reads.jsonl",
    "row_qwen": "data/eval/reads/row_qwen/reads.jsonl",
}
SETS = ("hard", "representative", "columns_test", "columns_validation")
H2_READERS = ("vision_ocr", "qwen", "claude_blind", "row_qwen")
H3_REP, H3_HARD = 0.005, 0.03


def jl(rel: str) -> list[dict[str, Any]]:
    """Read a JSON-lines file under the project root."""
    return [json.loads(x) for x in (ROOT / rel).read_text(encoding="utf-8").splitlines() if x.strip()]


RAW: dict[str, dict[str, str]] = {}


def load_reads() -> dict[str, dict[str, int | None]]:
    """Return {reader: {cell id: value}} for the readers whose files exist (Claude: decoys included); fill RAW."""
    out: dict[str, dict[str, int | None]] = {}
    for reader, rel in READS.items():
        if (ROOT / rel).exists():
            rows = jl(rel)
            if reader == "claude_blind":
                rows += jl("data/eval/reads/claude/decoys.jsonl")
            out[reader] = {r["cell_id"]: r["value"] for r in rows}
            RAW[reader] = {r["cell_id"]: r["raw"] for r in rows}
    return out


def gates(reads: dict[str, dict[str, int | None]], truth: dict[str, int]) -> tuple[dict, dict, set[str]]:
    """Return machine rounds {reader: {set: round}}, Claude sheet results, and the Claude cells that count."""
    decoys = defaultdict(dict)
    for d in jl("data/eval/decoys.jsonl"):
        decoys[d["set"]][d["cell_id"]] = truth[d["cell_id"]]
    rounds = {r: {s: ev.machine_round(v, decoys[s]) for s in SETS} for r, v in reads.items() if r != "claude_blind"}
    sheets: dict[str, Any] = {}
    counted: set[str] = set()
    if "claude_blind" in reads:
        blind = {s["sheet"]: s["blind"] for s in jl("data/eval/reads/claude/sheets.jsonl")}
        cells = {s["sheet"]: s for s in jl("data/eval/reads/claude/sheet_cells.jsonl")}
        ok = ev.claude_sheets({k: v["decoys"] for k, v in cells.items()}, reads["claude_blind"], truth)
        sheets = {k: {"blind": blind[k], "decoys_all_right": ok[k], "counts": blind[k] and ok[k]} for k in cells}
        counted = {c for k, v in cells.items() if sheets[k]["counts"] for c in v["cells"]}
    return rounds, sheets, counted


def usable(reader: str, set_name: str, rounds: dict, counted: set[str]) -> Callable[[str], bool]:
    """Return a predicate: may this reader's reading of a cell in this set be scored."""
    if reader == "claude_blind":
        return lambda c: c in counted
    if reader == "vote3":
        return lambda c: True
    ok = rounds.get(reader, {}).get(set_name, {}).get("counts", False)
    return lambda c: ok


def scores(reads: dict, cells: list[str], truth: dict[str, int], reader: str) -> list[int]:
    """Return 0/1 per cell for a reader (vote3 from the three voters)."""
    if reader == "vote3":
        vals = [ev.vote3([reads.get(r, {}).get(c) for r in ev.VOTERS])[0] for c in cells]
    else:
        vals = [reads.get(reader, {}).get(c) for c in cells]
    return [int(ev.right(v, truth[c])) for v, c in zip(vals, cells, strict=True)]


def neighbours(index: list[dict[str, Any]]) -> dict[str, dict[str, set[int]]]:
    """Return {cell id: {"row": values above and below, "column": other values of the printed row}}."""
    col = {(r["cuadro"], r["departamento"], r["variable"], r["fila"]): r["value"] for r in index}
    row = defaultdict(list)
    for r in index:
        row[(r["cuadro"], r["page"], r["departamento"], r["fila"])].append(r)
    out = {}
    for r in index:
        k = (r["cuadro"], r["departamento"], r["variable"])
        above = {col.get((*k, r["fila"] + d)) for d in (-1, 1)} - {None}
        beside = {x["value"] for x in row[(r["cuadro"], r["page"], r["departamento"], r["fila"])] if x is not r}
        out[r["cell_id"]] = {"row": above, "column": beside - {None}}
    return out


def main(argv: list[str]) -> int:  # noqa: C901, PLR0912, PLR0915 - one linear report, step by step
    """CLI: score the readers and write the reports."""
    out_root = Path(argv[0]) if argv else ROOT
    index = jl("data/cells/index.jsonl")
    by_id = {r["cell_id"]: r for r in index}
    truth = {r["cell_id"]: r["value"] for r in index if r["value"] is not None}
    hard = jl("data/eval/hard_set.jsonl")
    htruth = {r["cell_id"]: r["truth"] for r in hard}
    reads = load_reads()
    rounds, sheets, counted = gates(reads, truth)
    readers = [*[r for r in READS if r in reads], "vote3"]
    summary: dict[str, Any] = {
        "rule_commit": RULE_COMMIT,
        "readers_run": [r for r in READS if r in reads],
        "not_run": [r for r in READS if r not in reads],
        "gates": {"machine": rounds},
    }
    if sheets:
        summary["gates"]["claude_sheets"] = {
            "sheets": len(sheets),
            "blind": sum(v["blind"] for v in sheets.values()),
            "decoys_all_right": sum(v["decoys_all_right"] for v in sheets.values()),
            "counted": sum(v["counts"] for v in sheets.values()),
        }
    rep = jl("data/eval/representative.jsonl")
    strata = {r["cell_id"]: r["stratum"] for r in rep}
    table, strata_rows, error_rows = [], [], []
    nb = neighbours(index)
    rep_scores: dict[str, dict[str, int]] = {}
    for reader in readers:
        ok = usable(reader, "representative", rounds, counted)
        elig = [c for c in strata if ok(c) and ev.eligible(by_id[c]["lectores"], reader)]
        s = scores(reads, elig, truth, reader)
        rep_scores[reader] = dict(zip(elig, s, strict=True))
        pages = [by_id[c]["page"] for c in elig]
        boot = ev.page_bootstrap(pages, [[1 - x for x in s]]) if elig and s.count(0) else None
        res = ev.h1(s.count(0), len(s), boot) if reader != "vote3" else {"n": 0, "verdict": "descriptive only"}
        every = [c for c in strata if ok(c)]
        s_all = scores(reads, every, truth, reader)
        res["all_cells"] = {"n": len(s_all), "right": sum(s_all)}
        if reader == "vision_ocr":
            res["all_cells"]["note"] = "OCR supplied these labels, so this is an upper bound"
        hcells = [r["cell_id"] for r in hard if usable(reader, "hard", rounds, counted)(r["cell_id"])]
        hs = scores(reads, hcells, htruth, reader)
        res["hard"] = {"n": len(hs), "right": sum(hs), "accuracy": sum(hs) / len(hs) if hs else None}
        for st in ("page 89", "other"):
            sub = [x for x, c in zip(hs, hcells, strict=True) if by_hard(hard, c) == st]
            res["hard"][st] = {"n": len(sub), "right": sum(sub)}
        summary.setdefault("readers", {})[reader] = res
        table.append(
            {
                "reader": reader,
                "rep_eligible": res["n"],
                "rep_wrong": res.get("wrong"),
                "rep_error": res.get("error"),
                "rep_upper": res.get("upper"),
                "h1": res["verdict"],
                "hard_n": res["hard"]["n"],
                "hard_right": res["hard"]["right"],
            }
        )
        per = defaultdict(lambda: [0, 0])
        for c, x in rep_scores[reader].items():
            per[strata[c]][0] += 1
            per[strata[c]][1] += x
        strata_rows += [{"reader": reader, "stratum": k, "n": v[0], "right": v[1]} for k, v in sorted(per.items())]
        if reader != "vote3":
            for set_name, cells, tr in (("representative", elig, truth), ("hard", hcells, htruth)):
                kinds = Counter(
                    ev.error_type(tr[c], reads[reader].get(c), RAW[reader].get(c, ""), nb.get(c))
                    for c in cells
                    if not ev.right(reads[reader].get(c), tr[c])
                )
                error_rows += [{"reader": reader, "set": set_name, "type": k, "n": v} for k, v in sorted(kinds.items())]
    # H2: vote3 against the best single reader on the hard set (paired, stratified page bootstrap).
    singles = [r for r in H2_READERS if r in reads]
    best = max(
        singles,
        key=lambda r: (
            summary["readers"][r]["hard"]["accuracy"] or 0,
            1 - (summary["readers"][r].get("error") or 1),
            -singles.index(r),
        ),
    )
    common = [r["cell_id"] for r in hard if usable(best, "hard", rounds, counted)(r["cell_id"])]
    va, vb = scores(reads, common, htruth, "vote3"), scores(reads, common, htruth, best)
    d = ev.page_bootstrap([by_hard_page(hard, c) for c in common], [va, vb], [by_hard(hard, c) for c in common])
    lo, hi = float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))
    diff = (sum(va) - sum(vb)) / len(common)
    summary["H2"] = {
        "best_single": best,
        "n": len(common),
        "difference": diff,
        "low": lo,
        "high": hi,
        "verdict": "pass" if lo > 0 else ("inconclusive" if hi > 0 else "miss"),
        "small": lo > 0 and diff < H3_HARD,
    }
    # H3: pivot reading against vision_ocr.
    h3 = {"vision_ocr_h1": summary["readers"].get("vision_ocr", {}).get("verdict", "not run")}
    if h3["vision_ocr_h1"] in ("not testable", "not run"):
        h3["verdict"] = "not testable"
    else:
        h3["pairs"] = {}
        for r in [x for x in readers if x != "vision_ocr"]:
            both = [c for c in rep_scores["vision_ocr"] if c in rep_scores[r]]
            a = [rep_scores[r][c] for c in both]
            b = [rep_scores["vision_ocr"][c] for c in both]
            dd = ev.page_bootstrap([by_id[c]["page"] for c in both], [a, b]) if both else np.zeros(1)
            hc = [
                x["cell_id"]
                for x in hard
                if usable(r, "hard", rounds, counted)(x["cell_id"])
                and usable("vision_ocr", "hard", rounds, counted)(x["cell_id"])
            ]
            dh = (
                ev.page_bootstrap(
                    [by_hard_page(hard, c) for c in hc],
                    [scores(reads, hc, htruth, r), scores(reads, hc, htruth, "vision_ocr")],
                    [by_hard(hard, c) for c in hc],
                )
                if hc
                else np.zeros(1)
            )
            h3["pairs"][r] = {
                "rep_n": len(both),
                "rep_high": float(np.percentile(dd, 97.5)),
                "hard_n": len(hc),
                "hard_high": float(np.percentile(dh, 97.5)),
            }
        holds = h3["vision_ocr_h1"] == "pass" and all(
            v["rep_high"] < H3_REP and v["hard_high"] < H3_HARD for v in h3["pairs"].values()
        )
        h3["verdict"] = "holds" if holds else "does not hold"
    summary["H3"] = h3
    # Column sets: acceptance by two-of-three agreement and the printed check.
    for set_name in ("columns_test", "columns_validation"):
        cols = jl(f"data/eval/{set_name}.jsonl")
        acc = sum(
            ev.column_accepted(c["cell_ids"], {r: reads.get(r, {}) for r in ev.VOTERS}, c["printed_check"])
            for c in cols
        )
        summary[set_name] = {"columns": len(cols), "accepted": acc, "wilson": ev.wilson(acc, len(cols))}
    # Speed: seconds per 1,000 cells from each reader's own timing.
    summary["speed_seconds_per_1000"] = {
        r: round(sum(x["seconds"] for x in jl(READS[r])) / len(reads[r]) * 1000, 1) for r in READS if r in reads
    }
    out = out_root / "results/extraction"
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    rep_dir = out_root / "reports/extraction"
    rep_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in (("readers", table), ("strata", strata_rows), ("errors", error_rows)):
        with (rep_dir / f"{name}.csv").open("w", encoding="utf-8", newline="") as fh:
            fh.write(f"# rule_commit {RULE_COMMIT}\n")
            if rows:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
    print(json.dumps({"readers": readers, "H2": summary["H2"]["verdict"], "H3": h3["verdict"]}))
    return 0


def by_hard(hard: list[dict[str, Any]], cell: str) -> str:
    """Return a hard-set cell's stratum."""
    return next(r["stratum"] for r in hard if r["cell_id"] == cell)


def by_hard_page(hard: list[dict[str, Any]], cell: str) -> int:
    """Return a hard-set cell's page."""
    return next(r["page"] for r in hard if r["cell_id"] == cell)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
