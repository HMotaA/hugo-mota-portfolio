"""Two calculations that many checks share: Holm's adjustment and the delete-one-department jackknife.

A check written as a second, independent program keeps its own copy on purpose.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

Array = np.ndarray[Any, np.dtype[np.float64]]


def holm(p: Any) -> Any:  # noqa: ANN401 - an array gives an array, a Series gives a Series
    """Return Holm-adjusted p-values in input order, one family per row; a Series keeps its index and name."""
    x = np.asarray(p, dtype=float)
    if np.isnan(x).any():
        raise ValueError("Holm's adjustment: a p-value is missing")
    order = np.argsort(x, axis=-1)
    steps = np.take_along_axis(x, order, axis=-1) * np.arange(x.shape[-1], 0, -1)
    out = np.empty_like(x)
    np.put_along_axis(out, order, np.minimum(np.maximum.accumulate(steps, axis=-1), 1.0), axis=-1)
    return pd.Series(out, index=p.index, name=p.name) if isinstance(p, pd.Series) else out


@dataclass(frozen=True)
class Jackknife:
    """Estimates on every department with their error; 95% interval and p-value from Student's t."""

    full: Any
    se: Any
    df: int

    @property
    def half(self) -> Any:  # noqa: ANN401 - a number or an array, as the estimates came
        """Return half the width of the 95% interval."""
        return stats.t.ppf(0.975, self.df) * self.se

    @property
    def low(self) -> Any:  # noqa: ANN401
        """Return the lower end."""
        return self.full - self.half

    @property
    def high(self) -> Any:  # noqa: ANN401
        """Return the upper end."""
        return self.full + self.half

    @property
    def p(self) -> Any:  # noqa: ANN401
        """Return the two-sided p-value of no association."""
        return 2 * stats.t.sf(np.abs(self.full / self.se), self.df)


def jackknife(full: float | Array, rest: Array) -> Jackknife:
    """Return the delete-one-department jackknife around the full estimate; `rest` has one row per department."""
    k = len(rest)
    return Jackknife(full, np.sqrt((k - 1) / k * ((rest - full) ** 2).sum(axis=0)), k - 1)
