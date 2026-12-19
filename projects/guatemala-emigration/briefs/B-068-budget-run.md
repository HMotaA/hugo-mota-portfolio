# Brief B-068: the error budget's refit runner (exact-code brief, new file)

## Goal
Create `src/budget_run.py` with exactly the code below. The tests in `tests/test_budget_run.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_budget_run.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`** or any
  other file in `src/`. The module calls three existing command-line entry points, each
  `main(argv: list[str]) -> int`: `src.part2.main`, `src.compare.main` and `src.dataset.main`. You do not need to
  open those files; the tests replace them with spies, so no R model runs in a test.
- **Never run the module itself, never run R, and never run anything in the scripts folder**; the judge does.

## Context
M4 T-403. The error budget refits the study's models on a draw only when that draw changes a model input. This
runner refits draw 0 (the published data, a reproduction check), applies the rule's timing limit, and for each draw
that changes an input writes a patched copy of the report's long table, rebuilds the dataset from it and refits
Part 2 and the Part 1 comparison. The rule fixes every detail, so this brief gives the code itself.

## The file `src/budget_run.py` (copy exactly)
```python
"""Refit the error budget's draws (docs/prereg-error-budget.md): draw 0, then every draw that changes a model input."""

import csv
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any

from src import compare, dataset, part2

LONG = Path("data/ine2002/censo2002_municipios_formato_largo.csv")
KEYS = Path("data/crosswalk/filas_2002_a_codigo.csv")
CUADRO16 = Path("data/ine2002/cuadro_16_hogares_con_emigrante_1992_2002_departamentos.csv")
TARGET = Path("data/derived/target_2018_dev.csv")
TEST = Path("config/test_departments.json")
THEMES = Path("config/themes.json")
GEO = Path("data/derived/geo_2002.csv")
NEIGHBOURS = Path("data/derived/vecinos_2002.csv")
PUBLISHED = Path("data/derived/dataset_dev.csv")
N_DRAWS = 200
LIMIT_S = 10 * 3600  # the timing rule: stop when the refits would take more than 10 hours
RESULTS = ("part2_models.csv", "comparacion.csv")


def draws_to_refit(draws_dir: Path, themes: dict[str, Any], test_departments: set[str]) -> list[int]:
    """Return the draws (1 to 200) that change a cell of a theme column in a development department."""
    columns = set(re.findall(r'"([a-d]\d+__[a-z0-9_]+)"', json.dumps(themes)))
    out = []
    for d in range(1, N_DRAWS + 1):
        changed = json.loads((draws_dir / f"draw_{d}.json").read_text(encoding="utf-8"))["changed"]
        for cell_id in changed:
            cuadro, dept, _fila, variable = cell_id.split("|")
            if f"{cuadro.lower()}__{variable}" in columns and dept not in test_departments:
                out.append(d)
                break
    return out


def patch_long(long_csv: Path, changed: dict[str, int], out_csv: Path) -> None:
    """Write the long table with each changed cell's value replaced; raise if a changed cell is not in the table."""
    seen = set()
    with long_csv.open(encoding="utf-8", newline="") as src, out_csv.open("w", encoding="utf-8", newline="") as dst:
        reader = csv.DictReader(src)
        writer = csv.DictWriter(dst, fieldnames=reader.fieldnames or [])
        writer.writeheader()
        for row in reader:
            key = f"{row['cuadro']}|{row['departamento']}|{row['fila']}|{row['variable']}"
            if key in changed:
                row["valor"] = str(changed[key])
                seen.add(key)
            writer.writerow(row)
    missing = set(changed) - seen
    if missing:
        raise ValueError(f"changed cells not in the long table: {sorted(missing)[:3]}")


def refit(dataset_csv: Path, out_dir: Path) -> float:
    """Run Part 2 and the Part 1 comparison on one dataset into out_dir; return the seconds it took."""
    out_dir.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    part2.main([str(dataset_csv), str(GEO), str(THEMES), "src/glmm.R", str(out_dir / "part2_models.csv")])
    compare.main([str(dataset_csv), str(GEO), str(THEMES), "src/glmm_pred.R", str(NEIGHBOURS), str(out_dir)])
    return time.monotonic() - start


def main(argv: list[str]) -> int:
    """CLI: rule_commit draws_dir refits_dir; refit draw 0, apply the timing rule, refit the draws that need it."""
    rule, draws_dir, refits_dir = argv[0], Path(argv[1]), Path(argv[2])
    if refits_dir.exists():
        shutil.rmtree(refits_dir)  # no refit from an earlier run is ever read
    refits_dir.mkdir(parents=True)
    os.environ["R_STDERR_LOG"] = str(refits_dir / "r_stderr.log")
    seconds = refit(PUBLISHED, refits_dir / "0")
    for name in RESULTS:
        (refits_dir / "0" / f"{name}.rule").write_text(rule + "\n", encoding="utf-8")
    themes = json.loads(THEMES.read_text(encoding="utf-8"))
    test = set(json.loads(TEST.read_text(encoding="utf-8"))["test_departments"])
    todo = draws_to_refit(draws_dir, themes, test)
    timing = {"rule_commit": rule, "draw0_seconds": round(seconds, 1), "refit_draws": todo}
    stop = len(todo) * seconds > LIMIT_S
    for d in [] if stop else todo:
        folder = refits_dir / str(d)
        folder.mkdir()
        changed = json.loads((draws_dir / f"draw_{d}.json").read_text(encoding="utf-8"))["changed"]
        patch_long(LONG, changed, folder / "long.csv")
        args = [folder / "long.csv", KEYS, CUADRO16, TARGET, TEST, folder / "dataset.csv"]
        dataset.main([str(a) for a in args])
        refit(folder / "dataset.csv", folder)
    timing["stopped_by_timing_rule"] = stop
    (refits_dir / "timing.json").write_text(json.dumps(timing, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(timing))  # noqa: T201 - one result line
    return 3 if stop else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## Known pitfalls
- Keep `csv.DictWriter(dst, fieldnames=reader.fieldnames or [])` without a `lineterminator` argument: the real
  table uses the csv module's default line ending, and a test checks the copy is byte-identical.
- Keep the `# noqa: T201 - one result line` comment and the order of the steps in `main` as written.

## How to work
- Create the file with the write tool, then run the checks. Run commands from the current folder; don't `cd`. Keep
  your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/budget_run.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/budget_run.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/budget_run.py && .venv/bin/python -m ruff check src/budget_run.py tests/test_budget_run.py && .venv/bin/python -m mypy --follow-imports=silent src/budget_run.py && .venv/bin/python -m pytest -q tests/test_budget_run.py tests/test_src_hygiene.py`
