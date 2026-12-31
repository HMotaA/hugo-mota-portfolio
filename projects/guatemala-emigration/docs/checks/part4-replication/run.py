"""Fit the Part 4 logistic model from scratch (rule: RULE.md). Usage: python run.py train.csv.

Writes summary.json, coefficients.csv and profile.csv: aggregates only, no cell is printed or saved.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import time

import numpy as np
import pandas as pd
from fitter import Array, Codes, Fit, Model, holm
from scipy import interpolate, optimize, stats

HERE = Path(__file__).parent
KEYS = ["sex", "age_b", "t", "area", "ident", "size_b", "kids_b"]
INPUTS = ["Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
          "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km"]
STARTS = [(0.02, 0.3), (1.5, 1.5), (0.5, 0.5), (0.1, 1.0), (1.0, 0.05)]
GRID = [0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.15, 1.3, 1.5, 1.75, 2.0]
BAD_SD = 0.02
DROP = 1.92
STEP = 0.05


def load(path: str) -> tuple[Model, list[str], dict[str, float]]:
    """Read the cells, check that municipal values are constant within municipality, and code the keys."""
    cells = pd.read_csv(path, usecols=["dep", "muni_2002", *KEYS, "py", "ev", *INPUTS], engine="pyarrow")
    if cells.isna().any().any() or (cells["ev"] > cells["py"]).any():
        raise ValueError("missing values or more events than person-years")
    codes: list[Codes] = []
    names = ["(Intercept)"]
    for key in KEYS:
        code, levels = pd.factorize(cells[key], sort=True)
        codes.append(code.astype(np.int64))
        names += [f"{key}{level}" for level in levels[1:]]
    muni, _ = pd.factorize(cells["muni_2002"], sort=True)
    dep, _ = pd.factorize(cells["dep"], sort=True)
    town = cells[INPUTS].assign(dep=dep).groupby(muni)
    if (town.nunique() != 1).any().any():
        raise ValueError("a municipal value varies within a municipality")
    first = town.first()
    model = Model(codes, muni.astype(np.int64), first["dep"].to_numpy(np.int64), first[INPUTS].to_numpy(float),
                  cells["ev"].to_numpy(float), cells["py"].to_numpy(float))
    counts = {"rows": len(cells), "events": float(cells["ev"].sum()), "person_years": float(cells["py"].sum()),
              "departments": model.n_dep, "municipalities": model.n_muni, "fixed_effects": model.n_fixed}
    return model, names + INPUTS, counts


def sd_uncertainty(model: Model, best: Fit) -> tuple[Array, Array]:
    """Covariance of the log SDs (numerical Hessian of the criterion) and the coefficients' slopes on them."""
    centre = np.log(np.array(best.sds))

    def at(i: float, j: float) -> Fit:
        sds = np.exp(centre + STEP * np.array([i, j]))
        return model.fit((float(sds[0]), float(sds[1])), best.coef)

    up, down, right, left = at(1, 0), at(-1, 0), at(0, 1), at(0, -1)
    cross = (at(1, 1).criterion - at(1, -1).criterion - at(-1, 1).criterion + at(-1, -1).criterion) / 4
    curve = np.array([[up.criterion + down.criterion - 2 * best.criterion, cross],
                      [cross, right.criterion + left.criterion - 2 * best.criterion]]) / STEP**2
    slopes = np.column_stack([up.coef - down.coef, right.coef - left.coef]) / (2 * STEP)
    return np.linalg.inv(-curve), slopes


def coefficient_table(model: Model, best: Fit, names: list[str], cov: Array, slopes: Array) -> pd.DataFrame:
    """Tabulate the fixed terms with both kinds of standard error, and Holm over the 12 inputs."""
    n = model.n_fixed
    inverse = np.linalg.inv(best.hessian)[:n, :n]
    table = pd.DataFrame({"term": names, "estimate": best.coef[:n], "se": np.sqrt(np.diag(inverse))})
    table["se_with_sd_uncertainty"] = np.sqrt(np.diag(inverse + slopes[:n] @ cov @ slopes[:n].T))
    table["z"] = table["estimate"] / table["se"]
    table["p_normal"] = 2 * stats.norm.sf(table["z"].abs())
    for kind, column in (("p_holm", "se"), ("p_holm_with_sd_uncertainty", "se_with_sd_uncertainty")):
        last = table.tail(len(INPUTS))
        p_values = 2 * stats.norm.sf((last["estimate"] / last[column]).abs().to_numpy(float))
        table.loc[last.index, kind] = holm(p_values)
    return table


def profile_table(model: Model, best: Fit) -> tuple[pd.DataFrame, list[float]]:
    """Criterion over the department SD, and the two SDs where it falls by 1.92."""
    rows = {best.sds[0]: best}
    near = best
    below = sorted((g for g in GRID if g < best.sds[0]), reverse=True)
    for grid in (below, [g for g in GRID if g > best.sds[0]]):
        near = best
        for sd in grid:
            near = rows[sd] = model.profile(sd, near)
    order = sorted(rows)
    table = pd.DataFrame({"dep_sd": order, "muni_sd": [rows[s].sds[1] for s in order],
                          "criterion": [rows[s].criterion for s in order]})
    table["drop"] = best.criterion - table["criterion"]
    curve = interpolate.PchipInterpolator(np.log(order), table["drop"] - DROP)
    ends = []
    for low, high in ((order[0], best.sds[0]), (best.sds[0], order[-1])):
        crosses = curve(np.log(low)) * curve(np.log(high)) < 0
        ends.append(float(np.exp(optimize.brentq(curve, np.log(low), np.log(high)))) if crosses else float("nan"))
    return table, ends


def main() -> None:
    """Run the whole rule."""
    began = time.time()
    model, names, counts = load(sys.argv[1])
    out: dict[str, object] = {"data": counts, "starts": []}
    fits = []
    for start in STARTS:
        fit, evaluations = model.optimise(start)
        fits.append(fit)
        out["starts"] += [{"start": start, "dep_sd": fit.sds[0], "muni_sd": fit.sds[1],  # type: ignore[operator]
                           "criterion": fit.criterion, "evaluations": evaluations}]
        print(start, fit.sds, fit.criterion, round(time.time() - began), flush=True)  # noqa: T201
    best = max(fits, key=lambda f: f.criterion)
    cov, slopes = sd_uncertainty(model, best)
    coefficient_table(model, best, names, cov, slopes).to_csv(HERE / "coefficients.csv", index=False)
    table, ends = profile_table(model, best)
    table.to_csv(HERE / "profile.csv", index=False)
    checks = [best.criterion - model.profile(end, best).criterion for end in ends if np.isfinite(end)]
    out |= {"dep_sd": best.sds[0], "muni_sd": best.sds[1], "criterion": best.criterion, "loglik": best.loglik,
            "criterion_at_dep_sd_0_02": float(table.loc[table["dep_sd"] == BAD_SD, "criterion"].iloc[0]),
            "dep_sd_interval_drop_1_92": ends, "drop_refitted_at_ends": checks,
            "log_sd_standard_errors": np.sqrt(np.diag(cov)).tolist(), "secondary_pql_sds": model.pql(best)}
    out["seconds"] = time.time() - began
    (HERE / "summary.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
