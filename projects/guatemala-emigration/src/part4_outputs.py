"""Part 4 final outputs (prereg-part4 §5): winner refitted on all 18, 200 refits, crossings 1-8, odds ratios."""

import json
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src import part4_data as p4
from src import part4_final as fn
from src import part4_folds as pf
from src import part4_tables as tb
from src.dataset import DEPT_CODES
from src.fits import finite
from src.rlog import run_rscript
from src.run_inputs import guard
from src.themes import load_config

N_ARGS = 8
COEF_SCRIPT = Path(__file__).with_name("part4_coef.R")


def dev_frame(cells_path: str, dataset_csv: str, geo_csv: str, themes_json: str, test_json: str, keys: list[str],  # noqa: PLR0913 - one run's inputs, passed explicitly
              drop_unlisted: bool) -> pd.DataFrame:
    """Development cells collapsed on keys with the municipal inputs (test departments removed first)."""
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    cells = pd.read_parquet(cells_path)
    cells = cells[~cells["dep"].isin({DEPT_CODES[n] for n in names})]
    data = pd.read_csv(dataset_csv)
    inputs = p4.municipal_inputs(data, pd.read_csv(geo_csv), load_config(Path(themes_json)),
                                 pd.Series(True, index=data.index))
    return p4.frame(cells, inputs, keys, drop_unlisted)


def coefficients(frame: pd.DataFrame, keys: list[str], workdir: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Odds ratios from COEF_SCRIPT on frame (through run_rscript); raises if the fit did not converge."""
    workdir.mkdir(parents=True, exist_ok=True)
    paths = [workdir / n for n in ("tr.csv", "coef.csv", "info.json")]
    frame.to_csv(paths[0], index=False)
    run_rscript(["Rscript", str(COEF_SCRIPT), *map(str, paths), ",".join(keys)])
    info = json.loads(paths[2].read_text(encoding="utf-8"))
    if not info["convergio"]:
        raise RuntimeError("coefficient fit did not converge")
    coef = pd.read_csv(paths[1])
    numbers = coef.select_dtypes("number").to_numpy()
    finite(numbers, len(coef), "coefficients")
    return coef, info


def crossings(frame: pd.DataFrame, p: np.ndarray, refits: np.ndarray | None, numbers: list[int],
              show: dict[int, np.ndarray] | None = None) -> dict[int, pd.DataFrame]:
    """Tables tb.CROSSINGS[n] over the frame's cells in the window; `show` maps n to an override mask."""
    w = tb.window(frame)
    cells = frame[w]
    out = {}
    for n in numbers:
        rows, cols = tb.CROSSINGS[n]
        out[n] = tb.table(cells, p[w], None if refits is None else refits[w], rows, cols,
                          None if show is None else show[n])
    return out


def main(argv: list[str]) -> int:
    """CLI: cells dataset_dev geo themes test_json bakeoff_json workdir out_dir [workers]; aggregates only in out_dir.

    Writes cruce_1.csv .. cruce_8.csv, coeficientes.csv and resumen.json. The final predictions are kept in
    workdir/final_p.npy and read back if present (resume), like the refits. workers (default 1) is the number of
    refits run at once; the output does not depend on it.
    """
    if len(argv) not in (N_ARGS, N_ARGS + 1):
        raise ValueError("expected 8 or 9 arguments")
    cells_path, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, workdir, out_dir = argv[:N_ARGS]
    workers = int(argv[N_ARGS]) if len(argv) > N_ARGS else 1
    win = json.loads(Path(bakeoff_json).read_text(encoding="utf-8"))
    name = win["ganador"]
    frame = dev_frame(cells_path, dataset_csv, geo_csv, themes_json, test_json, p4.CORE, False)
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    ab = fn.final_map(name, frame, p4.CORE, name in win["recalibrados"], work / "map")
    path = work / "final_p.npy"
    guard(work, path.name, name=name, frame=frame, ab=ab)
    if not path.exists():
        p = fn.fit_full(name, frame, frame, p4.CORE, work / "final")
        part = path.with_name("final_p.part.npy")
        np.save(part, p if ab == (0.0, 1.0) else pf.apply_map(p, ab))
        os.replace(part, path)
    p = np.load(path)
    refits = fn.refits(name, frame, frame, p4.CORE, ab, work / "refits", workers=workers)
    tables = crossings(frame, p, refits, list(range(1, 9)))
    coef, info = coefficients(frame, p4.CORE, work / "coef")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for n, t in tables.items():
        t.to_csv(out / f"cruce_{n}.csv", index=False)
    coef.to_csv(out / "coeficientes.csv", index=False)
    w = tb.window(frame)
    summary = {"ganador": name, "recalibrado": name in win["recalibrados"], "mapa": list(ab),
               "refits": int(refits.shape[1]), "celdas": len(frame), "persona_anios_ventana": int(frame["py"][w].sum()),
               "eventos_ventana": int(frame["ev"][w].sum()), "coef_convergio": info["convergio"]}
    (out / "resumen.json").write_text(json.dumps(summary, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
