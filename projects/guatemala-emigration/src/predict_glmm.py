"""Prediction model (c): the primary multilevel model with its spatial term, fitted in R (amendment 3 item 6)."""

import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from src.fits import finite
from src.predict_base import INPUTS, interval, standardise
from src.rlog import run_rscript


def model_c(tr: pd.DataFrame, te: pd.DataFrame, r_script: Path, neighbours: Path) -> pd.DataFrame:
    """Predict (c): primary multilevel model with spatial term (R), fixed part only; interval variance from R."""
    xtr, xte = standardise(tr, te, INPUTS)
    a = tr[["muni_2002", "departamento", "y", "n"]].join(pd.DataFrame(xtr, columns=INPUTS))
    b = te[["muni_2002", "departamento", "y", "n"]].join(pd.DataFrame(xte, columns=INPUTS))
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        a.to_csv(t / "tr.csv", index=False)
        b.to_csv(t / "te.csv", index=False)
        run_rscript(["Rscript", str(r_script), str(t / "tr.csv"), str(t / "te.csv"), str(neighbours),
                     str(t / "o.csv"), ",".join(INPUTS)])
        o = pd.read_csv(t / "o.csv")
    finite(o[["eta", "var"]].to_numpy(), len(te), "model c predictions")
    return interval(o["eta"].to_numpy(), np.sqrt(o["var"].to_numpy()))
