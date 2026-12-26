"""M3 T-302/T-305 (judge-written): the analysis script of docs/prereg-desk.md.

Phase 1 replays M1's counted readings (`scripts/m1_score.py`, Amendment 4 masks) through the router
(`src/desk_router.py`) on both column sets, scores D2 (identity with M1's vote and column check), freezes the
reported figures and writes the disagreements the explainer reads. Phase 2, once the explainer's answers and the
blind judge's file exist, adds D3 and refuses to write if a phase-1 figure would change.
Usage: python scripts/m3_score.py
"""

from __future__ import annotations

import csv
import hashlib
import importlib
import importlib.util
import json
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import eval_extraction as ev  # noqa: E402 - after the path insert

_spec = importlib.util.spec_from_file_location("m1_score", ROOT / "scripts" / "m1_score.py")
if _spec is None or _spec.loader is None:
    raise ImportError("scripts/m1_score.py not found")
m1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m1)

RULE_FILE = "docs/prereg-desk.md"
ORDER = ("vision_ocr", "qwen", "claude_blind")
SETS = ("columns_test", "columns_validation")
SPEED = {"vision_ocr": 4.4, "qwen": 1483.4}  # M1 wall seconds per 1,000 cells read
CLAUDE_MINUTES = 81.9  # M1 Claude session minutes per 1,000 cells read
CAUSES = (
    "edge_cut",
    "merged_ink",
    "faint_ink",
    "broken_stroke",
    "smudge",
    "tilt_row_shift",
    "separator",
    "neighbour_bleed",
    "unclear",
)
EXPLAIN_SEED = 20261215
N_EXPLAIN = 50
AGREE_MIN = 0.80
RESULT = "results/desk/run_result.json"
DISAGREE_FILE = "data/eval/desk/disagreements.jsonl"
EXPLAIN_FILE = "data/eval/desk/explanations.jsonl"
JUDGE_FILE = "data/eval/judge/explanations.jsonl"
BLIND_FILE = "data/eval/judge/blind_causes.jsonl"
PENDING = "pending: no blind check yet"
JUDGE_PROMPT = "docs/prompts/desk-judge.md"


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


def git(*args: str) -> subprocess.CompletedProcess[str]:
    """Return the result of a git command run in the project folder (never raises on a non-zero exit)."""
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False)  # noqa: S603, S607


def committed_text(rel: str) -> str:
    """Return a file's text at HEAD; `./` makes the path relative to the project folder, not the repo's top."""
    return git("show", f"HEAD:./{rel}").stdout


def file_problem(rel: str) -> str | None:
    """Return why a file is not committed and unchanged at HEAD, or None when it is."""
    if git("ls-files", "--error-unmatch", "--", rel).returncode != 0:
        return f"{rel} is not committed"
    if not (ROOT / rel).exists() or git("diff", "--quiet", "HEAD", "--", rel).returncode != 0:
        return f"{rel} changed or missing since its commit"
    return None


def committed_before(first: str, second: str) -> bool:
    """Return True when the commit that added `first` is a strict ancestor of the commit that added `second`."""
    a = git("log", "--diff-filter=A", "--format=%H", "--", first).stdout.split()
    b = git("log", "--diff-filter=A", "--format=%H", "--", second).stdout.split()
    if not a or not b or a[-1] == b[-1]:
        return False
    return git("merge-base", "--is-ancestor", a[-1], b[-1]).returncode == 0


def single_commit(rel: str) -> bool:
    """Return True when the file has exactly one commit in the history (it was never edited after it was added)."""
    return len(git("log", "--format=%H", "--", rel).stdout.split()) == 1


def pushed(rel: str) -> bool:
    """Return True when the commit that added the file is on a remote branch."""
    first = git("log", "--diff-filter=A", "--format=%H", "--", rel).stdout.split()
    return bool(first) and bool(git("branch", "-r", "--contains", first[-1]).stdout.strip())


def inputs_sha256(cells: Sequence[str], crops: Mapping[str, str]) -> str:
    """Return the SHA-256 of pass A's inputs: `cell_id`, tab, `crop` per drawn cell, sorted, newline-joined."""
    text = "\n".join(f"{c}\t{crops[c]}" for c in sorted(cells))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def phase2_problems(
    old: Mapping[str, Any], new: Mapping[str, Any], files: Sequence[str | None], checks: Mapping[str, bool]
) -> list[str]:
    """Return every reason phase 2 may not score D3 (empty when it may); checks maps a requirement to its truth."""
    problems = [f for f in files if f is not None]
    if old.get("D3") != PENDING:
        problems.append("D3 was already scored: nothing is rerun after a result is seen")
    problems += [f"phase-1 figure would change: {k}" for k in frozen(old, new)]
    problems += [f"not met: {name}" for name, ok in checks.items() if not ok]
    return problems


def identity(
    results: Sequence[Mapping[str, Any]],
    columns: Sequence[Mapping[str, Any]],
    reads: Mapping[str, Mapping[str, int | None]],
) -> list[str]:
    """Return every difference between the router and M1's vote with its column check, as readable lines."""
    diffs = []
    for res, col in zip(results, columns, strict=True):
        cells, printed = col["cell_ids"], col["printed_check"]
        old = ev.column_accepted(cells, {r: dict(reads[r]) for r in ORDER}, printed)
        if res["accepted"] != old:
            diffs.append(f"{res['key']}: desk {res['accepted']}, M1 {old}")
        elif old:
            vote = {c: ev.vote3([reads[r].get(c) for r in ORDER])[0] for c in cells}
            diffs += [
                f"{res['key']} {c}: desk {res['values'][c]}, M1 {vote[c]}" for c in cells if res["values"][c] != vote[c]
            ]
    return diffs


def cost(results: Sequence[Mapping[str, Any]], n_cells: int) -> dict[str, Any]:
    """Return cells read per reader and the cost per 1,000 cells of the set, for the desk and for M1 (all read)."""
    read = {r: sum(len(x["read"][r]) for x in results) for r in ORDER}
    return {
        "cells_read": read,
        "machine_seconds_per_1000": sum(SPEED[r] * read[r] for r in SPEED) / n_cells,
        "claude_minutes_per_1000": CLAUDE_MINUTES * read["claude_blind"] / n_cells,
        "m1_machine_seconds_per_1000": sum(SPEED.values()),
        "m1_claude_minutes_per_1000": CLAUDE_MINUTES,
    }


def disagreements(
    results: Sequence[Mapping[str, Any]], reads: Mapping[str, Mapping[str, int | None]]
) -> dict[str, dict[str, int | None]]:
    """Return {cell: readers' answers} for cells whose answers (from readers it was sent to) hold 2+ parsable values."""
    out: dict[str, dict[str, int | None]] = {}
    for res in results:
        for c in sorted({c for r in ORDER for c in res["read"][r]}):
            answers = {r: reads[r].get(c) for r in ORDER if c in res["read"][r]}
            if len(set(answers.values()) - {None}) >= 2:  # noqa: PLR2004 - two different values
                out[c] = answers
    return dict(sorted(out.items()))


def draw(cells: Sequence[str], k: int, seed: int) -> list[str]:
    """Return k cells drawn without replacement from the sorted list, sorted (all of them if there are k or fewer)."""
    pool = sorted(cells)
    if len(pool) <= k:
        return pool
    rng = np.random.default_rng(seed)
    return sorted(rng.choice(pool, k, replace=False).tolist())


def invented_values(text: str, readings: Sequence[int | None]) -> list[int]:
    """Return every number written in the text (digits with optional thousands commas) that no reader gave."""
    given = {v for v in readings if v is not None}
    found = [int(m.replace(",", "")) for m in re.findall(r"\d[\d,]*", text)]
    return [v for v in found if v not in given]


def valid_answer(answer: object) -> tuple[str, str]:
    """Return (cause, note) from an explainer answer, or ("unclear", "") when it fails the schema."""
    if (
        isinstance(answer, Mapping)
        and set(answer) == {"cause", "note"}
        and answer["cause"] in CAUSES
        and isinstance(answer["note"], str)
    ):
        return str(answer["cause"]), str(answer["note"])
    return "unclear", ""


def score_explanations(rows: Sequence[Mapping[str, Any]], expected: int) -> dict[str, Any]:
    """Return D3 from rows {agree, invented}: agreement share with its Wilson interval, invented count, verdict."""
    n = len(rows)
    agree = sum(1 for j in rows if j["agree"])
    invented = sum(1 for j in rows if j["invented"])
    share = agree / n if n else 0.0
    lo, hi = ev.wilson(agree, n) if n else (0.0, 0.0)
    ok = n == expected and share >= AGREE_MIN and invented == 0
    return {
        "n": n,
        "agree": agree,
        "share": share,
        "wilson": [lo, hi],
        "invented": invented,
        "verdict": "pass" if ok else "miss",
    }


def blind_causes(sample: Sequence[str]) -> dict[str, str]:
    """Return pass A's cause per cell; raise unless it saw exactly the drawn cells under the fixed protocol."""
    blind_rows = m1.jl(BLIND_FILE)
    crops = {r["cell_id"]: r["crop"] for r in m1.jl("data/eval/read_list.jsonl")}
    want = inputs_sha256(sample, crops)
    prompt = hashlib.sha256((m1.ROOT / JUDGE_PROMPT).read_bytes()).hexdigest()
    for r in blind_rows:
        if r.get("inputs_sha256") != want or r.get("prompt_sha256") != prompt:
            raise ValueError(f"{r['cell_id']}: pass A was not given exactly the drawn cells under the fixed protocol")
    if sorted(r["cell_id"] for r in blind_rows) != sorted(sample):
        raise ValueError("pass A does not cover exactly the drawn cells")
    return {r["cell_id"]: r["judge_cause"] for r in blind_rows}


def explanation_rows(sample: Sequence[str], answers: Mapping[str, Mapping[str, int | None]]) -> list[list[Any]]:
    """Return one row per drawn cell (cell, cause, judge cause, agree, invented); pass B must repeat pass A's causes."""
    expl = {r["cell_id"]: r for r in m1.jl(EXPLAIN_FILE)}
    blind = blind_causes(sample)
    judged = {r["cell_id"]: r for r in m1.jl(JUDGE_FILE)}
    rows = []
    for c in sample:
        if judged[c]["judge_cause"] != blind[c]:
            raise ValueError(f"{c}: pass B changed the blind cause ({blind[c]} to {judged[c]['judge_cause']})")
        cause, note = valid_answer(expl[c].get("answer"))
        bad = invented_values(note, list(answers[c].values()))
        rows.append([c, cause, blind[c], bool(judged[c]["agree"]), " ".join(map(str, bad))])
    return rows


def load() -> tuple[dict[str, dict[str, int | None]], dict[str, int], dict[str, list[dict[str, Any]]]]:
    """Return M1's counted readings, the published values, and the two column sets."""
    index = m1.jl("data/cells/index.jsonl")
    truth = {r["cell_id"]: r["value"] for r in index if r["value"] is not None}
    hard = m1.jl("data/eval/hard_set.jsonl")
    rep = [r["cell_id"] for r in m1.jl("data/eval/representative.jsonl")]
    sets = {name: m1.jl(f"data/eval/{name}.jsonl") for name in SETS}
    reads = m1.load_reads()
    rounds, _, counted = m1.gates(reads, truth)
    cell_set = {r["cell_id"]: "hard" for r in hard} | dict.fromkeys(rep, "representative")
    for name in SETS:  # the same order as scripts/m1_score.py
        cell_set |= {c: name for col in sets[name] for c in col["cell_ids"]}
    return m1.counting_reads(reads, rounds, counted, cell_set), truth, sets


def by_step(res: Sequence[Mapping[str, Any]], truth: Mapping[str, int]) -> dict[str, dict[str, int]]:
    """Return accepted columns, cells and wrong cells per step that accepted them."""
    out = {}
    for r in ORDER:
        xs = [x for x in res if x["step"] == r]
        out[r] = {
            "columns": len(xs),
            "cells": sum(len(x["values"]) for x in xs),
            "wrong": sum(1 for x in xs for c, v in x["values"].items() if v != truth[c]),
        }
    return out


def set_figures(
    cols: Sequence[Mapping[str, Any]],
    res: Sequence[Mapping[str, Any]],
    truth: Mapping[str, int],
    reads: Mapping[str, Mapping[str, int | None]],
) -> dict[str, Any]:
    """Return one column set's frozen figures."""
    n_cells = sum(len(col["cell_ids"]) for col in cols)
    accepted = [x for x in res if x["accepted"]]
    return {
        "columns": len(cols),
        "cells": n_cells,
        "accepted_columns": len(accepted),
        "accepted_cells": sum(len(x["values"]) for x in accepted),
        "by_step": by_step(res, truth),
        "cost": cost(res, n_cells),
        "identity_differences": identity(res, cols, reads),
    }


def phase1(commit: str) -> tuple[dict[str, Any], list[list[Any]], dict[str, dict[str, int | None]]]:
    """Return the frozen figures, the per-column rows and the disagreements."""
    dr = importlib.import_module("src.desk_router")  # written by T-302, after this script and its rule
    reads, truth, sets = load()
    out: dict[str, Any] = {"rule_commit": commit}
    rows: list[list[Any]] = []
    runs = {name: dr.run_desk(cols, reads, list(ORDER)) for name, cols in sets.items()}
    for name, cols in sets.items():
        out[name] = set_figures(cols, runs[name], truth, reads)
        rows += [
            [commit, name, x["key"], x["accepted"], x["step"] or "", *(len(x["read"][r]) for r in ORDER)]
            for x in runs[name]
        ]
    out["D2"] = "pass" if not any(out[n]["identity_differences"] for n in SETS) else "miss"
    dis = disagreements([*runs["columns_test"], *runs["columns_validation"]], reads)
    out["disagreements"] = len(dis)
    out["explain_sample"] = draw(list(dis), N_EXPLAIN, EXPLAIN_SEED)
    return out, rows, dis


def frozen(old: Mapping[str, Any], new: Mapping[str, Any]) -> list[str]:
    """Return the phase-1 keys whose values differ between the saved result and a new run."""
    return [k for k in new if k in old and old[k] != new[k]]


def write(
    out: Mapping[str, Any], rows: Sequence[Sequence[Any]], dis: Mapping[str, Any], expl: list[list[Any]] | None
) -> None:
    """Write the result, the disagreements, the per-column report and, after the blind check, the explanations."""
    for d in ("results/desk", "reports/desk", "data/eval/desk"):
        (ROOT / d).mkdir(parents=True, exist_ok=True)
    (ROOT / RESULT).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    with (ROOT / DISAGREE_FILE).open("w", encoding="utf-8") as fh:
        for c, answers in dis.items():
            fh.write(json.dumps({"rule_commit": out["rule_commit"], "cell_id": c, "readings": answers}) + "\n")
    with (ROOT / "reports/desk/columns.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["rule_commit", "set", "column", "accepted", "step", *(f"read_{r}" for r in ORDER)])
        w.writerows(rows)
    if expl is not None:
        with (ROOT / "reports/desk/explanations.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["rule_commit", "cell_id", "cause", "judge_cause", "agree", "invented_values"])
            w.writerows([out["rule_commit"], *r] for r in expl)


def main() -> int:
    """Run phase 1 when no result is committed; otherwise phase 2, which only adds D3."""
    out, rows, dis = phase1(rule_commit())
    if git("ls-files", "--error-unmatch", "--", RESULT).returncode != 0:
        if (ROOT / RESULT).exists():
            raise ValueError(f"{RESULT} exists but is not committed: commit phase 1 before anything else")
        out["D3"] = PENDING
        write(out, rows, dis, None)
        print(json.dumps({"phase": 1, "D2": out["D2"], "disagreements": out["disagreements"]}))
        return 0
    old = json.loads(committed_text(RESULT))  # Amendment 2: HEAD:./ (the project is a subfolder)
    files = [file_problem(f) for f in (RESULT, DISAGREE_FILE, EXPLAIN_FILE, BLIND_FILE, JUDGE_FILE)]
    checks = {
        "explainer, pass A and pass B each committed once": all(
            single_commit(f) for f in (EXPLAIN_FILE, BLIND_FILE, JUDGE_FILE)
        ),
        "pass A pushed": pushed(BLIND_FILE),
        "explainer committed before pass A": committed_before(EXPLAIN_FILE, BLIND_FILE),
        "pass A committed before pass B": committed_before(BLIND_FILE, JUDGE_FILE),
    }
    problems = phase2_problems(old, out, files, checks)
    if problems:
        raise ValueError("; ".join(problems))
    expl = explanation_rows(out["explain_sample"], dis)
    out["D3"] = score_explanations([{"agree": r[3], "invented": bool(r[4])} for r in expl], len(out["explain_sample"]))
    out["D3_cause_match"] = sum(1 for r in expl if r[1] == r[2]) / len(expl) if expl else 0.0
    write(out, rows, dis, expl)
    print(json.dumps({"phase": 2, "D2": out["D2"], "D3": out["D3"]["verdict"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
