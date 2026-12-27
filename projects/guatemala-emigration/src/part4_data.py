"""Part 4 model frame (design-part4 §2): person-year cells joined to the 12 municipal 2002 inputs."""

from typing import Any

import pandas as pd

from src.predict_base import EARLIER, INPUTS
from src.themes import build_indices

CORE = ["sex", "age_b", "t", "area", "ident", "size_b", "kids_b"]
EXTENDED = [*CORE, "school"]
GEO = ["dist_capital_km", "dist_frontera_mx_km"]


def municipal_inputs(data: pd.DataFrame, geo: pd.DataFrame, config: dict[str, Any], dev: pd.Series) -> pd.DataFrame:
    """Return muni_2002 and the 12 INPUTS for every row of `data`, z-scored with the development rows' mean and SD.

    The PC1 themes are fitted once on the development rows (`dev`, a boolean Series on `data`'s index); the shares,
    distances and the 1992-2002 rate are taken as they are; then every input is standardised (ddof 0) with the
    development rows only.
    """
    idx, _ = build_indices(data, config, dev)
    x = idx.merge(geo[["muni_2002", *GEO]], on="muni_2002", how="left", validate="one_to_one")
    x[EARLIER] = data[EARLIER].to_numpy()
    mask = dev.to_numpy()
    mu, sd = x.loc[mask, INPUTS].mean(), x.loc[mask, INPUTS].std(ddof=0)
    x[INPUTS] = (x[INPUTS] - mu) / sd
    return x[["muni_2002", *INPUTS]]


def collapse(cells: pd.DataFrame, keys: list[str], drop_unlisted: bool) -> pd.DataFrame:
    """Sum py and ev by dep, muni_2002 and `keys` (rows sorted by them); optionally drop unlisted households first."""
    c = cells[cells["unlisted"] == 0] if drop_unlisted else cells
    by = ["dep", "muni_2002", *keys]
    return c.groupby(by, as_index=False, observed=True)[["py", "ev"]].sum().sort_values(by, ignore_index=True)


def frame(cells: pd.DataFrame, inputs: pd.DataFrame, keys: list[str], drop_unlisted: bool) -> pd.DataFrame:
    """Collapsed cells with the municipal inputs; every municipality of the cells must have inputs."""
    c = collapse(cells, keys, drop_unlisted)
    out = c.merge(inputs, on="muni_2002", how="left", validate="many_to_one")
    if out[INPUTS].isna().any().any():
        missing = sorted(out.loc[out[INPUTS].isna().any(axis=1), "muni_2002"].unique().tolist())
        raise ValueError(f"municipality without 2002 inputs: {missing}")
    return out
