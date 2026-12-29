"""Gap map of plan step 10: observed vs predicted share of households with an emigrant, model (c)."""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.special import expit, logit

N_ARGS = 4
Z90 = 1.6448536269514722
Z95 = 1.959963984540054
COLUMNS = ["muni_2002", "departamento", "conjunto", "y", "n", "observado", "predicho", "brecha", "brecha_lo",
           "brecha_hi", "marca", "marca_95"]


def load_predictions(dev_csv: str, test_csv: str) -> pd.DataFrame:
    """Model (c) rows of both files with conjunto 'desarrollo' or 'prueba', sorted by muni_2002; refuse overlaps."""
    parts = []
    for path, name in ((dev_csv, "desarrollo"), (test_csv, "prueba")):
        d = pd.read_csv(path)
        d = d[d["modelo"] == "c"].drop(columns=["modelo"])
        d["conjunto"] = name
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    if d["muni_2002"].duplicated().any():
        twice = sorted(d.loc[d["muni_2002"].duplicated(), "muni_2002"].unique().tolist())
        raise ValueError(f"a municipality appears more than once: {twice}")
    if (d["n"] <= 0).any() or d[["y", "n", "pred", "lo", "hi"]].isna().any().any():
        raise ValueError(
            "non-positive counts or missing values: the published predictions leave out the hidden counts, "
            "so run it on the complete ones"
        )
    return d.sort_values("muni_2002").reset_index(drop=True)


def flag(s: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    """'mas' where s > hi, 'menos' where s < lo, otherwise 'ninguno'."""
    return np.where(s > hi, "mas", np.where(s < lo, "menos", "ninguno"))


def gap_table(d: pd.DataFrame) -> pd.DataFrame:
    """Build the COLUMNS table: gap and 90% interval in points, the 90% flag, and the 95% flag from the logit scale."""
    s = d["y"].to_numpy() / d["n"].to_numpy()
    pred, lo, hi = d["pred"].to_numpy(), d["lo"].to_numpy(), d["hi"].to_numpy()
    eta = logit(pred)
    sd = (logit(hi) - logit(lo)) / (2 * Z90)
    lo95 = expit(eta - Z95 * sd)
    hi95 = expit(eta + Z95 * sd)
    t = d[["muni_2002", "departamento", "conjunto", "y", "n"]].copy()
    t["observado"] = 100 * s
    t["predicho"] = 100 * pred
    t["brecha"] = 100 * (s - pred)
    t["brecha_lo"] = 100 * (s - hi)
    t["brecha_hi"] = 100 * (s - lo)
    t["marca"] = flag(s, lo, hi)
    t["marca_95"] = flag(s, lo95, hi95)
    return t[COLUMNS]


def summary(t: pd.DataFrame) -> dict[str, Any]:
    """Count each flag at 90% and 95%, overall and by conjunto, every key present (zeros included)."""
    keys = ["mas", "menos", "ninguno"]

    def counts(x: pd.DataFrame) -> dict[str, Any]:
        return {col: {k: int((x[col] == k).sum()) for k in keys} for col in ("marca", "marca_95")}

    return {"municipios": len(t), "total": counts(t),
            "por_conjunto": {c: counts(t[t["conjunto"] == c]) for c in ("desarrollo", "prueba")}}


def main(argv: list[str]) -> int:
    """CLI: dev_predictions_csv test_predictions_csv out_csv out_json."""
    if len(argv) != N_ARGS:
        raise ValueError("usage: dev_predictions_csv test_predictions_csv out_csv out_json")
    dev_csv, test_csv, out_csv, out_json = argv
    t = gap_table(load_predictions(dev_csv, test_csv))
    t.to_csv(out_csv, index=False)
    Path(out_json).write_text(json.dumps(summary(t), indent=1, allow_nan=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
