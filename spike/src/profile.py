"""Data profiling utilities for bank marketing dataset."""

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

NEVER_CONTACTED_PDAYS = 999

_MONTH_ORDER = ["jan", "feb", "mar", "apr", "may", "jun",
                "jul", "aug", "sep", "oct", "nov", "dec"]


def _month_index(month: str) -> int:
    """Return the 0-based calendar index for a three-letter month abbreviation."""
    return _MONTH_ORDER.index(month)


def _infer_year_series(months: pd.Series) -> list[int]:
    """Build a year list starting at 2008, incrementing when month steps backward."""
    current_year = 2008
    years: list[int] = [current_year]
    prev_idx = _month_index(months.iloc[0])

    for i in range(1, len(months)):
        curr_idx = _month_index(months.iloc[i])
        if curr_idx < prev_idx:
            current_year += 1
        years.append(current_year)
        prev_idx = curr_idx

    return years


def load_raw(path: str | Path) -> pd.DataFrame:
    """Read the semicolon-separated CSV and return a DataFrame."""
    return pd.read_csv(path, sep=";")


def add_period(df: pd.DataFrame) -> pd.DataFrame:
    """Return a new DataFrame with 'year' and 'period' columns added.

    Year starts at 2008 and increments when the month steps backward
    in calendar order. Period is formatted as 'YYYY-MM'.

    Raises ValueError for any unrecognized month value.
    """
    result = df.copy()

    valid_months = set(_MONTH_ORDER)
    for val in result["month"].unique():
        if val not in valid_months:
            raise ValueError(f"Unknown month value: {val!r}")

    result["year"] = _infer_year_series(result["month"])
    month_num = result["month"].apply(lambda m: _MONTH_ORDER.index(m) + 1)
    result["period"] = (
        result["year"].astype(str).str.zfill(4) + "-" + month_num.astype(str).str.zfill(2)
    )

    return result


def base_rates(df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-period response rates.

    Returns a DataFrame with columns [period, customers, yes, yes_rate],
    one row per period sorted chronologically.
    """
    grouped = df.groupby("period", sort=True)

    customers = grouped.size().rename("customers")
    yes_count = (df["y"] == "yes").groupby(df["period"]).sum().rename("yes")

    result = pd.concat([customers, yes_count], axis=1).reset_index()
    result["yes_rate"] = result["yes"].astype(float) / result["customers"]

    return result[["period", "customers", "yes", "yes_rate"]]


def _count_unknowns(df: pd.DataFrame) -> dict[str, int]:
    """Count 'unknown' values in every text column that has any."""
    text_cols = df.select_dtypes(exclude="number").columns.tolist()
    counts: dict[str, int] = {}

    for col in text_cols:
        count = int((df[col] == "unknown").sum())
        if count > 0:
            counts[col] = count

    return counts


def _ensure_native(value: Any) -> Any:
    """Convert a value to a JSON-serializable Python native type."""
    if hasattr(value, "item"):
        return value.item()  # numpy scalar -> Python native
    return value


def profile_report(df: pd.DataFrame) -> dict[str, Any]:
    """Build a JSON-serializable profile report from the periodized data."""
    total_rows = len(df)

    years_series = df["year"].astype(str).value_counts().sort_index()
    years_dict: dict[str, int] = {str(k): int(v) for k, v in years_series.items()}

    yes_rate = float((df["y"] == "yes").mean())
    pdays_share = float((df["pdays"] == NEVER_CONTACTED_PDAYS).mean())

    unknown_counts = _count_unknowns(df)

    rates = base_rates(df)
    base_rates_list = [
        {k: _ensure_native(v) for k, v in row.items()}
        for row in rates.to_dict("records")
    ]

    return {
        "rows": total_rows,
        "years": years_dict,
        "yes_rate": yes_rate,
        "leakage_columns": ["duration"],
        "pdays_never_contacted_share": pdays_share,
        "unknown_counts": unknown_counts,
        "base_rates": base_rates_list,
    }


def _main() -> None:
    """CLI entry point."""
    csv_path = sys.argv[1]
    output_path = sys.argv[2]

    raw = load_raw(csv_path)
    periodized = add_period(raw)
    report = profile_report(periodized)

    with open(output_path, "w") as f:
        json.dump(report, f, indent=2)

    print(f"wrote {output_path}: {report['rows']} rows, yes rate {report['yes_rate']:.3f}")


if __name__ == "__main__":
    _main()
