"""M1 T-114: build the mismatch-review packets (judge-written; prereg Definitions and Amendment 3).

Items are the scored cells (representative and hard sets, after eligibility and the decoy gates of
`scripts/m1_score.py`) where a single reader's parsable value differs from the truth, one item per distinct
(cell, reader value). Null readings are counted, not reviewed. Controls are 10% of the scored cells where some reader
agrees with the truth, drawn with `numpy.random.default_rng(20261221)`; a control's second candidate is the truth
with one digit changed (position and new digit uniform, drawn from the same generator). Items and controls are
shuffled together and cut into packets of 25.

Writes the packets (item number, crop path; no values) to `data/eval/judge/packets/`, the candidates per item (two
values in shuffled order, unlabelled) to `data/eval/judge/candidates/`, and the key (which value is the truth, which
the reader's, which items are controls) to `~/gtm-private/review-keys/key.json`, outside the repo.
"""

import json
import math
import sys
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import m1_score as ms  # noqa: E402 - after the path insert

from src import eval_extraction as ev  # noqa: E402

SEED = 20261221
PACKET = 25
CONTROL_SHARE = 0.10
OUT = ROOT / "data/eval/judge"
KEYS = Path.home() / "gtm-private/review-keys"
READERS = ("vision_ocr", "qwen", "claude_blind", "row_qwen")


def null_counts(usable: Iterable[tuple[str, str, str]], reads: dict[str, dict[str, int | None]]) -> dict[str, int]:
    """Return how many scored readings of each reader hold no value."""
    nulls: dict[str, int] = defaultdict(int)
    for reader, _, c in usable:
        nulls[reader] += reads[reader].get(c) is None
    return dict(nulls)


def set_cells(truth: dict[str, int]) -> dict[tuple[str, str], int]:
    """Return {(set, cell): truth} for the representative and the hard set."""
    cells = {("representative", r["cell_id"]): truth[r["cell_id"]] for r in ms.jl("data/eval/representative.jsonl")}
    return cells | {("hard", r["cell_id"]): r["truth"] for r in ms.jl("data/eval/hard_set.jsonl")}


def scored_cells() -> tuple[dict[tuple[str, str, str], int], dict[str, int], dict[str, dict[str, int | None]]]:
    """Return {(reader, set, cell): truth} for scored readings, {reader: null count}, and the reads."""
    by_id = {r["cell_id"]: r for r in ms.jl("data/cells/index.jsonl")}
    truth = {c: r["value"] for c, r in by_id.items() if r["value"] is not None}
    reads = ms.load_reads()
    rounds, _, counted = ms.gates(reads, truth)
    cells = set_cells(truth)

    def scored(reader: str, set_name: str, c: str) -> bool:
        ok = ms.usable(reader, set_name, rounds, counted)(c)
        return ok and (set_name != "representative" or ev.eligible(by_id[c]["lectores"], reader))

    ran = [r for r in READERS if r in reads]
    usable = {(r, s, c): t for r in ran for (s, c), t in cells.items() if scored(r, s, c)}
    return usable, null_counts(usable, reads), reads


def changed_digit(value: int, rng: np.random.Generator) -> int:
    """Return the value with one uniformly chosen digit replaced by a different uniform digit (never a leading 0)."""
    t = str(value)
    i = int(rng.integers(len(t)))
    lowest = 1 if i == 0 and len(t) > 1 else 0
    new = str(int(rng.choice([d for d in range(lowest, 10) if str(d) != t[i]])))
    return int(t[:i] + new + t[i + 1 :])


def mismatches(
    usable: dict[tuple[str, str, str], int], reads: dict[str, dict[str, int | None]]
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Return one item per (cell, wrong value), in that order, and {cell: truth} where some reader is right."""
    items: dict[tuple[str, int], dict[str, Any]] = {}
    agree: dict[str, int] = {}
    for (reader, set_name, c), t in sorted(usable.items()):
        v = reads[reader].get(c)
        if v is None:
            continue
        if int(v) == int(t):
            agree[c] = t
            continue
        it = items.setdefault((c, int(v)), {"cell": c, "truth": t, "reader_value": int(v), "readers": [], "sets": []})
        it["readers"].append(reader)
        it["sets"] = sorted({*it["sets"], set_name})
    return [{**v, "control": False} for _, v in sorted(items.items())], agree


def controls(agree: dict[str, int], rng: np.random.Generator) -> list[dict[str, Any]]:
    """Return the control rows: a drawn share of the agreed cells, each with one digit of its truth changed."""
    pool = sorted(agree)
    n_ctrl = math.ceil(CONTROL_SHARE * len(pool))
    cells = sorted(rng.choice(pool, n_ctrl, replace=False).tolist()) if n_ctrl else []
    return [
        {
            "cell": c,
            "truth": agree[c],
            "reader_value": changed_digit(agree[c], rng),
            "readers": [],
            "sets": [],
            "control": True,
        }
        for c in cells
    ]


def shuffled(rows: list[dict[str, Any]], crops: dict[str, str], rng: np.random.Generator) -> list[dict[str, Any]]:
    """Return the key: every row in a drawn order, with its two candidates in a drawn order."""
    order = rng.permutation(len(rows)).tolist()
    key = []
    for n, i in enumerate(order, start=1):
        r = rows[i]
        pair = [r["truth"], r["reader_value"]]
        if rng.random() < 0.5:  # noqa: PLR2004 - a fair coin for the candidate order
            pair.reverse()
        key.append({"item": n, **r, "candidates": pair, "crop": crops[r["cell"]]})
    return key


def write_packets(packets: list[list[dict[str, Any]]]) -> None:
    """Write each packet's crops and, apart, its candidate values."""
    (OUT / "packets").mkdir(parents=True, exist_ok=True)
    (OUT / "candidates").mkdir(parents=True, exist_ok=True)
    for p, chunk in enumerate(packets, start=1):
        name = f"packet-{p:03d}"
        (OUT / "packets" / f"{name}.tsv").write_text(
            "".join(f"{k['item']}\tdata/cells/crops/{k['crop']}\n" for k in chunk), encoding="utf-8"
        )
        (OUT / "candidates" / f"{name}.tsv").write_text(
            "".join(f"{k['item']}\tA {k['candidates'][0]:,}\tB {k['candidates'][1]:,}\n" for k in chunk),
            encoding="utf-8",
        )


def build() -> dict[str, Any]:
    """Build the items, controls, packets and key; return the counts."""
    usable, nulls, reads = scored_cells()
    crops = {r["cell_id"]: r["crop"] for r in ms.jl("data/eval/read_list.jsonl")}
    items, agree = mismatches(usable, reads)
    rng = np.random.default_rng(SEED)
    planted = controls(agree, rng)
    key = shuffled(items + planted, crops, rng)
    packets = [key[i : i + PACKET] for i in range(0, len(key), PACKET)]
    write_packets(packets)
    KEYS.mkdir(parents=True, exist_ok=True)
    (KEYS / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"items": len(items), "controls": len(planted), "packets": len(packets), "null_readings": nulls}


if __name__ == "__main__":
    print(json.dumps(build()))
