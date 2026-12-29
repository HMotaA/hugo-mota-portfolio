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
from src.cli import arguments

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
OWN_FILES = {"timing.json", "r_stderr.log", "python_stderr.log", ".DS_Store"}  # beside one numbered folder per draw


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


def start_empty(refits_dir: Path) -> None:
    """Make an empty refits folder: no refit from an earlier run is ever read; raise if it holds anything else."""
    if refits_dir.exists():
        foreign = sorted(p.name for p in refits_dir.iterdir() if not (p.name.isdigit() or p.name in OWN_FILES))
        if foreign:
            raise ValueError(f"{refits_dir} holds files that are not refits, so it is not emptied: {foreign[:3]}")
        shutil.rmtree(refits_dir)
    refits_dir.mkdir(parents=True)


def main(argv: list[str]) -> int:
    """CLI: rule_commit draws_dir refits_dir; refit draw 0, apply the timing rule, refit the draws that need it."""
    rule, *folders = arguments(argv, "rule draws_dir refits_dir")
    draws_dir, refits_dir = (Path(a) for a in folders)
    start_empty(refits_dir)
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
    (refits_dir / "timing.json").write_text(json.dumps(timing, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(timing))  # noqa: T201 - one result line
    return 3 if stop else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
