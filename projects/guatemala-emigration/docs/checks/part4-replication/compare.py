"""Compare the blind refit with docs/checks/part4-variance (written after both were known). Usage: compare.py train.csv.

Also refits at the correction's SDs, to test whether the SDs explain the gaps, and at the ends of the department SD's
interval, to see which Holm verdicts depend on it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json

import numpy as np
import pandas as pd
from fitter import Fit, holm
from run import INPUTS, load
from scipy import stats

HERE = Path(__file__).parent
THEIRS = HERE.parent / "part4-variance"
ALPHA = 0.05


def gaps(estimate: pd.Series, se: pd.Series, other: pd.DataFrame) -> dict[str, object]:
    """Largest gaps in coefficients (in standard errors) and in standard errors (in percent), with their terms."""
    shift = (other["estimado"] - estimate).abs() / se
    ratio = (other["ee"] / se - 1).abs() * 100
    return {"coef_gap_in_se": float(shift.max()), "coef_term": str(shift.idxmax()),
            "se_gap_pct": float(ratio.max()), "se_term": str(ratio.idxmax()),
            "se_gap_pct_people_and_years": float(ratio.drop(INPUTS).max()),
            "coef_gap_in_se_people_and_years": float(shift.drop(INPUTS).max())}


def main() -> None:
    """Write comparison.csv, comparison.json and holm_by_sd.csv."""
    mine = pd.read_csv(HERE / "coefficients.csv").set_index("term").drop("(Intercept)")
    theirs = pd.read_csv(THEIRS / "coeficientes_modelo.csv").set_index("termino")
    if set(mine.index) != set(theirs.index):
        raise ValueError("the two tables have different terms")
    theirs = theirs.loc[mine.index]
    summary = json.loads((HERE / "summary.json").read_text())
    other = json.loads((THEIRS / "resumen.json").read_text())
    their_holm = pd.Series(holm(2 * stats.norm.sf((theirs["estimado"] / theirs["ee"]).abs().loc[INPUTS])), INPUTS)
    table = pd.DataFrame({"refit": mine["estimate"], "correction": theirs["estimado"], "refit_se": mine["se"],
                          "correction_se": theirs["ee"], "refit_holm": mine["p_holm"], "correction_holm": their_holm})
    table.loc[mine.index].to_csv(HERE / "comparison.csv", index_label="term")

    model, names, _ = load(sys.argv[1])
    place = [names.index(name) for name in INPUTS]

    def refit(sds: tuple[float, float]) -> tuple[Fit, pd.Series, pd.Series]:
        fit = model.fit(sds)
        se = np.sqrt(np.diag(np.linalg.inv(fit.hessian)))
        return fit, pd.Series(fit.coef[: len(names)], names), pd.Series(se[: len(names)], names)

    at_theirs, estimate, se = refit((other["sd_departamento"], other["sd_municipio"]))
    low, high = summary["dep_sd_interval_drop_1_92"]
    near = model.fit((summary["dep_sd"], summary["muni_sd"]))
    verdicts = {}
    for label, sd in (("low", low), ("optimum", summary["dep_sd"]), ("high", high)):
        fit = near if label == "optimum" else model.profile(sd, near)
        _, values, errors = refit(fit.sds)
        p_values = 2 * stats.norm.sf((values / errors).abs().to_numpy()[place])
        verdicts[f"holm_dep_sd_{sd:.3f}"] = holm(p_values)
    pd.DataFrame(verdicts, index=INPUTS).to_csv(HERE / "holm_by_sd.csv", index_label="term")
    out = {
        "sd_department": [summary["dep_sd"], other["sd_departamento"]],
        "sd_municipality": [summary["muni_sd"], other["sd_municipio"]],
        "sd_gap_pct": [100 * (other["sd_departamento"] / summary["dep_sd"] - 1),
                       100 * (other["sd_municipio"] / summary["muni_sd"] - 1)],
        "score_gain_over_bad_sd": [summary["criterion"] - summary["criterion_at_dep_sd_0_02"],
                                   other["freml_publicado"] - other["freml_corregido"]],
        "as_committed": gaps(mine["estimate"], mine["se"], theirs),
        "refit_at_correction_sds": gaps(estimate.loc[mine.index], se.loc[mine.index], theirs),
        "drop_in_refit_criterion_at_correction_sds": summary["criterion"] - at_theirs.criterion,
        "holm_verdicts_that_differ": [k for k in INPUTS if (mine["p_holm"][k] < ALPHA) != (their_holm[k] < ALPHA)],
    }
    (HERE / "comparison.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
