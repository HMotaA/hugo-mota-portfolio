"""Put the second round's results into fits.csv: an open row is replaced in its place, a decided one is never touched.

The stability of the household types and step 9's second Gaussian process had no row; they are added at the end.

Usage, from the project root: .venv/bin/python docs/checks/fit-audit/merge.py <scratch>
Reads <scratch>/mixed and <scratch>/rows. Only the subset families and the Gaussian processes are refreshed: more refits
or more starts stand behind them now. collect.py built the first round's table; it
would undo the corrections noted since, so it is not run.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402


import pandas as pd

sys.path[:0] = [".", "docs/checks/fit-audit"]
from collect import COLUMNS, HERE, mixed_rows, variances

ROWS = ("side", "gp", "nb", "poisson", "homes_ari", "subsets", "spatial")
FAMILY = ("GP-", "JACK-PT-")  # open rows that stand for many: GP-MH-e becomes GP-MH-e-01 to -22

REFRESHED = (
    "SUBSETS-",
    "GP-",
    "STEP9-e",
    "P4-no-addback",
    "P4-sensibilidad",
    "P4-extended",
)  # decided rows with more refits or more starts behind them since
PAGES = {  # where the corrected folds are printed
    "GP-PRED-": "docs/results-prediction.md, sensitivity section",
    "GP-SENS-": "docs/results-prediction.md, The three promised sensitivity runs",
    "GP-MH-": "docs/checks/municipal-history/README.md, Prediction",
}
ADDED = ("LCA-stability", "STEP9-e_lineal")  # published fits that had no row


def found(scratch: Path) -> pd.DataFrame:
    """Return every row the scripts have left, in the columns of fits.csv."""
    parts = [pd.DataFrame(mixed_rows(scratch / "mixed"), columns=COLUMNS)]
    parts += [pd.read_csv(p) for n in ROWS if (p := scratch / "rows" / f"{n}.csv").exists()]
    out = pd.concat(parts, ignore_index=True)
    out["script"] = out["script"].str.replace(r" \((.*)\)$", r";\1", regex=True)
    return out


def paged(rows: pd.DataFrame) -> pd.DataFrame:
    """Mark a Gaussian-process fold that is short as corrected, with the page that prints it at the best found.

    Only for models already corrected there: a fold of a model with no correction yet stays `wrong`.
    """
    text = Path("docs/checks/fit-audit/corrected_gains.csv").read_text(encoding="utf-8")
    fit = str(rows["fit_id"].iloc[0])
    page = next((v for k, v in PAGES.items() if fit.startswith(k)), "")
    if not page or rows["verdict"].iloc[0] != "wrong":
        return rows
    run = {"GP-PRED": "main", "GP-MH": "municipal-history"}.get("-".join(fit.split("-")[:2]), fit.split("-")[2])
    model = fit.split("-")[-2] + ("+h" if run == "municipal-history" else "")
    if f"\n{run},{model}," not in text:
        return rows
    return rows.assign(verdict="corrected", note=rows["note"] + f"; page corrected 2026-12-26: {page}")


def main() -> None:
    """Rewrite fits.csv and print the count of fits by verdict, before and after."""
    path = HERE / "fits.csv"
    old, new = pd.read_csv(path, dtype=str, keep_default_na=False), found(Path(sys.argv[1]))
    new = new[new["verdict"] != "not_checked"]
    count = old.groupby("verdict")["fit_id"].nunique()
    out, used = [], set()
    for fit, rows in old.groupby("fit_id", sort=False):
        name = str(fit)
        mine = new[new["fit_id"] == name]
        if mine.empty and name.startswith(FAMILY):
            mine = new[new["fit_id"].str.startswith(name + "-")]
        opened = (rows["verdict"] == "not_checked").all() or name.startswith(REFRESHED)
        if mine.empty or not opened:
            out.append(rows)
            continue
        out.append(paged(mine))
        used |= set(mine["fit_id"])
    out.append(new[new["fit_id"].str.startswith(ADDED) & ~new["fit_id"].isin(set(old["fit_id"]))])
    t = pd.concat(out, ignore_index=True)
    if t.duplicated(["fit_id", "component"]).any() or t.groupby("fit_id")["verdict"].nunique().max() > 1:
        raise ValueError("a fit has a repeated component or two verdicts")
    t = t[COLUMNS]
    t.insert(COLUMNS.index("component"), "variances", variances(t))
    t.to_csv(path, index=False)
    after = t.groupby("verdict")["fit_id"].nunique()
    sys.stdout.write(f"{len(used)} fits written\n{pd.DataFrame({'before': count, 'after': after}).fillna(0)}\n")


if __name__ == "__main__":
    main()
