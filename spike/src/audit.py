"""Audit statistics — Wilson intervals, informative unknowns, rare levels, PSI."""

import numpy as np
import pandas as pd
from scipy import stats

TEXT_FEATURES = ["job", "marital", "education", "default", "housing", "loan", "contact", "poutcome"]
NUMERIC_FEATURES = ["age", "previous"]
NEAR_DUPLICATE_EXCLUDE = [
    "duration", "campaign", "month", "day_of_week", "emp.var.rate", "cons.price.idx",
    "cons.conf.idx", "euribor3m", "nr.employed", "y", "year", "period", "campaign_type"
]
MIN_POSITIVES = 30
RARE_LEVEL_ROWS = 30


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson 95% CI for k successes out of n; returns (nan, nan) when n == 0."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    centre = (p + z2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denom
    return (float(centre - half), float(centre + half))


def unknown_tests(dev: pd.DataFrame) -> dict:
    """Return per-column stats for 'unknown' values with Holm-corrected p-values."""
    rows = []
    for col in TEXT_FEATURES:
        if "unknown" not in dev[col].values:
            continue
        unknown = dev[col] == "unknown"
        yes = dev["y"] == "yes"
        k1, n1 = int((yes & unknown).sum()), int(unknown.sum())
        k0, n0 = int((yes & ~unknown).sum()), int((~unknown).sum())
        enough = k1 >= MIN_POSITIVES and k0 >= MIN_POSITIVES
        p = stats.chi2_contingency([[k1, n1 - k1], [k0, n0 - k0]])[1] if enough else float("nan")
        rows.append({
            "column": col,
            "n_unknown": n1,
            "yes_rate_unknown": k1 / n1 if n1 else float("nan"),
            "ci_unknown": wilson(k1, n1),
            "yes_rate_known": k0 / n0 if n0 else float("nan"),
            "ci_known": wilson(k0, n0),
            "enough_positives": enough,
            "p": p,
        })

    # Holm-Bonferroni correction over rows with enough positives only
    enough_rows = [r for r in rows if r["enough_positives"]]
    m = len(enough_rows)

    for row in rows:
        if not row["enough_positives"]:
            row["p_holm"] = float("nan")

    if m > 0:
        sorted_rows = sorted(enough_rows, key=lambda r: r["p"])
        adjusted = [min(1.0, (m - i) * r["p"]) for i, r in enumerate(sorted_rows)]
        # Running max enforces non-decreasing order (standard Holm step-up)
        cur = 0.0
        for i, val in enumerate(adjusted):
            cur = max(cur, val)
            sorted_rows[i]["p_holm"] = cur

    for row in rows:
        ph = row["p_holm"] if row["enough_positives"] else float("nan")
        row["informative"] = bool(row["enough_positives"] and ph < 0.05)

    return {"comparisons": m, "results": rows}


def rare_levels(dev: pd.DataFrame, min_rows: int = RARE_LEVEL_ROWS) -> dict:
    """Return levels with fewer than min_rows occurrences per text-feature column."""
    result = {}
    for col in TEXT_FEATURES:
        rare = {lvl: int(c) for lvl, c in dev[col].value_counts().items() if c < min_rows}
        if rare:
            result[col] = rare
    return result


def psi(dev_values, test_values, bins: int = 10) -> float:
    """Population Stability Index between dev and test distributions."""
    if isinstance(dev_values, pd.Series):
        all_levels = sorted(set(list(dev_values.unique()) + list(test_values.unique())))
        dev_shares = [dev_values.value_counts().get(l, 0) / len(dev_values) for l in all_levels]
        test_shares = [test_values.value_counts().get(l, 0) / len(test_values) for l in all_levels]
    else:
        edges = np.unique(np.quantile(dev_values, np.linspace(0, 1, bins + 1)))
        edges[0] = -np.inf
        edges[-1] = np.inf
        dev_binned = pd.Series(pd.cut(dev_values, bins=edges))
        test_binned = pd.Series(pd.cut(test_values, bins=edges))
        categories = list(dev_binned.cat.categories)
        dev_shares = [
            dev_binned.value_counts(sort=False).reindex(categories, fill_value=0).get(c, 0) / len(dev_values)
            for c in categories
        ]
        test_shares = [
            test_binned.value_counts(sort=False).reindex(categories, fill_value=0).get(c, 0) / len(test_values)
            for c in categories
        ]

    d = np.array(dev_shares) + 1e-6
    t = np.array(test_shares) + 1e-6
    return float(np.sum((t - d) * np.log(t / d)))
