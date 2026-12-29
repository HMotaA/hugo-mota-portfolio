# Brief B-064: the reading desk router over recorded readings (exact-code brief, new file)

## Goal
Create `src/desk_router.py` with exactly the code below. The tests in `tests/test_desk_router.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_desk_router.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`, `results/`, `scripts/`, `extraction/`,
  `contracts/`** or any other file in `src/` (the tests import `src/eval_extraction.py`; you do not need to read it).
- **Never run any script under the scripts folder**; the judge does.

## Context
M3 T-302. The desk replays readings already recorded in M1 (Vision OCR, Qwen, Claude) column by column. Each
reader, in order, reads only the cells of the column that have no agreed value yet (a value given by two or more
readings). When every cell has an agreed value, the column is accepted if exactly one combination of agreed values
sums to the column's printed total; otherwise it is doubtful. The router never sees published values. The rule this
serves fixes the algorithm, so this brief gives the code itself.

## The file `src/desk_router.py` (copy exactly)
```python
"""The reading desk (M3, T-302): replay recorded readings, sending each cell only to the readers it still needs.

A cell's agreed values are the values given by two or more of its readings so far. Each reader, in order, reads only
the cells of a column that have no agreed value yet. Once every cell has an agreed value, the column is accepted when
exactly one combination of agreed values sums to the printed total, and is doubtful otherwise. The router never
reads published values.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any

MAX_COMBINATIONS = 2


def agreed(readings: Sequence[int | None]) -> set[int]:
    """Return every value given by two or more of the readings; None readings are ignored."""
    counts = Counter(v for v in readings if v is not None)
    return {v for v, k in counts.items() if k >= 2}  # noqa: PLR2004 - two readers agree


def unique_sum(options: Sequence[set[int]], printed: int) -> list[int] | None:
    """Return the one combination (one value per option set, in order) that sums to printed, else None."""
    found: list[list[int]] = []

    def search(i: int, total: int, chosen: list[int]) -> None:
        if len(found) >= MAX_COMBINATIONS:
            return
        if i == len(options):
            if total == printed:
                found.append(list(chosen))
            return
        for v in sorted(options[i]):
            chosen.append(v)
            search(i + 1, total + v, chosen)
            chosen.pop()

    search(0, 0, [])
    return found[0] if len(found) == 1 else None


def run_column(
    cells: Sequence[str], reads: Mapping[str, Mapping[str, int | None]], printed: int, order: Sequence[str]
) -> dict[str, Any]:
    """Return {accepted, step, values, read} for one column (see the module docstring)."""
    readings: dict[str, list[int | None]] = {c: [] for c in cells}
    read: dict[str, list[str]] = {r: [] for r in order}
    for reader in order:
        todo = [c for c in cells if not agreed(readings[c])]
        for c in todo:
            readings[c].append(reads.get(reader, {}).get(c))
        read[reader] = todo
        options = [agreed(readings[c]) for c in cells]
        if all(options):
            combo = unique_sum(options, printed)
            if combo is None:
                return {"accepted": False, "step": None, "values": {}, "read": read}
            return {"accepted": True, "step": reader, "values": dict(zip(cells, combo, strict=True)), "read": read}
    return {"accepted": False, "step": None, "values": {}, "read": read}


def run_desk(
    columns: Sequence[Mapping[str, Any]], reads: Mapping[str, Mapping[str, int | None]], order: Sequence[str]
) -> list[dict[str, Any]]:
    """Return run_column's result for every column, each with its key `cuadro|departamento|variable`, in input order."""
    out = []
    for col in columns:
        res = run_column(col["cell_ids"], reads, col["printed_check"], order)
        out.append({"key": f"{col['cuadro']}|{col['departamento']}|{col['variable']}", **res})
    return out
```

## Known pitfalls
- `reads.get(reader, {}).get(c)`: a reader or a cell with no recorded reading is a None reading, never a KeyError.
- `read[reader] = todo` records the cells sent to each reader, including when they are all of them; a reader after
  the stopping step keeps its empty list.
- Keep the `# noqa: PLR2004 - two readers agree` comment as written.

## How to work
- Create the file with the write tool, then run the checks. Run commands from the current folder; don't `cd`. Keep
  your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/desk_router.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/desk_router.py`; no other file, inside or outside the repo.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/desk_router.py && .venv/bin/python -m ruff check src/desk_router.py tests/test_desk_router.py && .venv/bin/python -m mypy src/desk_router.py && .venv/bin/python -m pytest -q tests/test_desk_router.py tests/test_src_hygiene.py`
