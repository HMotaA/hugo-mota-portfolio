"""Check E of RULE.md, clarification 2: Part 4's side runs and its 200 refits, by the exact second method of part4.py.

Usage, from the project root: .venv/bin/python docs/checks/fit-audit/side_runs.py <step> <scratch> [runs]
Steps: new (the refitted side runs: sin sens ext b_00 to b_19), old (the published `bam` call on the same cells),
refits (the first resamples of the 200, by number), rows. Development cells only; SDs and coefficients are kept.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402, S603

import json
import os
import shutil
import subprocess
import tempfile

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[_name] = "1"  # before numpy is loaded, or it takes every core

sys.path[:0] = [".", "docs/checks/fit-audit"]
import numpy as np
import pandas as pd
import part4
from families import row

from src.part4_data import CORE, EXTENDED
from src.part4_final import draw
from src.predict_base import INPUTS

CELLS = Path.home() / "gtm-work" / "tmp-robust"
DEPARTMENTS = 18
FAR = (0.05, 1.2)  # the department SD nearly lost
DOC = "docs/checks/part4-robustness/README.md"
RUNS = {"sin": "without the add-back", "sens": "without unlisted households", "ext": "extended model"}
SOURCE = {"sin": "src/part4_addback.py", "sens": "src/part4_robust.py", "ext": "src/part4_robust.py"}
OLD = {"sin": "P4-no-addback", "sens": "P4-sensibilidad", "ext": "P4-extended"}


def cells(run: str) -> pd.DataFrame:
    """Return the cells of one side run, or of one resample of departments (r_000 ...), with the municipal inputs."""
    main = pd.read_csv(part4.TRAIN, dtype={"size_b": str, "kids_b": str})
    if run.startswith("r_"):
        codes = sorted(main["dep"].unique())
        parts = []
        for j, at in enumerate(draw(int(run[2:]), DEPARTMENTS)):  # a department drawn twice enters as two
            x = main[main["dep"] == codes[at]]
            parts.append(x.assign(dep=j, muni_2002=x["muni_2002"] * 100 + j))
        return pd.concat(parts, ignore_index=True)
    d = pd.read_parquet(CELLS / f"{run}.parquet")
    towns = main[["muni_2002", *INPUTS]].drop_duplicates()
    out = d.merge(towns, on="muni_2002", how="left", validate="many_to_one")
    if d["dep"].nunique() != DEPARTMENTS or not set(d["dep"]) <= set(main["dep"]) or out[INPUTS].isna().any(axis=None):
        raise ValueError("not exactly the development cells")
    return out


def build(d: pd.DataFrame, folder: Path) -> part4.Part4:
    """Return part4.py's model of these cells."""
    names, codes = [], []
    for k in EXTENDED if "school" in d.columns else CORE:
        lv = sorted(d[k].unique())
        at = d[k].map({v: i for i, v in enumerate(lv)}).to_numpy()
        codes.append(np.where(at > 0, len(names) + at - 1, -1))
        names += [f"{k}{v}" for v in lv[1:]]
    m = d.groupby("muni_2002")[["dep", *INPUTS]].first()
    np.savez(
        folder / "cells.npz",
        codes=np.column_stack(codes).astype(np.int16),
        muni=d["muni_2002"].map({v: i for i, v in enumerate(m.index)}).to_numpy().astype(np.int32),
        py=d["py"].to_numpy(float),
        ev=d["ev"].to_numpy(float),
        dep=m["dep"].to_numpy(),
        x=m[INPUTS].to_numpy(float),
        names=np.array(names),
    )
    return part4.Part4(folder)


def published(d: pd.DataFrame, folder: Path) -> dict:
    """Run the published `bam` call on these cells; return its SDs, criterion and coefficients."""
    d.to_csv(folder / "d.csv", index=False)
    extra = ["school"] if "school" in d.columns else []
    cmd = ["Rscript", "docs/checks/fit-audit/part4_published.R", str(folder / "d.csv"), str(folder / "o.csv"), "0"]
    subprocess.run([*cmd, "none", *extra], check=True, capture_output=True)
    t = pd.read_csv(folder / "o.csv").set_index("what")["value"].astype(float)
    b = t[t.index.str.startswith("b:")]
    return {
        "sds": [float(t["sd:dep"]), float(t["sd:muni"])],
        "freml": float(t["freml"]),
        "converged": float(t["converged"]),
        "names": [n[2:] for n in b.index],
        "coef": b.tolist(),
    }


def judge(m: part4.Part4, shown: dict, starts: list[tuple[float, float]]) -> dict:
    """Return the exact criterion at the published SDs and at the best ones, with both sets of coefficients."""
    names = ["(Intercept)", *m.names, *INPUTS]
    if shown["names"] != names:
        raise ValueError("coefficients in another order")
    sd = np.array(shown["sds"])
    old = m.at(np.log(np.maximum(sd, 1e-3)))
    old_b = m.table(old["chol"])[0]
    top, at, each = m.best([np.log(np.maximum(sd, 1e-3)), *(np.log(np.array(s)) for s in starts)])
    new_b, new_se = m.table(m.at(at)["chol"])
    if old["crit"] > top:
        top, at = old["crit"], np.log(sd)
    return {
        "sd_published": sd.tolist(),
        "sd_best": np.exp(at).tolist(),
        "crit": [old["crit"], top],
        "starts": each,
        "names": names,
        "published": shown["coef"],
        "exact_at_published": old_b.tolist(),
        "best": [new_b.tolist(), new_se.tolist()],
    }


def one(kind: str, run: str, folder: Path) -> str:
    """Do one run unless its file exists."""
    path = folder / f"{kind}_{run}.json"
    if path.exists():
        return f"{path.stem} kept"
    d = cells(run)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        if kind == "new":
            f = json.loads((CELLS / f"fit_{run}.json").read_text(encoding="utf-8"))
            shown = {"sds": f["best"]["sds"], "names": f["names"], "coef": f["best"]["coef"]}
            starts = [FAR]
        else:
            shown, starts = published(d, Path(tmp)), [(0.6, 0.8)]
        out = judge(build(d, Path(tmp)), shown, starts)
        out |= {k: v for k, v in shown.items() if k in {"freml", "converged"}}
    path.with_suffix(".part").write_text(json.dumps(out) + "\n", encoding="utf-8")
    shutil.move(path.with_suffix(".part"), path)
    gap = out["crit"][1] - out["crit"][0]
    return f"{path.stem} gap {gap:.4f} {np.round(out['sd_published'], 4)} -> {np.round(out['sd_best'], 4)}"


def text(r: dict) -> str:
    """Say what the best fit changes in the coefficients."""
    old, new = np.array(r["published"]), np.array(r["best"][0])
    at = [r["names"].index(n) for n in INPUTS]
    who = r["names"][int(np.abs(new - old).argmax())]
    parts = [f"{r['names'][i]} {old[i]:.3f} -> {new[i]:.3f}" for i in at if abs(new[i] - old[i]) > 0.02]  # noqa: PLR2004
    return f"largest change of a coefficient {np.abs(new - old).max():.4f} ({who})" + "".join(f"; {p}" for p in parts)


def two(base: dict, r: dict) -> list[dict]:
    """Return the department and municipality rows of one fit."""
    return [
        base
        | {
            "component": c,
            "sd_published": round(a, 4),
            "sd_checked": round(b, 4),
            "criterion_published": round(-r["crit"][0], 3),
            "criterion_best": round(-r["crit"][1], 3),
        }
        for c, a, b in zip(("dep", "muni"), r["sd_published"], r["sd_best"], strict=True)
    ]


def family(got: dict[str, dict]) -> tuple[dict, int, str]:
    """Return the worst refit of a family, how many are over the limit, and the SDs' ranges."""
    gaps = {k: r["crit"][1] - r["crit"][0] for k, r in got.items()}
    dep = np.array([[r["sd_published"][0], r["sd_best"][0]] for r in got.values()])
    span = f"department SD {dep[:, 0].min():.3f} to {dep[:, 0].max():.3f}, best {dep[:, 1].min():.3f} to "
    worst = got[max(gaps, key=lambda k: gaps[k])]
    return worst, sum(g > part4.LIMIT for g in gaps.values()), span + f"{dep[:, 1].max():.3f}"


def rows(folder: Path) -> list[dict]:
    """Return the rows of every run that has a file."""
    got = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*_*.json"))}
    out, bam = [], "mgcv bam fREML discrete=TRUE, binomial"
    mine = "part4.py: exact Laplace REML over all cells, Nelder-Mead from 2 starts"
    own = ("docs/checks/part4-replication/fitter.py", "penalised Newton steps, Laplace REML, Nelder-Mead", mine)
    for run, what in RUNS.items():
        if f"new_{run}" in got:
            r = got[f"new_{run}"]
            ok = r["crit"][1] - r["crit"][0] <= part4.LIMIT
            out += two(row(f"P4R-{run}", DOC, *own, ok, f"{what}; two programs; {text(r)}"), r)
        if f"old_{run}" in got:
            r = got[f"old_{run}"]
            ok = r["crit"][1] - r["crit"][0] <= part4.LIMIT
            note = f"{what}: the published call repeated on the rebuilt development cells; {text(r)}"
            base = row(OLD[run], "docs/results-part4.md", SOURCE[run], bam, mine, ok, note)
            if not ok:
                after = f"; published original superseded on the page 2026-12-26 by {DOC} (P4R-{run})"
                base |= {"verdict": "corrected", "note": note + after}
            out += two(base, r)
    new = {k: r for k, r in got.items() if k.startswith("new_b_")}
    if len(new) == 20:  # noqa: PLR2004 - imputations
        worst, over, span = family(new)
        note = f"columns: the worst of 20 imputations; {over} over the limit; {span}; {text(worst)}"
        out += two(row("P4R-b", DOC, *own, not over, note), worst)
    fits = {k: r for k, r in got.items() if k.startswith("old_r_")}
    if fits:
        worst, over, span = family(fits)
        note = (
            f"columns: the worst of the first {len(fits)} of 200 resamples; {over} over the limit; {span}; page "
            "corrected 2026-12-26: docs/checks/part4-variance/README.md, Intervals of the rates (all 200 refitted)"
        )
        base = row("P4-refits", "docs/results-part4.md", "src/part4_final.py", bam, mine, not over, note)
        out += two(base | ({"verdict": "corrected"} if over else {}), worst)
    draws = {k: r for k, r in got.items() if k.startswith("old_b_")}
    if draws:
        worst, over, span = family(draws)
        note = (
            "the published originals are superseded on the page by P4R-b; their draws are in a sealed file and their "
            f"SDs were never seen. This row is the same call on {len(draws)} of the 20 new draws, the worst shown; "
            f"{over} over the limit; {span}"
        )
        tool = f"{bam}, on {len(draws)} of 20 new draws"
        out += two(row("P4-run-b", "docs/results-part4.md", "src/part4_robust.py", tool, mine, not over, note), worst)
    return out


def main(argv: list[str]) -> None:
    """Run one step."""
    folder = Path(argv[1]) / "side"
    folder.mkdir(exist_ok=True)
    if argv[0] == "rows":
        t = pd.DataFrame(rows(folder))
        t.to_csv(Path(argv[1]) / "rows" / "side.csv", index=False)
        sys.stdout.write(t[["fit_id", "component", "verdict", "sd_published", "sd_checked", "note"]].to_string() + "\n")
        return
    for run in argv[2:]:
        kind = "old" if argv[0] == "refits" else argv[0]
        sys.stdout.write(one(kind, f"r_{int(run):03d}" if argv[0] == "refits" else run, folder) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main(sys.argv[1:])
