"""M1 T-112: score every reader on the M1 sets with src/eval_extraction.py (judge-written).

Writes results/extraction/run_result.json (H1, H2, H3, gates, columns, speed; `rule_commit` cites the prereg) and
reports/extraction/{scores,strata,error_types,coverage,vote_calibration,decoy_rounds}.csv (Amendment 4 names).
A reader whose reads file is missing is reported as "not run".
Rules: docs/prereg-extraction.md (6e399ed, Amendment 1 at 240bcbb). Scores only; no reading is changed.
"""

import csv
import json
import sys
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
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
VOTE_READS: dict[str, dict[str, int | None]] = {}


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


def claude_gates(reads: dict[str, int | None], truth: dict[str, int]) -> tuple[dict[str, Any], set[str]]:
    """Return each Claude sheet's gates (blind; every decoy right) and the cells of the sheets that count."""
    blind = {s["sheet"]: s["blind"] for s in jl("data/eval/reads/claude/sheets.jsonl")}
    cells = {s["sheet"]: s for s in jl("data/eval/reads/claude/sheet_cells.jsonl")}
    ok = ev.claude_sheets({k: v["decoys"] for k, v in cells.items()}, reads, truth)
    sheets = {k: {"blind": blind[k], "decoys_all_right": ok[k], "counts": blind[k] and ok[k]} for k in cells}
    return sheets, {c for k, v in cells.items() if sheets[k]["counts"] for c in v["cells"]}


def gates(reads: dict[str, dict[str, int | None]], truth: dict[str, int]) -> tuple[dict, dict, set[str]]:
    """Return machine rounds {reader: {set: round}}, Claude sheet results, and the Claude cells that count."""
    decoys = defaultdict(dict)
    for d in jl("data/eval/decoys.jsonl"):
        decoys[d["set"]][d["cell_id"]] = truth[d["cell_id"]]
    rounds = {r: {s: ev.machine_round(v, decoys[s]) for s in SETS} for r, v in reads.items() if r != "claude_blind"}
    sheets, counted = claude_gates(reads["claude_blind"], truth) if "claude_blind" in reads else ({}, set())
    return rounds, sheets, counted


def usable(reader: str, set_name: str, rounds: dict, counted: set[str]) -> Callable[[str], bool]:
    """Return a predicate: may this reader's reading of a cell in this set be scored."""
    if reader == "claude_blind":
        return lambda c: c in counted
    if reader == "vote3":
        return lambda c: True
    ok = rounds.get(reader, {}).get(set_name, {}).get("counts", False)
    return lambda c: ok


def counting_reads(
    reads: dict[str, dict[str, int | None]], rounds: dict[str, Any], counted: set[str], cell_set: dict[str, str]
) -> dict[str, dict[str, int | None]]:
    """Return the voters' readings with every reading from a round that does not count set to None (Amendment 4)."""
    out: dict[str, dict[str, int | None]] = {}
    for r in ev.VOTERS:
        vals = reads.get(r, {})
        if r == "claude_blind":
            out[r] = {c: (v if c in counted else None) for c, v in vals.items()}
        else:
            ok = {s: rounds.get(r, {}).get(s, {}).get("counts", False) for s in SETS}
            out[r] = {c: (v if ok.get(cell_set.get(c, ""), False) else None) for c, v in vals.items()}
    return out


def wall_speed(run: dict[str, Any], asked: int) -> float:
    """Return wall-clock seconds per 1,000 asked cells from a run record's start and end times."""
    start = datetime.fromisoformat(run["started"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(run["ended"].replace("Z", "+00:00"))
    return round((end - start).total_seconds() / asked * 1000, 1)


def coverage(values: list[int | None], truths: list[int], confident: list[bool]) -> dict[str, int]:
    """Return n, covered (confident answers) and right among the covered."""
    covered = [(v, t) for v, t, ok in zip(values, truths, confident, strict=True) if ok]
    return {"n": len(values), "covered": len(covered), "right": sum(ev.right(v, t) for v, t in covered)}


def scores(reads: dict, cells: list[str], truth: dict[str, int], reader: str) -> list[int]:
    """Return 0/1 per cell for a reader (vote3 from the voters' counting readings, VOTE_READS)."""
    if reader == "vote3":
        vals = [ev.vote3([VOTE_READS.get(r, {}).get(c) for r in ev.VOTERS])[0] for c in cells]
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


@dataclass
class Scorer:
    """Everything the tables are computed from: truth, sets, readings and which of them count."""

    by_id: dict[str, dict[str, Any]]
    truth: dict[str, int]
    hard: list[dict[str, Any]]
    strata: dict[str, str]  # the representative cells and their stratum
    neighbours: dict[str, dict[str, set[int]]]
    reads: dict[str, dict[str, int | None]]
    rounds: dict[str, Any]
    sheets: dict[str, Any]
    counted: set[str]

    @property
    def htruth(self) -> dict[str, int]:
        """The hard set's truth per cell."""
        return {r["cell_id"]: r["truth"] for r in self.hard}

    @property
    def readers(self) -> list[str]:
        """The single readers that ran, then the vote."""
        return [*[r for r in READS if r in self.reads], "vote3"]

    def usable_hard(self, *readers: str) -> list[str]:
        """Return the hard cells where every named reader's reading may be scored."""
        checks = [usable(r, "hard", self.rounds, self.counted) for r in readers]
        return [r["cell_id"] for r in self.hard if all(ok(r["cell_id"]) for ok in checks)]

    def score(self, cells: list[str], truth: dict[str, int], reader: str) -> list[int]:
        """Return 0/1 per cell for a reader."""
        return scores(self.reads, cells, truth, reader)

    def hard_bootstrap(self, cells: list[str], one: str, other: str) -> np.ndarray:
        """Return the paired page bootstrap of one reader minus the other on hard cells, by stratum."""
        both = [self.score(cells, self.htruth, r) for r in (one, other)]
        return ev.page_bootstrap(
            [by_hard_page(self.hard, c) for c in cells], both, [by_hard(self.hard, c) for c in cells]
        )


def load_scorer() -> Scorer:
    """Read the sets, the truth and every reader's readings; fill VOTE_READS with the readings that count."""
    index = jl("data/cells/index.jsonl")
    truth = {r["cell_id"]: r["value"] for r in index if r["value"] is not None}
    reads = load_reads()
    rounds, sheets, counted = gates(reads, truth)
    hard, rep = jl("data/eval/hard_set.jsonl"), jl("data/eval/representative.jsonl")
    cell_set = {r["cell_id"]: "hard" for r in hard}
    cell_set |= {r["cell_id"]: "representative" for r in rep}
    for name in ("columns_test", "columns_validation"):
        cell_set |= {c: name for col in jl(f"data/eval/{name}.jsonl") for c in col["cell_ids"]}
    VOTE_READS.clear()
    VOTE_READS.update(counting_reads(reads, rounds, counted, cell_set))
    return Scorer(
        by_id={r["cell_id"]: r for r in index},
        truth=truth,
        hard=hard,
        strata={r["cell_id"]: r["stratum"] for r in rep},
        neighbours=neighbours(index),
        reads=reads,
        rounds=rounds,
        sheets=sheets,
        counted=counted,
    )


def gate_summary(sc: Scorer) -> dict[str, Any]:
    """Return the machine rounds and, when Claude ran, how many of its sheets count."""
    out: dict[str, Any] = {"machine": sc.rounds}
    if sc.sheets:
        out["claude_sheets"] = {
            "sheets": len(sc.sheets),
            "blind": sum(v["blind"] for v in sc.sheets.values()),
            "decoys_all_right": sum(v["decoys_all_right"] for v in sc.sheets.values()),
            "counted": sum(v["counts"] for v in sc.sheets.values()),
        }
    return out


def hard_result(sc: Scorer, reader: str) -> dict[str, Any]:
    """Return one reader's right answers on the hard set, whole and by stratum."""
    cells = sc.usable_hard(reader)
    got = sc.score(cells, sc.htruth, reader)
    out: dict[str, Any] = {"n": len(got), "right": sum(got), "accuracy": sum(got) / len(got) if got else None}
    for st in ("page 89", "other"):
        part = [x for x, c in zip(got, cells, strict=True) if by_hard(sc.hard, c) == st]
        out[st] = {"n": len(part), "right": sum(part)}
    return out


def h1_result(sc: Scorer, cells: list[str], s: list[int]) -> dict[str, Any]:
    """Return a single reader's H1 result on its eligible representative cells, with a page bootstrap of its errors."""
    pages = [sc.by_id[c]["page"] for c in cells]
    boot = ev.page_bootstrap(pages, [[1 - x for x in s]]) if s.count(0) else None
    return ev.h1(s.count(0), len(s), boot)


def reader_result(sc: Scorer, reader: str) -> tuple[dict[str, Any], dict[str, int]]:
    """Return one reader's H1 result with its hard-set result, and its 0/1 per eligible representative cell."""
    ok = usable(reader, "representative", sc.rounds, sc.counted)
    every = [c for c in sc.strata if ok(c)]
    elig = [c for c in every if ev.eligible(sc.by_id[c]["lectores"], reader)]
    s = sc.score(elig, sc.truth, reader)
    res = {"n": 0, "verdict": "descriptive only"} if reader == "vote3" else h1_result(sc, elig, s)
    s_all = sc.score(every, sc.truth, reader)
    res["all_cells"] = {"n": len(s_all), "right": sum(s_all)}
    if reader == "vision_ocr":
        res["all_cells"]["note"] = "OCR supplied these labels, so this is an upper bound"
    res["hard"] = hard_result(sc, reader)
    return res, dict(zip(elig, s, strict=True))


def table_row(reader: str, res: dict[str, Any]) -> dict[str, Any]:
    """Return one reader's row of scores.csv."""
    return {
        "reader": reader,
        "rep_eligible": res["n"],
        "rep_wrong": res.get("wrong"),
        "rep_error": res.get("error"),
        "rep_upper": res.get("upper"),
        "h1": res["verdict"],
        "hard_n": res["hard"]["n"],
        "hard_right": res["hard"]["right"],
    }


def strata_table(sc: Scorer, reader: str, rep_scores: dict[str, int]) -> list[dict[str, Any]]:
    """Return one reader's rows of strata.csv: cells and right answers per stratum."""
    per: dict[str, list[int]] = defaultdict(list)
    for c, x in rep_scores.items():
        per[sc.strata[c]].append(x)
    return [{"reader": reader, "stratum": k, "n": len(v), "right": sum(v)} for k, v in sorted(per.items())]


def error_table(sc: Scorer, reader: str, rep_cells: list[str]) -> list[dict[str, Any]]:
    """Return one single reader's rows of error_types.csv; the vote has no reading of its own, so no rows."""
    if reader == "vote3":
        return []
    out = []
    got, raw = sc.reads[reader], RAW[reader]
    for set_name, cells, tr in (
        ("representative", rep_cells, sc.truth),
        ("hard", sc.usable_hard(reader), sc.htruth),
    ):
        kinds = Counter(
            ev.error_type(tr[c], got.get(c), raw.get(c, ""), sc.neighbours.get(c))
            for c in cells
            if not ev.right(got.get(c), tr[c])
        )
        out += [{"reader": reader, "set": set_name, "type": k, "n": v} for k, v in sorted(kinds.items())]
    return out


def best_single(results: dict[str, dict[str, Any]]) -> str:
    """Return H2's comparison reader: best hard accuracy, then the lower representative error, then reader order."""
    singles = [r for r in H2_READERS if r in results]

    def key(r: str) -> tuple[float, float, int]:
        error = results[r].get("error")
        return results[r]["hard"]["accuracy"] or 0, 1 - (1 if error is None else error), -singles.index(r)

    return max(singles, key=key)


def h2(sc: Scorer, results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Return H2: vote3 against the best single reader on the hard set (paired, stratified page bootstrap)."""
    best = best_single(results)
    common = sc.usable_hard(best)
    d = sc.hard_bootstrap(common, "vote3", best)
    lo, hi = float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))
    diff = (sum(sc.score(common, sc.htruth, "vote3")) - sum(sc.score(common, sc.htruth, best))) / len(common)
    return {
        "best_single": best,
        "n": len(common),
        "difference": diff,
        "low": lo,
        "high": hi,
        "verdict": "pass" if lo > 0 else ("inconclusive" if hi > 0 else "miss"),
        "small": lo > 0 and diff < H3_HARD,
    }


def h3_pair(sc: Scorer, reader: str, rep_scores: dict[str, dict[str, int]]) -> dict[str, Any]:
    """Return a reader minus vision_ocr: cells and the upper bound on both sets, None where they share no cell."""
    ours, pivot = rep_scores[reader], rep_scores["vision_ocr"]
    both = [c for c in pivot if c in ours]
    hard = sc.usable_hard(reader, "vision_ocr")
    rep_high = hard_high = None
    if both:
        pages = [sc.by_id[c]["page"] for c in both]
        boot = ev.page_bootstrap(pages, [[ours[c] for c in both], [pivot[c] for c in both]])
        rep_high = float(np.percentile(boot, 97.5))
    if hard:
        hard_high = float(np.percentile(sc.hard_bootstrap(hard, reader, "vision_ocr"), 97.5))
    return {"rep_n": len(both), "rep_high": rep_high, "hard_n": len(hard), "hard_high": hard_high}


def h3_verdict(vision: str, pairs: dict[str, dict[str, Any]]) -> str:
    """Return H3's verdict: one bound over its bar refutes it; a pair without cells to compare can't confirm it."""
    bounds = [(v[k], bar) for v in pairs.values() for k, bar in (("rep_high", H3_REP), ("hard_high", H3_HARD))]
    if vision != "pass" or any(high is not None and high >= bar for high, bar in bounds):
        return "does not hold"
    return "holds" if all(high is not None for high, _ in bounds) else "not testable"


def h3(sc: Scorer, results: dict[str, dict[str, Any]], rep_scores: dict[str, dict[str, int]]) -> dict[str, Any]:
    """Return H3: the pivot reading against vision_ocr."""
    vision = results.get("vision_ocr", {}).get("verdict", "not run")
    if vision in ("not testable", "not run"):
        return {"vision_ocr_h1": vision, "verdict": "not testable"}
    pairs = {r: h3_pair(sc, r, rep_scores) for r in sc.readers if r != "vision_ocr"}
    return {"vision_ocr_h1": vision, "pairs": pairs, "verdict": h3_verdict(vision, pairs)}


def column_sets() -> dict[str, dict[str, Any]]:
    """Return how many columns of each set the vote accepts: two of three agree and the printed check holds."""
    out = {}
    voters = {r: VOTE_READS.get(r, {}) for r in ev.VOTERS}
    for set_name in ("columns_test", "columns_validation"):
        cols = jl(f"data/eval/{set_name}.jsonl")
        acc = sum(ev.column_accepted(c["cell_ids"], voters, c["printed_check"]) for c in cols)
        out[set_name] = {"columns": len(cols), "accepted": acc, "wilson": ev.wilson(acc, len(cols))}
    return out


def speeds(sc: Scorer) -> dict[str, Any]:
    """Return the speeds (Amendment 4): wall clock per run record; Claude: its sheet readers' minutes per 1,000."""
    asked = len(jl("data/eval/read_list.jsonl"))
    wall: dict[str, float] = {}
    for r, folder in (("vision_ocr", "vision"), ("qwen", "qwen"), ("row_qwen", "row_qwen")):
        run_file = ROOT / f"data/eval/reads/{folder}/run.json"
        if r in sc.reads and run_file.exists():
            wall[r] = wall_speed(json.loads(run_file.read_text(encoding="utf-8")), asked)
    out: dict[str, Any] = {"speed_wall_seconds_per_1000": wall}
    if sc.sheets:
        minutes = sum(s["seconds"] for s in jl("data/eval/reads/claude/sheets.jsonl")) / 60
        out["claude_session_minutes_per_1000"] = round(minutes / asked * 1000, 1)
    return out


def write_tables(rep_dir: Path, tables: dict[str, list[dict[str, Any]]]) -> None:
    """Write each table as CSV under a first line that names the rule commit."""
    rep_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        with (rep_dir / f"{name}.csv").open("w", encoding="utf-8", newline="") as fh:
            fh.write(f"# rule_commit {RULE_COMMIT}\n")
            if rows:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)


def all_tables(
    sc: Scorer, results: dict[str, dict[str, Any]], rep_scores: dict[str, dict[str, int]]
) -> dict[str, list[dict[str, Any]]]:
    """Return every report table by its file name."""
    return {
        "scores": [table_row(r, results[r]) for r in sc.readers],
        "strata": [x for r in sc.readers for x in strata_table(sc, r, rep_scores[r])],
        "error_types": [x for r in sc.readers for x in error_table(sc, r, list(rep_scores[r]))],
        "coverage": coverage_table(sc),
        "vote_calibration": vote_calibration(sc),
        "decoy_rounds": decoy_rounds(sc),
    }


def main(argv: list[str]) -> int:
    """CLI: score the readers and write the reports."""
    out_root = Path(argv[0]) if argv else ROOT
    sc = load_scorer()
    results, rep_scores = {}, {}
    for reader in sc.readers:
        results[reader], rep_scores[reader] = reader_result(sc, reader)
    summary: dict[str, Any] = {
        "rule_commit": RULE_COMMIT,
        "readers_run": [r for r in READS if r in sc.reads],
        "not_run": [r for r in READS if r not in sc.reads],
        "gates": gate_summary(sc),
        "readers": results,
        "H2": h2(sc, results),
        "H3": h3(sc, results, rep_scores),
        **column_sets(),
        **speeds(sc),
        "hard_first_round": first_round(sc),
    }
    out = out_root / "results/extraction"
    out.mkdir(parents=True, exist_ok=True)
    (out / "run_result.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    write_tables(out_root / "reports/extraction", all_tables(sc, results, rep_scores))
    print(json.dumps({"readers": sc.readers, "H2": summary["H2"]["verdict"], "H3": summary["H3"]["verdict"]}))
    return 0


def cells_for(sc: Scorer, set_name: str, reader: str) -> tuple[list[str], dict[str, int]]:
    """Return a reader's cells in the hard or representative set (eligible ones in the latter) and their truth."""
    if set_name == "hard":
        return sc.usable_hard(reader), sc.htruth
    ok = usable(reader, set_name, sc.rounds, sc.counted)
    return [c for c in sc.strata if ok(c) and ev.eligible(sc.by_id[c]["lectores"], reader)], sc.truth


def votes(cells: list[str]) -> list[tuple[int | None, int]]:
    """Return the vote and its agreement count per cell, from the readings that count."""
    return [ev.vote3([VOTE_READS.get(r, {}).get(c) for r in ev.VOTERS]) for c in cells]


def vote_coverage(cells: list[str], want: list[int]) -> list[dict[str, Any]]:
    """Return the vote's coverage when it needs three, or two, readers to agree."""
    got = votes(cells)
    return [
        {"confident_when": f"{level} agree", **coverage([v for v, _ in got], want, [k >= level for _, k in got])}
        for level in (3, 2)
    ]


def coverage_table(sc: Scorer) -> list[dict[str, Any]]:
    """Return coverage.csv: per set and reader, the confident answers and how many of them are right."""
    out = []
    for set_name in ("hard", "representative"):
        for reader in sc.readers:
            cells, truth = cells_for(sc, set_name, reader)
            want = [truth[c] for c in cells]
            base = {"reader": reader, "set": set_name}
            if reader == "vote3":
                out += [{**base, **row} for row in vote_coverage(cells, want)]
                continue
            vals = [sc.reads[reader].get(c) for c in cells]
            conf = [reader != "claude_blind" or RAW[reader].get(c, "").strip() != "?" for c in cells]
            out.append({**base, "confident_when": "always" if all(conf) else "not ?", **coverage(vals, want, conf)})
    return out


def vote_calibration(sc: Scorer) -> list[dict[str, Any]]:
    """Return vote_calibration.csv: how often the vote is right at each agreement count."""
    out = []
    for set_name in ("hard", "representative"):
        cells, truth = cells_for(sc, set_name, "vote3")
        got = votes(cells)
        for level in (3, 2, 0):
            hits = [ev.right(v, truth[c]) for (v, k), c in zip(got, cells, strict=True) if k == level]
            out.append({"set": set_name, "agreement": level, "n": len(hits), "right": sum(hits)})
    return out


def decoy_rounds(sc: Scorer) -> list[dict[str, Any]]:
    """Return decoy_rounds.csv: each machine round and each Claude sheet with its decoys."""
    out = [{"reader": r, "round": s, **v} for r, by_set in sc.rounds.items() for s, v in by_set.items()]
    if not sc.sheets:
        return out
    per_sheet = {s["sheet"]: s["decoys"] for s in jl("data/eval/reads/claude/sheet_cells.jsonl")}
    for k, info in sorted(sc.sheets.items()):
        n = len(per_sheet[k])
        right = sum(ev.right(sc.reads["claude_blind"].get(c), sc.truth[c]) for c in per_sheet[k])
        row = {"decoys": n, "right": right, "rate": right / n if n else 0.0, "counts": info["counts"]}
        out.append({"reader": "claude_blind", "round": k, **row})
    return out


def first_round(sc: Scorer) -> dict[str, int]:
    """Return the five hard sheets Claude read twice: right in the first round and in the second."""
    truth, second = sc.htruth, sc.reads.get("claude_blind", {})
    first = [r for r in jl("data/eval/reads/claude/reads_first_round.jsonl") if r["cell_id"] in truth]
    return {
        "sheets": 5,
        "cells": len(first),
        "right_first": sum(ev.right(r["value"], truth[r["cell_id"]]) for r in first),
        "right_second": sum(ev.right(second.get(r["cell_id"]), truth[r["cell_id"]]) for r in first),
    }


def by_hard(hard: list[dict[str, Any]], cell: str) -> str:
    """Return a hard-set cell's stratum."""
    return next(r["stratum"] for r in hard if r["cell_id"] == cell)


def by_hard_page(hard: list[dict[str, Any]], cell: str) -> int:
    """Return a hard-set cell's page."""
    return next(r["page"] for r in hard if r["cell_id"] == cell)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
