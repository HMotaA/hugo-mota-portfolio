"""Part 4 locked departments (prereg-part4 §5): opened once, after everything else; a sanity check only."""

import json
import sys
from pathlib import Path

import pandas as pd

from src import part4_data as p4
from src import part4_final as fn
from src import part4_folds as pf
from src import part4_outputs as po
from src import part4_score as sc
from src.dataset import DEPT_CODES
from src.themes import load_config


def locked_frame(cells_path: str, todos_csv: str, geo_csv: str, themes_json: str, test_json: str,  # noqa: PLR0913 - one run's inputs, passed explicitly
                 keys: list[str]) -> pd.DataFrame:
    """Test-department cells with inputs from the development PCA and z-scores (fitted on non-test rows of todos)."""
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    test = {DEPT_CODES[n] for n in names}
    cells = pd.read_parquet(cells_path)
    todos = pd.read_csv(todos_csv)
    inputs = p4.municipal_inputs(todos, pd.read_csv(geo_csv), load_config(Path(themes_json)),
                                 ~todos["departamento"].isin(test))
    return p4.frame(cells[cells["dep"].isin(test)], inputs, keys, False)


def main(argv: list[str]) -> int:
    """CLI: cells dataset_dev dataset_todos geo themes test_json bakeoff_json workdir out_dir.

    Refuses if out_dir/bloqueados.json exists (the locked departments are opened once). The winner is fitted on all
    development cells (with its child-18 map if it was recalibrated) and predicts the locked cells; writes the scores
    on all locked cells to bloqueados.json and crossing 1 (2008-2017) to bloqueados_cruce_1.csv.
    """
    cells, dev_csv, todos_csv, geo_csv, themes_json, test_json, bakeoff_json, workdir, out_dir = argv
    out = Path(out_dir)
    if (out / "bloqueados.json").exists():
        raise RuntimeError("the locked departments were already opened")
    win = json.loads(Path(bakeoff_json).read_text(encoding="utf-8"))
    name = win["ganador"]
    dev = po.dev_frame(cells, dev_csv, geo_csv, themes_json, test_json, p4.CORE, False)
    locked = locked_frame(cells, todos_csv, geo_csv, themes_json, test_json, p4.CORE)
    work = Path(workdir)
    ab = fn.final_map(name, dev, p4.CORE, name in win["recalibrados"], work / "map")
    p = fn.fit_full(name, dev, locked, p4.CORE, work / "fit")
    p = p if ab == (0.0, 1.0) else pf.apply_map(p, ab)
    py, ev = locked["py"].to_numpy(float), locked["ev"].to_numpy(float)
    summary = {"modelo": name, "departamentos": sorted(int(d) for d in locked["dep"].unique()),
               "celdas": len(locked), "persona_anios": int(py.sum()), "eventos": int(ev.sum()),
               **sc.scores(p, py, ev)}
    out.mkdir(parents=True, exist_ok=True)
    po.crossings(locked, p, None, [1])[1].to_csv(out / "bloqueados_cruce_1.csv", index=False)
    (out / "bloqueados.json").write_text(json.dumps(summary, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
