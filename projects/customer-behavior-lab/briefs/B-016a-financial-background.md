# Brief B-016a: the financial background (inputs.py and traits.py)

## Goal
Spec amendment v0.7 (approved): every customer gets a coherent financial background (loan payments, credit card,
revolving balance, debt-to-income, late payments, a hidden "why short" label), and literacy gains a job term. The
parameters are already in `sealed/params.json` (v0.7). Make the edits below **exactly**; the code is the specification.
Tests: `spike/tests/test_generator_traits.py`. **Do not edit any test.**

## Files to read
- `spike/src/generator/inputs.py`: only the lines `STREAMS = ...` and `GENERATOR_VERSION = ...`.
- `spike/src/generator/traits.py`. **Do not open any other file.** Don't `cd`.

## How to work
Small targeted edits with the edit tool, one at a time. Never rewrite a whole file.

## Edits in `inputs.py`
1. Add `"finance": 5` as the last entry of `STREAMS`.
2. `GENERATOR_VERSION = "0.3.0"` becomes `GENERATOR_VERSION = "0.4.0"`.

## Edits in `traits.py`
1. In `TRAIT_COLUMNS`, after the line ending `"app_logins_month",` add these two lines:
```python
    "mortgage_eur", "personal_loan_eur", "has_card", "revolving", "card_balance_eur", "card_min_payment_eur",
    "debt_to_income", "late_payments_12m", "n_debts", "why_short",
```
2. `_buffer`: add two keyword parameters at the end of its signature, `revolving: bool = False, squeeze: float = 0.0`,
   and add these two lines to the sum, just before the `b["noise"]` line:
```python
        + b["b_revolving"] * (1.0 if revolving else 0.0)
        + b["b_squeeze"] * max(0.0, squeeze - b["squeeze_free"])
```
3. `_literacy`: add a parameter `job: str` right after `education: str`, and add `+ L["job"][job]` right after
   `L["education"][education]` in the sum.
4. Insert these functions, exactly, right before `def _digital`:
```python
def _finance_draws(customer_id: int, seed: int) -> dict[str, Any]:
    """Random numbers for the financial background, from their own stream (amendment v0.7)."""
    r = customer_rng(customer_id, "finance", seed)
    return {"u_card": r.random(), "u_revolve": r.random(), "e_util": r.standard_normal(),
            "e_mortgage": r.standard_normal(), "e_personal": r.standard_normal(), "u_late": r.random(),
            "rng": r}


def _debts(housing: str, loan: str, income: float, f: dict, d: dict, noise_scale: float = 1.0) -> tuple[float, float]:
    """Monthly mortgage and personal-loan payments (EUR) as shares of income, as banks lend; zero when the real flag
    is not 'yes'; together at most max_loan_share of income (Banco de Portugal's 50% debt-service limit, 2018)."""
    m = (math.exp(math.log(f["mortgage_share_median"]) + f["mortgage_share_sigma"] * noise_scale * d["e_mortgage"])
         if housing == "yes" else 0.0)
    p = (math.exp(math.log(f["personal_share_median"]) + f["personal_share_sigma"] * noise_scale * d["e_personal"])
         if loan == "yes" else 0.0)
    scale = min(1.0, f["max_loan_share"] / (m + p)) if m + p > 0 else 1.0
    return m * scale * income, p * scale * income


def _card(age: int, z_inc: float, literacy: float, income: float, f: dict, d: dict,
          noise_scale: float = 1.0) -> tuple[bool, bool, float]:
    """(has_card, revolving, card_balance_eur)."""
    a = f["card_age"]
    age_term = a["under_25"] if age < 25 else a["65_plus"] if age >= 65 else a["25_64"]
    has_card = d["u_card"] < _sigmoid(f["card_intercept"] + f["card_b_income"] * z_inc + age_term)
    if not has_card:
        return False, False, 0.0
    p_rev = _sigmoid(f["revolve_intercept"]
                     + f["revolve_b_literacy"] * (literacy - f["revolve_literacy_center"])
                     + f["revolve_b_age_per_year"] * (f["revolve_age_center"] - age))
    revolving = d["u_revolve"] < p_rev
    if not revolving:
        return True, False, 0.0
    util = min(f["util_max"], max(f["util_min"], f["util_base"] + f["util_b_literacy"]
                                  * (f["revolve_literacy_center"] - literacy) + f["util_noise"] * noise_scale * d["e_util"]))
    return True, True, util * f["card_limit_income_multiple"] * income


def _late_payments(revolving: bool, squeeze: float, default: str, literacy: float, f: dict, d: dict) -> int:
    """Late payments in the last 12 months: behavioural (revolving, literacy) and structural (squeeze) causes,
    anchored on the real default flag."""
    lam = math.exp(f["late_intercept"]
                   + f["late_b_revolving"] * (1.0 if revolving else 0.0)
                   + f["late_b_squeeze"] * max(0.0, squeeze - f["late_squeeze_free"])
                   + f["late_b_default_unknown"] * (1.0 if default == "unknown" else 0.0)
                   + f["late_b_default_yes"] * (1.0 if default == "yes" else 0.0)
                   + f["late_b_literacy"] * (f["late_literacy_center"] - literacy))
    return int(d["rng"].poisson(lam))


def _why_short(buffer: float, squeeze: float, income: float, revolving: bool, late: int, f: dict) -> str:
    """Hidden label: none / structural / behavioural / both."""
    if buffer >= f["short_buffer_months"]:
        return "none"
    structural = squeeze > f["structural_squeeze"] or income < f["structural_income_eur"]
    behavioural = revolving and late >= 1
    if structural and behavioural:
        return "both"
    return "structural" if structural else "behavioural" if behavioural else "none"
```
5. In `_one_customer`, delete the three lines that start `buffer = _buffer(`, `is_digital = _digital(` and
   `literacy = _literacy(`, and put this block in their place (keep `liquidity = ...` and everything after unchanged):
```python
    literacy = _literacy(row.age, row.education, row.job, z_inc, d["e_lit"], noise_scale, t)
    f, fd = t["finance"], _finance_draws(row.customer_id, seed)
    mortgage, personal = _debts(row.housing, row.loan, income, f, fd, noise_scale)
    has_card, revolving, card_balance = _card(row.age, z_inc, literacy, income, f, fd, noise_scale)
    card_min = f["card_min_payment_share"] * card_balance
    squeeze = (mortgage + personal + card_min) / income
    buffer = _buffer(row.age, row.loan, row.default, z_inc, d["e_buffer"], noise_scale, t, revolving, squeeze)
    late = _late_payments(revolving, squeeze, row.default, literacy, f, fd)
    is_digital = _digital(d["u_digital"], row.age, t)
```
6. In the dict returned by `_one_customer`, after `"app_logins_month": logins_mean,` add:
```python
        "mortgage_eur": mortgage,
        "personal_loan_eur": personal,
        "has_card": has_card,
        "revolving": revolving,
        "card_balance_eur": card_balance,
        "card_min_payment_eur": card_min,
        "debt_to_income": squeeze,
        "late_payments_12m": late,
        "n_debts": int(row.housing == "yes") + int(row.loan == "yes") + int(revolving),
        "why_short": _why_short(buffer, squeeze, income, revolving, late, f),
```

## Rules
- Run **only** `.venv/bin/python -m pytest spike/tests/test_generator_traits.py -q`, `.venv/bin/ruff check spike` and
  `.venv/bin/python -m mypy spike/src`; all must pass. Other generator tests change in the next briefs; ignore them.
