"""Cell statistics for the simulator's decision A.

R (open rate): probability a message is opened, grouped by channel and timing per type.
B (call-back rate): probability a message is accepted when not opened, grouped by channel
per type.  S (accept rate): probability a message is accepted when opened, grouped by the
full offer cell per type and shrunk toward a coarser cell.

Every message counts for each persona type in proportion to the customer's membership
probability, so a cell's evidence is its membership-weighted count n_w.
"""

import numpy as np
import pandas as pd

OPEN_KEYS = ["channel", "timing"]
CALLBACK_KEYS = ["channel"]
ACCEPT_KEYS = ["channel", "timing", "clarity", "lock_in_months", "rate_pct"]
COARSE_KEYS = ["clarity", "lock_in_months", "rate_pct"]
SHRINK_M = 50.0
FLAT_PRIOR = 1.0


def message_weights(history: pd.DataFrame, memberships: pd.DataFrame) -> np.ndarray:
    """Return a (messages x types) array of membership weights per message.

    Row i is the membership row of message i's customer, looked up by customer_id.
    """
    table = memberships.set_index("customer_id")
    missing = ~history["customer_id"].isin(table.index)
    if missing.any():
        raise ValueError("messages reference customers not present in memberships")
    return table.loc[history["customer_id"]].to_numpy(dtype=float)


def weighted_cells(
    history: pd.DataFrame,
    W: np.ndarray,
    keys: list[str],
    outcome: str,
    mask: np.ndarray,
) -> pd.DataFrame:
    """Aggregate membership-weighted counts into cells defined by keys.

    Only rows where mask is True are included.  Returns a DataFrame with columns
    type, each key, n_w (weighted count), and yes_w (weighted positive-outcome count).
    """
    rows = history.loc[mask, keys].reset_index(drop=True)
    w = W[mask]
    y = history.loc[mask, outcome].to_numpy(dtype=bool)
    parts = []
    for t in range(W.shape[1]):
        frame = rows.assign(n_w=w[:, t], yes_w=w[:, t] * y)
        g = frame.groupby(keys, sort=True)[["n_w", "yes_w"]].sum().reset_index()
        g.insert(0, "type", t)
        parts.append(g)
    return pd.concat(parts, ignore_index=True)


def beta_posterior(
    cells: pd.DataFrame,
    prior_a: float | np.ndarray,
    prior_b: float | np.ndarray,
) -> pd.DataFrame:
    """Return a copy of cells with alpha, beta and mean (posterior) columns added.

    prior_a / prior_b may be scalars or per-type arrays (length == number of types).
    """
    out = cells.copy()
    if isinstance(prior_a, np.ndarray):
        pa = pd.Series(prior_a, index=out.index)
    else:
        pa = prior_a
    if isinstance(prior_b, np.ndarray):
        pb = pd.Series(prior_b, index=out.index)
    else:
        pb = prior_b
    out["alpha"] = pa + out["yes_w"]
    out["beta"] = pb + (out["n_w"] - out["yes_w"])
    out["mean"] = out["alpha"] / (out["alpha"] + out["beta"])
    return out


def open_cells(history: pd.DataFrame, W: np.ndarray) -> pd.DataFrame:
    """Open-rate cells (R): all messages, grouped by OPEN_KEYS."""
    cells = weighted_cells(history, W, OPEN_KEYS, "opened", np.ones(len(history), bool))
    return beta_posterior(cells, FLAT_PRIOR, FLAT_PRIOR)


def callback_cells(history: pd.DataFrame, W: np.ndarray) -> pd.DataFrame:
    """Call-back cells (B): unopened messages only, grouped by CALLBACK_KEYS."""
    mask = ~history["opened"].to_numpy(dtype=bool)
    cells = weighted_cells(history, W, CALLBACK_KEYS, "accepted", mask)
    return beta_posterior(cells, FLAT_PRIOR, FLAT_PRIOR)


def accept_cells(
    history: pd.DataFrame, W: np.ndarray, m: float = SHRINK_M
) -> pd.DataFrame:
    """Accept cells (S): opened messages, shrunk toward a coarser cell rate.

    The coarse cell pools across channel and timing (COARSE_KEYS + type), giving a
    rate toward which each fine cell is shrunk with strength m.
    """
    mask = history["opened"].to_numpy(dtype=bool)
    cells = weighted_cells(history, W, ACCEPT_KEYS, "accepted", mask)

    coarse_rows = history.loc[mask, COARSE_KEYS].reset_index(drop=True)
    w = W[mask]
    y = history.loc[mask, "accepted"].to_numpy(dtype=bool)

    coarse_parts = []
    for t in range(W.shape[1]):
        f = coarse_rows.assign(yes_w=w[:, t] * y, n_w=w[:, t])
        g = f.groupby(COARSE_KEYS, sort=True)[["n_w", "yes_w"]].sum().reset_index()
        g.insert(0, "type", t)
        coarse_parts.append(g)
    coarse = pd.concat(coarse_parts, ignore_index=True)
    coarse["coarse_rate"] = coarse["yes_w"] / coarse["n_w"]

    cells = cells.merge(coarse[["type"] + COARSE_KEYS + ["coarse_rate"]],
                        on=["type"] + COARSE_KEYS, how="left")

    cells["alpha"] = m * cells["coarse_rate"] + cells["yes_w"]
    cells["beta"] = m * (1 - cells["coarse_rate"]) + (cells["n_w"] - cells["yes_w"])
    cells["mean"] = cells["alpha"] / (cells["alpha"] + cells["beta"])

    return cells[["type", "channel", "timing", "clarity", "lock_in_months",
                  "rate_pct", "n_w", "yes_w", "coarse_rate", "alpha", "beta", "mean"]]


def cell_tables(
    history: pd.DataFrame, memberships: pd.DataFrame, m: float = SHRINK_M
) -> dict[str, pd.DataFrame]:
    """Build all three cell tables from history and memberships."""
    W = message_weights(history, memberships)
    return {
        "open": open_cells(history, W),
        "callback": callback_cells(history, W),
        "accept": accept_cells(history, W, m=m),
    }
