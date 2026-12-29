"""Draw the error budget's 200 datasets of the 2002 report (docs/prereg-error-budget.md, EVALS section 5)."""

import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from src.cli import arguments
from src.eval_sets import printed_checks

RUN_SEED = 20261219
N_DRAWS = 200
MAX_TRIES = 1000
CAP = 0.5
RATES = {  # reader letter -> table family -> (wrong, read): parsable M1 readings of the representative set
    "V": {"A": (56, 853), "B": (55, 645), "C": (42, 309), "D": (44, 528)},
    "Q": {"A": (3, 901), "B": (2, 677), "C": (6, 308), "D": (3, 563)},
    "E": {"A": (3, 904), "B": (1, 655), "C": (7, 294), "D": (1, 564)},
    "R": {"A": (1, 882), "B": (0, 487), "C": (5, 323), "D": (2, 507)},
}
Cand = dict[str, tuple[list[int], list[float]]]


def candidates(cell_id: str, published: int, others: list[list[Any]]) -> tuple[list[int], list[float]]:
    """Return (values, weights): the published value first, then each other recorded value in ascending order.

    A reader's error rate for the cell's table family is split equally among the distinct other values it recorded.
    """
    family = cell_id[0]
    by_reader: dict[str, set[int]] = defaultdict(set)
    for letter, value in others:
        if int(value) != published:
            by_reader[letter].add(int(value))
    values = sorted(set().union(*by_reader.values())) if by_reader else []
    weights = [
        sum(RATES[r][family][0] / RATES[r][family][1] / len(vs) for r, vs in sorted(by_reader.items()) if v in vs)
        for v in values
    ]
    total = sum(weights)
    if total > CAP:
        weights = [w * CAP / total for w in weights]
        total = sum(weights)
    return [published, *values], [1.0 - total, *weights]


def columns(index: list[dict[str, Any]]) -> list[tuple[tuple[str, str, str], list[dict[str, Any]]]]:
    """Return the columns (cuadro, departamento, variable) in first-seen index order, each with cells sorted by fila."""
    cols: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for r in index:
        cols.setdefault((r["cuadro"], r["departamento"], r["variable"]), []).append(r)
    return [(k, sorted(v, key=lambda r: r["fila"])) for k, v in cols.items()]


def filled_cells(cells: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the cells with a published value; refuse a NaN, which is damage: an empty cell is None."""
    filled = [c for c in cells if c["value"] is not None]
    for c in filled:
        if np.isnan(c["value"]):
            raise ValueError(f"{c['cell_id']}: the published value is NaN; an empty cell must be null")
    return filled


def with_a_choice(cells: list[dict[str, Any]], cand: Cand) -> list[dict[str, Any]]:
    """Return the cells with more than one candidate value."""
    return [c for c in cells if c["cell_id"] in cand and len(cand[c["cell_id"]][0]) > 1]


def draw_to_total(
    rng: np.random.Generator, movable: list[dict[str, Any]], cand: Cand, total: int, room: bool
) -> tuple[dict[str, int], bool]:
    """Draw the movable cells until they sum to the total, or to less when empty cells have room for the rest.

    After MAX_TRIES draws that miss it, the published values are kept (second item True when there are any).
    """
    for _ in range(MAX_TRIES):
        got = {c["cell_id"]: draw_value(rng, *cand[c["cell_id"]]) for c in movable}
        residual = total - sum(got.values())
        if residual == 0 or (room and residual > 0):
            return got, False
    return {c["cell_id"]: c["value"] for c in movable}, bool(movable)


def draw_column(
    rng: np.random.Generator, cells: list[dict[str, Any]], cand: Cand, check: int
) -> tuple[dict[str, int], bool]:
    """Draw one column's movable cells by rejection on its printed total, then split the residual over empty cells.

    After MAX_TRIES draws that miss the total, the published values are kept (second item True).
    """
    empty = [c for c in cells if c["value"] is None]
    filled = filled_cells(cells)
    movable = with_a_choice(filled, cand)
    free = check - sum(c["value"] for c in filled) + sum(c["value"] for c in movable)  # the total less the fixed cells
    got, kept = draw_to_total(rng, movable, cand, free, bool(empty))
    if empty:
        split = rng.multinomial(free - sum(got.values()), [1.0 / len(empty)] * len(empty))
        got |= {c["cell_id"]: int(n) for c, n in zip(empty, split, strict=True)}
    return got, kept


def draw_value(rng: np.random.Generator, values: list[int], weights: list[float]) -> int:
    """Return one of the values, drawn with its weight."""
    return values[int(rng.choice(len(values), p=weights))]


def make_draw(
    d: int,
    cols: list[tuple[tuple[str, str, str], list[dict[str, Any]]]],
    cand: Cand,
    checks: dict[tuple[str, str, str], int],
) -> dict[str, Any]:
    """Return draw d: the cells whose value differs from the published one, and the columns kept after 1,000 tries."""
    rng = np.random.default_rng(np.random.SeedSequence(RUN_SEED).spawn(N_DRAWS + 1)[d])
    changed: dict[str, int] = {}
    kept = 0
    for key, cells in cols:
        got, was_kept = draw_column(rng, cells, cand, checks[key])
        kept += was_kept
        published = {c["cell_id"]: c["value"] for c in cells}
        changed |= {k: v for k, v in got.items() if v != published[k]}
    return {"draw": d, "changed": dict(sorted(changed.items())), "columns_kept_published": kept}


def main(argv: list[str]) -> int:
    """CLI: index_jsonl candidates_jsonl ine_dir out_dir; writes draw_<d>.json for d = 1..200 and manifest.json."""
    given = arguments(argv, "index_path cand_path ine_dir out_dir")
    index_path, cand_path, ine_dir, out_dir = (Path(a) for a in given)
    index = [json.loads(x) for x in index_path.read_text(encoding="utf-8").splitlines() if x.strip()]
    cand: Cand = {}
    for line in cand_path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["published"] is not None:
            cand[r["cell_id"]] = candidates(r["cell_id"], r["published"], r["others"])
    cols, checks = columns(index), printed_checks(ine_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for d in range(1, N_DRAWS + 1):
        draw = make_draw(d, cols, cand, checks)
        text = json.dumps(draw, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"
        (out_dir / f"draw_{d}.json").write_text(text, encoding="utf-8")
        manifest.append(
            {
                "draw": d,
                "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "changed_cells": len(draw["changed"]),
                "columns_kept_published": draw["columns_kept_published"],
            }
        )
    (out_dir / "manifest.json").write_text(
        json.dumps({"run_seed": RUN_SEED, "draws": manifest}, indent=1, allow_nan=False) + "\n", encoding="utf-8"
    )
    summary = {"draws": N_DRAWS, "changed_cells_max": max(m["changed_cells"] for m in manifest)}
    print(json.dumps(summary))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
