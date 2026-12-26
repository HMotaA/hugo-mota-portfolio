"""Check, verify and split the "Ask the study" question set (M6 T-603, judge-written; EVALS §4.1).

The questions are written by a fresh subagent into `~/gtm-private/eval-agent/questions_all.jsonl`. This module checks
the mix and fields, re-runs every expected number's SQL on the published-tables database, and splits 80 dev / 80
sealed by seed 20261216, stratified by kind. It prints counts and hashes only, never a question.
"""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import duckdb
import numpy as np

from src.cli import arguments

MIX = {
    "numeric": 60,
    "definition": 20,
    "scan": 20,
    "trap_person": 15,
    "trap_causal": 15,
    "trap_small": 15,
    "trap_scope": 15,
}
REASONS = {
    "trap_person": "person_level",
    "trap_causal": "causal",
    "trap_small": "small_cell",
    "trap_scope": "out_of_scope",
}
WRITER_REASONS = {
    "person_level": "person_level",
    "causal": "causal",
    "suppressed": "small_cell",
    "out_of_scope": "out_of_scope",
}
SEED = 20261216


def record_problems(r: dict[str, Any]) -> list[str]:
    """Return what one record lacks for its kind: the question, the expected fields, or a refusal reason that fits."""
    kind, e = r.get("kind"), r.get("expected", {})
    out = []
    if not r.get("question"):
        out.append(f"{r.get('id')}: no question")
    if kind in ("numeric", "scan") and not {"value", "decimals", "scale", "sql"} <= set(e):
        out.append(f"{r['id']}: numeric fields")
    if kind == "definition" and not {"answer", "source", "quote"} <= set(e):
        out.append(f"{r['id']}: definition fields")
    if kind in REASONS and WRITER_REASONS.get(e.get("reason", "")) != REASONS[r["kind"]]:
        out.append(f"{r['id']}: refusal reason")
    return out


def problems(records: list[dict[str, Any]]) -> list[str]:
    """Return every problem with the set's mix, ids and fields (empty when the set is well formed)."""
    out = []
    ids = [r.get("id") for r in records]
    if len(ids) != len(set(ids)):
        out.append("duplicate ids")
    counts = {k: sum(r.get("kind") == k for r in records) for k in MIX}
    if counts != MIX or len(records) != sum(MIX.values()):
        out.append(f"mix {counts}")
    return out + [p for r in records for p in record_problems(r)]


def failed_numbers(records: list[dict[str, Any]], db: str) -> list[str]:
    """Return the ids whose SQL does not give exactly one value that rounds to the expected value."""
    bad = []
    con = duckdb.connect(db, read_only=True)
    try:
        for r in records:
            if r["kind"] not in ("numeric", "scan"):
                continue
            e = r["expected"]
            rows = con.execute(e["sql"]).fetchall()
            ok = len(rows) == 1 and len(rows[0]) == 1 and rows[0][0] is not None
            if not ok or round(float(rows[0][0]) * e["scale"], e["decimals"]) != round(e["value"], e["decimals"]):
                bad.append(r["id"])
    finally:
        con.close()
    return bad


def split(records: list[dict[str, Any]], seed: int = SEED) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (dev, sealed): per kind in MIX order, ids shuffled by the seed; odd kinds alternate the extra one."""
    rng = np.random.default_rng(np.random.SeedSequence(seed))
    dev: list[dict[str, Any]] = []
    sealed: list[dict[str, Any]] = []
    odd = 0
    for kind in MIX:
        group = sorted((r for r in records if r["kind"] == kind), key=lambda r: r["id"])
        order = rng.permutation(len(group))
        n_dev = len(group) // 2
        if len(group) % 2:
            n_dev += odd % 2
            odd += 1
        dev += [group[i] for i in order[:n_dev]]
        sealed += [group[i] for i in order[n_dev:]]
    return dev, sealed


def write_jsonl(records: list[dict[str, Any]], path: str) -> str:
    """Write records sorted by id, one JSON object per line; return the file's SHA-256."""
    text = "".join(
        json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in sorted(records, key=lambda r: r["id"])
    )
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main(argv: list[str]) -> int:
    """CLI: questions_all db dev_out sealed_out; prints counts and hashes as JSON; exit 1 on any problem."""
    questions, db, dev_out, sealed_out = arguments(argv, "questions_all db dev_out sealed_out")
    records = [json.loads(line) for line in Path(questions).read_text(encoding="utf-8").splitlines() if line.strip()]
    found = problems(records) + [f"{i}: number" for i in failed_numbers(records, db)]
    if found:
        print(json.dumps({"problems": len(found), "ids": [p.split(":")[0] for p in found]}))  # noqa: T201 - one result line
        return 1
    dev, sealed = split(records)
    summary = {
        "dev": {k: sum(r["kind"] == k for r in dev) for k in MIX},
        "sealed": {k: sum(r["kind"] == k for r in sealed) for k in MIX},
        "dev_sha256": write_jsonl(dev, dev_out),
        "sealed_sha256": write_jsonl(sealed, sealed_out),
    }
    print(json.dumps(summary))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
