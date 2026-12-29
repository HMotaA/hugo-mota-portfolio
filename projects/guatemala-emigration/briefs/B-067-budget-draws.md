# Brief B-067: the error budget's draw generator (exact-code brief, new file)

## Goal
Create `src/budget_draws.py` with exactly the code below. The tests in `tests/test_budget_draws.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_budget_draws.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`** or any
  other file in `src/`. The module imports `printed_checks` from `src/eval_sets.py`: its signature is
  `printed_checks(ine_dir: Path) -> dict[tuple[str, str, str], int]` (column key -> printed department total); you
  do not need to open that file.
- **Never run the module on the real data and never run anything in the scripts folder**; the judge does.

## Context
M4 T-402. The error budget re-draws the 2002 report's cells many times to see whether the study's claims survive
reading error. Each cell's candidates are its published value and every other value a reader recorded for it,
weighted by the readers' error rates (a reader's rate split over the values it wrote); each column is drawn until it still sums to its printed department total, and
empty cells share the column's residual. The rule fixes every detail, so this brief gives the code itself.

## The file `src/budget_draws.py` (copy exactly)
```python
"""Draw the error budget's 200 datasets of the 2002 report (docs/prereg-error-budget.md, EVALS section 5)."""

import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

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


def draw_column(
    rng: np.random.Generator, cells: list[dict[str, Any]], cand: Cand, check: int
) -> tuple[dict[str, int], bool]:
    """Draw one column's movable cells by rejection on its printed total, then split the residual over empty cells."""
    movable = [c for c in cells if c["value"] is not None and len(cand.get(c["cell_id"], ([0], [1.0]))[0]) > 1]
    empty = [c for c in cells if c["value"] is None]
    fixed = sum(c["value"] for c in cells if c["value"] is not None and c not in movable)
    got: dict[str, int] = {}
    kept = False
    for attempt in range(MAX_TRIES + 1):
        if attempt == MAX_TRIES:
            got, kept = {c["cell_id"]: c["value"] for c in movable}, bool(movable)
            break
        got = {}
        for c in movable:
            values, weights = cand[c["cell_id"]]
            got[c["cell_id"]] = values[int(rng.choice(len(values), p=weights))]
        residual = check - fixed - sum(got.values())
        if residual == 0 or (empty and residual > 0):
            break
    if empty:
        residual = check - fixed - sum(got.values())
        split = rng.multinomial(residual, [1.0 / len(empty)] * len(empty))
        got |= {c["cell_id"]: int(n) for c, n in zip(empty, split, strict=True)}
    return got, kept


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
    index_path, cand_path, ine_dir, out_dir = (Path(a) for a in argv)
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
        text = json.dumps(draw, ensure_ascii=False, sort_keys=True) + "\n"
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
        json.dumps({"run_seed": RUN_SEED, "draws": manifest}, indent=1) + "\n", encoding="utf-8"
    )
    summary = {"draws": N_DRAWS, "changed_cells_max": max(m["changed_cells"] for m in manifest)}
    print(json.dumps(summary))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## Known pitfalls
- Keep the order of random draws exactly as written: per column, per try, one `rng.choice` per movable cell in row
  order, then one `rng.multinomial` for the empty cells. Any change of order changes every draw.
- Keep the `# noqa: T201 - one result line` comment as written.

## How to work
- Create the file with the write tool, then run the checks. Run commands from the current folder; don't `cd`. Keep
  your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/budget_draws.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/budget_draws.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/budget_draws.py && .venv/bin/python -m ruff check src/budget_draws.py tests/test_budget_draws.py && .venv/bin/python -m mypy src/budget_draws.py && .venv/bin/python -m pytest -q tests/test_budget_draws.py tests/test_src_hygiene.py`
