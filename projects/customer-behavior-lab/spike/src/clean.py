"""Data contract, validation, exact-duplicate removal, and prepared-data pipeline."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

from spike.src.clustering import label_campaign_type
from spike.src.profile import NEVER_CONTACTED_PDAYS, add_period, load_raw

TEXT_COLUMNS = {
    "job": ["admin.", "blue-collar", "entrepreneur", "housemaid", "management", "retired", "self-employed",
            "services", "student", "technician", "unemployed", "unknown"],
    "marital": ["divorced", "married", "single", "unknown"],
    "education": ["basic.4y", "basic.6y", "basic.9y", "high.school", "illiterate", "professional.course",
                  "university.degree", "unknown"],
    "default": ["no", "yes", "unknown"],
    "housing": ["no", "yes", "unknown"],
    "loan": ["no", "yes", "unknown"],
    "contact": ["cellular", "telephone"],
    "month": ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"],
    "day_of_week": ["mon", "tue", "wed", "thu", "fri"],
    "poutcome": ["failure", "nonexistent", "success"],
    "y": ["no", "yes"],
}

INTEGER_RANGES = {"age": (17, 100), "duration": (0, 6000), "campaign": (1, 100), "pdays": (0, NEVER_CONTACTED_PDAYS),
                  "previous": (0, 50)}

FLOAT_COLUMNS = ["emp.var.rate", "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed"]

UNITS = {"age": "years", "duration": "seconds", "campaign": "contacts", "pdays": "days (999 = never)",
         "previous": "contacts", "emp.var.rate": "% quarterly", "cons.price.idx": "index, monthly",
         "cons.conf.idx": "index, monthly", "euribor3m": "% daily", "nr.employed": "thousands, quarterly"}

EXPECTED_COLUMNS = ["age", "job", "marital", "education", "default", "housing", "loan", "contact", "month",
                    "day_of_week", "duration", "campaign", "pdays", "previous", "poutcome", "emp.var.rate",
                    "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed", "y"]


def validate(raw: pd.DataFrame) -> list[str]:
    """Return a list of problem messages; empty when the frame is valid."""
    problems: list[str] = []

    # 1. Column contract
    if list(raw.columns) != EXPECTED_COLUMNS:
        problems.append("columns do not match expected schema")
        return problems

    # 2. Missing cells
    total_missing = raw.isna().sum().sum()
    if total_missing > 0:
        problems.append(f"missing values detected ({total_missing} cells)")

    # 3. Text columns: unexpected categorical values
    for col, allowed in TEXT_COLUMNS.items():
        actual = set(raw[col].astype(str))
        extras = actual - set(allowed)
        if extras:
            problems.append(f"{col}: unexpected values {sorted(extras)}")

    # 4. Integer columns: dtype and range
    for col, (lo, hi) in INTEGER_RANGES.items():
        if not pd.api.types.is_integer_dtype(raw[col]):
            problems.append(f"{col}: expected integer dtype, got {raw[col].dtype}")
        else:
            out = raw[(raw[col] < lo) | (raw[col] > hi)]
            if not out.empty:
                problems.append(f"{col}: {len(out)} values outside ({lo}, {hi})")

    # 5. Float columns: dtype
    for col in FLOAT_COLUMNS:
        if not pd.api.types.is_float_dtype(raw[col]):
            problems.append(f"{col}: expected float dtype, got {raw[col].dtype}")

    # 6. pdays business rule: must be 999 or 0..30
    bad_pdays = raw[(~raw["pdays"].between(0, 30)) & (raw["pdays"] != NEVER_CONTACTED_PDAYS)]
    if not bad_pdays.empty:
        problems.append(f"pdays: {len(bad_pdays)} rows have pdays not in [0..30] or 999")

    # 7. previous == 0 must equal poutcome == "nonexistent"
    mismatch = (raw["previous"] == 0) != (raw["poutcome"] == "nonexistent")
    if mismatch.any():
        problems.append(f"previous: {mismatch.sum()} rows where previous==0 != poutcome=='nonexistent'")

    # 8. pdays != 999 together with previous == 0 is not allowed
    bad_combo = (raw["pdays"] != NEVER_CONTACTED_PDAYS) & (raw["previous"] == 0)
    if bad_combo.any():
        problems.append(f"pdays != {NEVER_CONTACTED_PDAYS} with previous == 0 on {bad_combo.sum()} rows")

    # 9. duration == 0 must mean y == "no"
    dur_zero_y_yes = (raw["duration"] == 0) & (raw["y"] == "yes")
    if dur_zero_y_yes.any():
        problems.append(f"duration: {dur_zero_y_yes.sum()} rows with duration==0 but y=='yes'")

    return problems


def file_sha256(path: str | Path) -> str:
    """Return the SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def drop_exact_duplicates(
    df: pd.DataFrame, columns: list[str] = EXPECTED_COLUMNS,
) -> tuple[pd.DataFrame, list[int]]:
    """Drop exact-duplicate rows (by *columns*), keeping original index positions."""
    dup = df.duplicated(subset=columns, keep="first")
    return (df[~dup].copy(), [int(i) for i in df.index[dup]])


def prepared_data(csv_path: str | Path) -> pd.DataFrame:
    """Load, validate, add period labels, deduplicate, and label campaign type."""
    raw = load_raw(csv_path)
    problems = validate(raw)
    if problems:
        raise ValueError("data failed validation: " + "; ".join(problems))

    periodized = add_period(raw)
    clean, _ = drop_exact_duplicates(periodized)
    return label_campaign_type(clean)
