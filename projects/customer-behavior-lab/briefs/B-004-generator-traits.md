# Brief B-004: generator inputs, seeding and hidden traits

## Goal
Create two files in a new package `spike/src/generator/`:
`__init__.py` (empty), `inputs.py` and `traits.py`. All tests in `spike/tests/` must pass (the new
file is `spike/tests/test_generator_traits.py`). Do not edit the tests.

## Context
- This is the first part of the synthetic behavior generator (spec: `docs/spike/generator-spec.md`,
  sections 3 and 4). It gives each real customer hidden traits made from their real attributes plus
  random noise.
- **All constants come from `sealed/params.json`** (read it; never hard-code numbers that are in it).
  The traits constants are under the key `"traits"`; the global seed is `"global_seed"`, and the
  default noise scale is `"noise_scale"`.
- `load_raw` from `spike/src/profile.py` reads the raw CSV (do not change that file).

## `spike/src/generator/inputs.py`
```python
SEALED_PARAMS = Path(__file__).resolve().parents[3] / "sealed" / "params.json"
ALLOWED_COLUMNS = ["customer_id", "age", "job", "marital", "education", "default", "housing",
                   "loan", "previous", "poutcome", "never_contacted"]
STREAMS = {"traits": 1, "calendar": 2, "history": 3, "responses": 4}
GENERATOR_VERSION = "0.3.0"

def select_inputs(raw: pd.DataFrame) -> pd.DataFrame
    # The ONLY way data enters the generator. Returns a new frame with exactly ALLOWED_COLUMNS:
    #   customer_id = raw.index as int64 (the row position from load_raw; subsets keep their index)
    #   age, previous: copied;  job, marital, education, default, housing, loan, poutcome: as str
    #   never_contacted = (raw["pdays"] == 999) as bool
    # Raise ValueError (message contains "customer_id") if the index has duplicates or is not integer.
    # Never copy any other column (y, duration, campaign, month, contact, economic columns, ...).

def load_params(path: str | Path = SEALED_PARAMS) -> dict      # json.load of the file
def params_sha256(path: str | Path = SEALED_PARAMS) -> str     # hashlib.sha256 of the file BYTES, hexdigest

def customer_rng(customer_id: int, stream: str, global_seed: int) -> np.random.Generator
    # np.random.default_rng(np.random.SeedSequence([global_seed, int(customer_id), STREAMS[stream]]))

def write_meta(out_dir: str | Path, params_path: str | Path, noise_scale: float,
               n_customers: int, global_seed: int) -> dict
    # creates out_dir if needed; writes out_dir/meta.json (indent=2) and returns the dict:
    # {"synthetic": True, "params_sha256": ..., "noise_scale": float, "n_customers": int,
    #  "global_seed": int, "generator_version": GENERATOR_VERSION}

def require_synthetic(out_dir: str | Path) -> dict
    # reads out_dir/meta.json and returns it. Raise ValueError if the file is missing
    # (message contains "meta.json") or if meta["synthetic"] is not True (message contains "synthetic").
```

## `spike/src/generator/traits.py`
```python
TRAIT_COLUMNS = ["customer_id", "income_eur", "pay_calendar", "payday_dom", "buffer_months",
                 "digital", "literacy", "liquidity_need", "trust", "active_hours", "app_logins_month"]

def age_band(age: int) -> str
    # "17-24" (<=24), "25-34", "35-44", "45-54", "55-64", "65-74", "75+" (>=75)

def generate_traits(inputs: pd.DataFrame, params: dict, noise_scale: float | None = None) -> pd.DataFrame
    # inputs = select_inputs output. noise_scale None -> params["noise_scale"].
    # One row per customer, in input order, columns exactly TRAIT_COLUMNS.
    # payday_dom dtype "Int64" (nullable; missing for irregular). digital is bool.
```

**Per customer, draw random numbers in EXACTLY this order** (the judge compares outputs exactly):
```python
seed = params["global_seed"]
r = customer_rng(customer_id, "traits", seed)
z_income  = r.standard_normal()
u_student = r.random()
e_buffer  = r.standard_normal()
u_digital = r.random()
e_lit     = r.standard_normal()
e_liq     = r.standard_normal()
e_trust   = r.standard_normal()
# ... after all traits above are computed:
logins    = r.poisson(rate, size=t["app_logins"]["months"])   # rate depends on digital
c = customer_rng(customer_id, "calendar", seed)
u_irregular = c.random()
d_salary    = int(c.integers(t["salary_payday_min"], t["salary_payday_max"] + 1))
d_transfer  = int(c.integers(t["transfer_payday_min"], t["transfer_payday_max"] + 1))
```
Always draw all of them, even when a customer does not need one (e.g. a retiree still draws
`u_student`). This keeps every customer's numbers aligned.

**Formulas** (`t = params["traits"]`, `ns` = noise scale; `[x]` means 1.0 if x is true, else 0.0):

| Output | Rule |
|---|---|
| `pay_calendar` | job `retired` → "pension"; `student` → "transfer"; `unemployed` → "benefit"; `self-employed` or `entrepreneur` → "irregular"; `services` or `housemaid` → "irregular" if `u_irregular < t["irregular_share_services_housemaid"]`, else "salary"; every other job → "salary" |
| `payday_dom` | salary → `d_salary`; pension → `t["pension_payday"]`; benefit → `t["benefit_payday"]`; transfer → `d_transfer`; irregular → missing |
| `income_eur` | retired: `exp(ln(t["pension_median_eur"]) + t["pension_sigma"] * z_income)` · student: `t["student_min_eur"] + (t["student_max_eur"] - t["student_min_eur"]) * u_student` · unemployed: `t["unemployed_benefit_eur"]` · any other job: `gross = exp(ln(mean) - s*s/2 + s * z_income)` with `mean = t["gross_pay_mean_eur"][job]`, `s = t["gross_pay_sigma"]`; income = `gross * t["net_of_gross"]` |
| `z_inc` (helper) | `ln(income_eur / t["income_reference_eur"])` |
| `buffer_months` | `b = t["buffer"]`: `exp(ln(b["base_months"]) + b["b_income"]*z_inc + b["b_age_per_year"]*(age - b["age_center"]) + b["b_loan"]*[loan == "yes"] + b["b_default_unknown"]*[default == "unknown"] + b["noise"]*ns*e_buffer)` |
| `digital` | `u_digital < t["digital_share_by_age_band"][age_band(age)]` |
| `literacy` | `L = t["literacy"]`; `agec = L["age"]["under_30"]` if age < 30, `L["age"]["30_59"]` if age <= 59, else `L["age"]["60_plus"]`; `clip(L["mean"] + L["education"][education] + agec + L["b_income"]*z_inc + L["noise"]*ns*e_lit, 0, 1)` |
| `liquidity_need` | `q = t["liquidity"]`: `sigmoid(q["intercept"] + q["b_low_buffer"]*[buffer_months < q["low_buffer_months"]] + q["b_loan"]*[loan == "yes"] + q["b_irregular"]*[pay_calendar == "irregular"] + q["noise"]*ns*e_liq)` |
| `trust` | `T = t["trust"]`: `clip(T["base"] + T["b_success"]*[poutcome == "success"] + T["b_failure"]*[poutcome == "failure"] + T["noise"]*ns*e_trust, 0, 1)` |
| `active_hours` | "evening" if pay_calendar is salary, irregular or transfer; "morning" if pension or benefit |
| `app_logins_month` | `rate = t["app_logins"]["rate_digital"]` if digital else `["rate_not_digital"]`; mean of the 9 Poisson draws, as float |

`sigmoid(x) = 1 / (1 + exp(-x))`. Use Python floats per customer (a simple loop over
`inputs.itertuples(index=False)` is fine: about 30 µs per customer).

## Known pitfalls
- **pandas 3**: text columns are a string dtype, not `object`. Never test `dtype == object`.
- `noise_scale` multiplies only the buffer, literacy, liquidity and trust noise, **not** the income
  spread (that spread is a sourced figure).
- The `- s*s/2` in the pay formula makes the **mean** equal the Eurostat figure. Without it the mean
  is about 4.6% too high and a test fails.
- Build the frame from a list of dicts, then `out["payday_dom"] = out["payday_dom"].astype("Int64")`.
- Results must not depend on which other customers are in the batch, or their order: only on the
  customer's own row and id.
- Run tests from the repo root so `spike` imports work.

## Rules
- Only create `spike/src/generator/__init__.py`, `spike/src/generator/inputs.py` and
  `spike/src/generator/traits.py`. Do not edit anything else, and never edit `sealed/`.
- Use only pandas, numpy and the standard library. Type hints on every function. Short docstrings.
  Small, clearly named helpers. No print statements.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike` and fix until both pass.
