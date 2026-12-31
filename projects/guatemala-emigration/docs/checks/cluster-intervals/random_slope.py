"""Run slopes.R for the checks that need it: one row per model, for its first term's random slope.

`src/part2.fit` cannot run it: since 2026-12-26 it stops unless the R script writes one row per term.
"""

import tempfile
from pathlib import Path

import pandas as pd

from src.fits import finite
from src.rlog import run_rscript

SLOPES = Path(__file__).resolve().parent / "slopes.R"


def random_slopes(frame: pd.DataFrame, specs: list[tuple[str, list[str]]]) -> pd.DataFrame:
    """Return the estimate, error and slope SD of the first term of each model, complete or not at all."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        frame.to_csv(t / "d.csv", index=False)
        (t / "s.tsv").write_text("".join(f"{n}\t{','.join(v)}\n" for n, v in specs), encoding="utf-8")
        run_rscript(["Rscript", str(SLOPES), str(t / "d.csv"), str(t / "s.tsv"), str(t / "o.csv")])
        out = pd.read_csv(t / "o.csv")
    finite(out[["estimado", "ee", "sd_pendiente"]].to_numpy(), len(specs), "random slopes")
    if out["termino"].tolist() != [v[0] for _, v in specs]:
        raise RuntimeError("random slopes: the rows are not the models asked for")
    return out
