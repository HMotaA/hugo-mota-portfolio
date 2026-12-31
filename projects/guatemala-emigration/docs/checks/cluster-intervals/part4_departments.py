"""Part 4 intervals that allow for differences between departments (descriptive, computed after the results).

Why: the published intervals (`reports/probabilidades/coeficientes.csv`) treat every trait and every 2002 condition as
going with leaving in the same way in every department. Part 2's intervals had the same limit (`part2_departments.py`).

Fixed and committed before any of these fits ran. Known beforehand: the published table, the crude odds ratio of women
against men in each department (0.06 to 0.50), and Part 2's result, where nothing survived.
1. Delete-one-department jackknife for all 41 coefficients: the model of `src/part4_coef.R`, inputs scaled once over the
   development municipalities, 18 refits. Standard error sqrt(17/18 * sum((b_g - b)^2)); interval and p-value from
   t with 17 degrees of freedom.
2. Holm over the 12 coefficients of 2002 conditions, the family of docs/results-part4.md. A condition "survives" if
   its adjusted p-value is under 0.05. People's traits get intervals only, as published.
3. A second view: the same model with a slope that may differ by department, for women against men and for the
   conditions whose published row survives Holm and varies inside departments (education, farm work), plus the urban
   share. Wald 95%.
The published table stays as it is, whatever comes out. Any fit that does not converge is reported and stops the run.

The 4 test departments are dropped as the file is read: the read is filtered, so no row of theirs reaches
this script, and the departments that do are checked. Hugo approved this read on 2026-12-26.

Run from the project root: .venv/bin/python docs/checks/cluster-intervals/part4_departments.py WORK_DIR
WORK_DIR holds person-year cells, so it must be outside the repository. Finished fits are kept there and not run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, ".")
sys.path.insert(0, "docs/checks/cluster-intervals")
from part2_departments import holm

from src import part4_data as p4
from src.dataset import DEPT_CODES
from src.predict_base import INPUTS
from src.rlog import run_rscript
from src.run_inputs import guard
from src.themes import load_config

HERE = Path("docs/checks/cluster-intervals")
CELLS = "sealed/person_years/cells_a.parquet"
PUBLISHED = "reports/probabilidades/coeficientes.csv"
SLOPES = {"mujer": "sex2", "Education": "Education", "Farm": "Farm", "Urban__urbana": "Urban__urbana"}
MATCH = 1e-3  # log-odds; the full fit must give the published estimates back
ODDS = {"or": "estimado", "or_inf": "ic_inf", "or_sup": "ic_sup"}
AT_ONCE = 6  # R here has no openMP: one core per fit, whatever nthreads says


def dev_cells() -> pd.DataFrame:
    """Return the development departments' cells joined to the 2002 inputs; no test row is ever loaded."""
    names = json.loads(Path("config/test_departments.json").read_text(encoding="utf-8"))["test_departments"]
    locked = sorted(DEPT_CODES[n] for n in names)
    cells = pd.read_parquet(CELLS, filters=[("dep", "not in", locked)])
    data = pd.read_csv("data/derived/dataset_dev.csv")
    kept = set(cells["dep"].unique())
    if kept & set(locked) or kept != set(data["departamento"].unique()):
        raise ValueError("the cells are not those of the development departments")
    geo = pd.read_csv("data/derived/geo_2002.csv")
    inputs = p4.municipal_inputs(data, geo, load_config(Path("config/themes.json")), pd.Series(True, index=data.index))
    return p4.frame(cells, inputs, p4.CORE, False)


def one(work: Path, left_out: int, slope: str) -> pd.DataFrame:
    """Return one fit's table, running it unless it is already saved."""
    path = work / f"fit_{left_out:02d}_{slope}.csv"
    if not path.exists():
        part = path.with_suffix(".part")
        cmd = ["Rscript", str(HERE / "part4_fit.R"), str(work / "train.csv"), str(part), ",".join(p4.CORE)]
        run_rscript([*cmd, str(left_out), slope])
        part.rename(path)
    t = pd.read_csv(path).set_index("termino")
    if not t["convergio"].all():
        raise RuntimeError(f"the fit without department {left_out} (slope: {slope}) did not converge")
    print(f"done: without {left_out}, slope {slope}, {t['segundos'].iloc[0]:.0f} s", flush=True)
    return t


def odds(table: pd.DataFrame) -> pd.DataFrame:
    """Return the table with its estimate and interval as odds ratios too, the form of docs/results-part4.md."""
    return table.assign(**{a: np.exp(table[b]) for a, b in ODDS.items()})


def main(argv: list[str]) -> None:
    """Fit once in full, 18 times without a department and 4 times with a slope by department; write two tables."""
    work = Path(argv[0]).resolve()
    if work.is_relative_to(Path.cwd().resolve().parents[1]):
        raise ValueError("WORK_DIR must be outside the repository: it holds person-year cells")
    work.mkdir(parents=True, exist_ok=True)
    frame = dev_cells()
    guard(work, "fit_*.csv", frame=frame)
    frame.to_csv(work / "train.csv", index=False)
    departments = sorted(int(d) for d in frame["dep"].unique())
    full = one(work, 0, "none")["estimado"]
    published = pd.read_csv(PUBLISHED).set_index("termino")
    worst = float((full - published["estimado"]).abs().max())
    print(f"full fit against the published table: largest difference {worst:.2e}", flush=True)
    if len(full) != len(published) or not worst <= MATCH:
        raise ValueError("the full fit is not the published one")
    jobs = [*((d, "none") for d in departments), *((0, s) for s in SLOPES)]
    with ThreadPoolExecutor(max_workers=AT_ONCE) as pool:
        fits = dict(zip(jobs, pool.map(lambda j: one(work, *j), jobs), strict=True))
    k = len(departments)
    rest = pd.concat([fits[d, "none"]["estimado"] for d in departments], axis=1, keys=departments)
    ee = np.sqrt((k - 1) / k * rest.sub(full, axis=0).pow(2).sum(axis=1, min_count=k))
    half = stats.t.ppf(0.975, k - 1) * ee
    out = pd.DataFrame({"estimado": full, "ee": ee, "ic_inf": full - half, "ic_sup": full + half})
    out["ee_publicado"] = published["ee"]
    out["p"] = 2 * stats.t.sf((full / ee).abs(), k - 1)
    out["holm"] = holm(out.loc[INPUTS, "p"])
    out["min_sin_un_dep"], out["max_sin_un_dep"] = rest.min(axis=1), rest.max(axis=1)
    odds(out).round(6).to_csv(HERE / "part4_departments.csv", index_label="termino")
    z = stats.norm.ppf(0.975)
    rows = []
    for slope, term in SLOPES.items():
        r = fits[0, slope].loc[term]
        b, e = r["estimado"], r["ee"]
        rows.append([term, b, e, b - z * e, b + z * e, r["sd_pendiente"]])
    head = ["termino", "estimado", "ee", "ic_inf", "ic_sup", "sd_pendiente"]
    odds(pd.DataFrame(rows, columns=head)).round(6).to_csv(HERE / "part4_slopes.csv", index=False)
    print(out.round(3).to_string())
    print(pd.DataFrame(rows, columns=head).round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1:])
