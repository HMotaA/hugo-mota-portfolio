# Brief B-010a: data contract, validation and exact duplicates (data audit, phase A)

## Goal
Create `spike/src/clean.py`. The tests in `spike/tests/test_clean.py` must pass (`test_audit_b.py` and
`test_audit_c.py` come later). Do not edit tests.

## Files to read (only these)
- `spike/tests/test_clean.py`
- **Do not open other files.** You need: `load_raw(path)` and `add_period(df)` from
  `spike/src/profile.py`, and `label_campaign_type(df)` from `spike/src/clustering.py`.

## Constants (copy exactly)
```python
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
INTEGER_RANGES = {"age": (17, 100), "duration": (0, 6000), "campaign": (1, 100), "pdays": (0, 999),
                  "previous": (0, 50)}
FLOAT_COLUMNS = ["emp.var.rate", "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed"]
UNITS = {"age": "years", "duration": "seconds", "campaign": "contacts", "pdays": "days (999 = never)",
         "previous": "contacts", "emp.var.rate": "% quarterly", "cons.price.idx": "index, monthly",
         "cons.conf.idx": "index, monthly", "euribor3m": "% daily", "nr.employed": "thousands, quarterly"}
EXPECTED_COLUMNS = ["age", "job", "marital", "education", "default", "housing", "loan", "contact", "month",
                    "day_of_week", "duration", "campaign", "pdays", "previous", "poutcome", "emp.var.rate",
                    "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed", "y"]
```

## Functions (exact signatures)
```python
def validate(raw: pd.DataFrame) -> list[str]
    # Returns a list of problem messages ([] = valid). Checks, in this order:
    # 1. list(raw.columns) != EXPECTED_COLUMNS -> append a message containing "columns"; RETURN immediately
    # 2. total missing cells > 0 -> message containing "missing"
    # 3. each TEXT_COLUMNS column: values not in its list -> message starting with the column name
    # 4. each INTEGER_RANGES column: not an integer dtype -> message with the column name;
    #    else values outside (lo, hi) inclusive -> message starting with the column name
    # 5. each FLOAT_COLUMNS column: not a float dtype -> message with the column name
    # 6. pdays must be 999 or 0..30                              -> message starting with "pdays"
    # 7. (previous == 0) must equal (poutcome == "nonexistent")  -> message starting with "previous"
    # 8. pdays != 999 together with previous == 0 is not allowed -> any message
    # 9. documented label rule: duration == 0 must mean y == "no" -> message containing "duration"

def file_sha256(path: str | Path) -> str
    # hashlib.sha256 of the file bytes, hexdigest

def drop_exact_duplicates(df: pd.DataFrame, columns: list[str] = EXPECTED_COLUMNS) -> tuple[pd.DataFrame, list[int]]
    # dup = df.duplicated(subset=columns, keep="first"); return (df[~dup].copy(), [int(i) for i in df.index[dup]])
    # (the index is kept: it is the customer id)

def prepared_data(csv_path: str | Path) -> pd.DataFrame
    # raw = load_raw(csv_path); problems = validate(raw)
    # if problems: raise ValueError("data failed validation: " + "; ".join(problems))
    # periodized = add_period(raw)          # the year comes from row ORDER: rebuild it BEFORE dropping rows
    # clean, _ = drop_exact_duplicates(periodized)
    # return label_campaign_type(clean)
```

## Known pitfalls
- pandas 3: text columns are a string dtype; compare values with `set(raw[col].astype(str))`.
- Use `pd.api.types.is_integer_dtype` / `is_float_dtype` for the type checks.
- `drop_exact_duplicates` compares only the 21 original columns, not `year` or `period`.
- Run tests from the repo root.

## Rules
- Only create `spike/src/clean.py`. pandas, numpy and the standard library only. Type hints, one-line
  docstrings.
- Run `.venv/bin/python -m pytest spike/tests -q --ignore=spike/tests/test_audit_b.py --ignore=spike/tests/test_audit_c.py`
  and `.venv/bin/ruff check spike`, and fix until both pass.
