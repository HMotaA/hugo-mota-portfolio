"""Build fits.csv from the small result files of the checks (RULE.md). Aggregates only.

Usage, from the project root: .venv/bin/python docs/checks/fit-audit/collect.py <scratch>
Other scripts of this folder leave rows in <scratch>/rows/*.csv, already in the columns of fits.csv.
"""

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path("docs/checks/fit-audit")
COLUMNS = [
    "fit_id",
    "doc",
    "script",
    "tool",
    "criterion_published",
    "criterion_best",
    "component",
    "sd_published",
    "sd_checked",
    "second_method",
    "verdict",
    "note",
]
LIMIT = 0.1  # RULE.md: units of the restricted log-likelihood
SECOND = "laplace.py: same Laplace REML, Nelder-Mead from several starts and a grid"
Z = 1.959963984540054


def sds_differ(a: float, b: float) -> bool:
    """Apply RULE.md: SDs differ when they are more than 5% and more than 0.01 apart."""
    return abs(a - b) > 0.01 and abs(a - b) > 0.05 * max(a, b)  # noqa: PLR2004 - RULE.md


def consequence(r: dict) -> str:
    """Say what changes in the model's own coefficients, or in the held-out error, at the best fit."""
    parts = []
    for t, (b, se, b2, se2) in r["own"].items():
        flips = ((b - Z * se) * (b + Z * se) > 0) != ((b2 - Z * se2) * (b2 + Z * se2) > 0)
        parts.append(
            f"{t} {b:.3f} (se {se:.3f}) -> {b2:.3f} (se {se2:.3f})"
            + ("; its 95% interval changes side of 0" if flips else "")
        )
    if "abs_error_sum" in r:
        a, b, n = r["abs_error_sum"]
        parts.append(f"mean error in this department {a / n:.3f} -> {b / n:.3f} points")
    return "; ".join(parts)


def mixed_rows(folder: Path) -> list[dict]:
    """Return one row per variance component of every model of check A."""
    rows = []
    for path in sorted(folder.glob("*.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        wrong = r["gap"] > LIMIT
        tool = f"mgcv gam REML, {r['family']}" + (", map term" if r["form"] == "spatial" else "")
        for name, a, b in zip(r["names"], r["sd_published"], r["sd_best"], strict=True):
            note = consequence(r) if wrong else ""
            if not wrong and sds_differ(a, b):
                note = "criterion flat here: another SD scores the same"
            printed = r["gap_to_printed"]
            if printed is not None and printed > 1e-4:  # noqa: PLR2004 - the coarsest printed table has 4 decimals
                note = f"rerun differs from the printed estimate by {printed:.2g}. " + note
            rows.append(
                {
                    "fit_id": r["id"],
                    "doc": r["doc"],
                    "script": r["script"],
                    "tool": tool,
                    "criterion_published": round(r["reml"], 4),
                    "criterion_best": round(r["reml"] - max(r["gap"], 0), 4),
                    "component": name,
                    "sd_published": round(a, 4),
                    "sd_checked": round(b, 4),
                    "second_method": SECOND,
                    "verdict": "wrong" if wrong else "ok",
                    "note": note.strip(),
                }
            )
    for path in sorted(folder.glob("*.failed")):
        note = path.read_text(encoding="utf-8")[:150].strip()
        rows.append({"fit_id": path.stem, "verdict": "not_checked", "note": note})
    return rows


def part4_row() -> list[dict]:
    """Return Part 4's published fit, found and corrected in docs/checks/part4-variance."""
    base = {
        "fit_id": "P4-published",
        "doc": "docs/results-part4.md",
        "script": "src/part4_coef.R",
        "tool": "mgcv bam fREML discrete=TRUE, binomial",
        "criterion_published": 2301150.05,
        "criterion_best": 2301124.58,
        "second_method": "part4-variance/fit.R: profile of fREML over fixed SDs",
        "verdict": "corrected",
        "note": "docs/checks/part4-variance; not redone here",
    }
    return [
        base | {"component": "dep", "sd_published": 0.0201, "sd_checked": 0.60},
        base | {"component": "muni", "sd_published": 0.95, "sd_checked": 0.80},
    ]


def open_rows() -> list[dict]:
    """Return the fits that were not checked, with the reason; nothing here was run."""
    sealed = "needs a sealed file; same call as the published Part 4 fit, so its municipal rows may have the same fault"
    p4, bam = "docs/results-part4.md", "mgcv bam fREML discrete=TRUE, binomial"
    rows = [
        (
            "P4-no-addback",
            p4,
            "src/part4_addback.py",
            bam,
            sealed + ": its education (0.39) and urban share (-0.247) look like the faulty fit's (0.40, -0.245)",
        ),
        (
            "P4-extended",
            p4,
            "src/part4_robust.py",
            bam,
            sealed + " (adult schooling is not in the development extract)",
        ),
        ("P4-run-b", p4, "src/part4_robust.py", bam, sealed + " (20 imputed files)"),
        ("P4-sensibilidad", p4, "src/part4_robust.py", bam, sealed),
        (
            "P4-locked",
            p4,
            "src/part4_locked.py",
            bam,
            "the 4 set-aside departments stay closed until Hugo says otherwise",
        ),
        (
            "P4-refits",
            p4,
            "src/part4_final.py",
            bam,
            "the 200 published refits used the faulty call; docs/checks/part4-variance is refitting them now",
        ),
        (
            "P4-boosting",
            p4,
            "src/part4_ml.py",
            "scikit-learn gradient boosting",
            "no optimum is claimed: training stops by rule",
        ),
        (
            "P4-mlp",
            p4,
            "src/part4_ml.py",
            "scikit-learn MLPClassifier, 5 seeds",
            "no optimum is claimed: a network has many; its seed spread is published and part4/mlp_warnings.py read the flags",
        ),
        (
            "PRED-d",
            "docs/results-prediction.md",
            "src/predict_ml.py",
            "scikit-learn gradient boosting",
            "no optimum is claimed: training stops by rule",
        ),
        (
            "STEP9-e",
            "docs/results-prediction.md",
            "src/step9.py",
            "scikit-learn GaussianProcessRegressor",
            "training side is a refit on all 18 departments; the scored side is the 4 set-aside departments",
        ),
        (
            "SPATIAL-sign-shares",
            "docs/results-part2.md",
            "src/spatial_refits.py",
            "mgcv gam REML with a map term",
            "reused, not rerun: docs/checks/replication-2 redid all 200 subsets with laml.py; 20 of 24 shares equal, none "
            "crosses 80%",
        ),
    ]
    keys = ("fit_id", "doc", "script", "tool", "note")
    return [dict(zip(keys, r, strict=True)) | {"verdict": "not_checked"} for r in rows]


def main() -> None:
    """Write fits.csv and print the count of fits by verdict."""
    scratch = Path(sys.argv[1])
    rows = pd.DataFrame(part4_row() + mixed_rows(scratch / "mixed") + open_rows(), columns=COLUMNS)
    more = [pd.read_csv(p) for p in sorted((scratch / "rows").glob("*.csv"))]
    out = pd.concat([rows, *more], ignore_index=True)
    out["script"] = out["script"].str.replace(r" \((.*)\)$", r";\1", regex=True)
    if list(out.columns) != COLUMNS or not out["verdict"].isin(["ok", "wrong", "corrected", "not_checked"]).all():
        raise ValueError("a row has another column or verdict")
    if out.duplicated(["fit_id", "component"]).any() or out.groupby("fit_id")["verdict"].nunique().max() > 1:
        raise ValueError("a fit has a repeated component or two verdicts")
    out.to_csv(HERE / "fits.csv", index=False)
    sys.stdout.write(out.groupby("verdict")["fit_id"].nunique().to_string() + "\n")


if __name__ == "__main__":
    main()
