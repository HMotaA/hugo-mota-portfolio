"""Trait generation: derive hidden customer traits from real attributes + noise."""

import math
from typing import Any

import numpy as np
import pandas as pd

from .inputs import customer_rng

TRAIT_COLUMNS = [
    "customer_id", "income_eur", "pay_calendar", "payday_dom",
    "buffer_months", "digital", "literacy", "liquidity_need",
    "trust", "active_hours", "app_logins_month",
    "mortgage_eur", "personal_loan_eur", "has_card", "revolving", "card_balance_eur", "card_min_payment_eur",
    "debt_to_income", "late_payments_12m", "n_debts", "why_short",
    "caution", "caution_tier", "caution_visible", "caution_tier_visible",
]


def age_band(age: int) -> str:
    """Return the age-band label for a given integer age."""
    if age <= 24:
        return "17-24"
    if age <= 34:
        return "25-34"
    if age <= 44:
        return "35-44"
    if age <= 54:
        return "45-54"
    if age <= 64:
        return "55-64"
    if age <= 74:
        return "65-74"
    return "75+"


def _sigmoid(x: float) -> float:
    """Standard sigmoid: 1 / (1 + exp(-x))."""
    return 1.0 / (1.0 + math.exp(-x))


def _draws(
    customer_id: int, seed: int, t: dict,
) -> dict[str, Any]:
    """Draw all random numbers in fixed order; traits stream first, then calendar."""
    r = customer_rng(customer_id, "traits", seed)
    z_income = r.standard_normal()
    u_student = r.random()
    e_buffer = r.standard_normal()
    u_digital = r.random()
    e_lit = r.standard_normal()
    e_liq = r.standard_normal()
    e_trust = r.standard_normal()

    c = customer_rng(customer_id, "calendar", seed)
    u_irregular = c.random()
    d_salary = int(c.integers(t["salary_payday_min"], t["salary_payday_max"] + 1))
    d_transfer = int(c.integers(t["transfer_payday_min"], t["transfer_payday_max"] + 1))

    return {
        "z_income": z_income, "u_student": u_student,
        "e_buffer": e_buffer, "u_digital": u_digital,
        "e_lit": e_lit, "e_liq": e_liq, "e_trust": e_trust,
        "u_irregular": u_irregular, "d_salary": d_salary,
        "d_transfer": d_transfer, "rng": r,
    }


def _pay_calendar(job: str, u_irregular: float, t: dict) -> str:
    """Determine the pay calendar label from job and irregularity draw."""
    if job == "retired":
        return "pension"
    elif job == "student":
        return "transfer"
    elif job == "unemployed":
        return "benefit"
    elif job in ("self-employed", "entrepreneur"):
        return "irregular"
    elif job in ("services", "housemaid"):
        if u_irregular < t["irregular_share_services_housemaid"]:
            return "irregular"
        else:
            return "salary"
    else:
        return "salary"


def _payday(
    pay_calendar: str, d_salary: int, d_transfer: int, t: dict,
) -> int | None:
    """Return the fixed payday (1-based day-of-month), or None for irregular."""
    if pay_calendar == "salary":
        return d_salary
    elif pay_calendar == "pension":
        return t["pension_payday"]
    elif pay_calendar == "benefit":
        return t["benefit_payday"]
    elif pay_calendar == "transfer":
        return d_transfer
    else:  # irregular
        return None


def _income(job: str, z_income: float, u_student: float, t: dict) -> tuple[float, float]:
    """Return (income_eur, z_inc) based on job category."""
    if job == "retired":
        income = math.exp(
            math.log(t["pension_median_eur"]) + t["pension_sigma"] * z_income
        )
    elif job == "student":
        income = t["student_min_eur"] + (t["student_max_eur"] - t["student_min_eur"]) * u_student
    elif job == "unemployed":
        income = t["unemployed_benefit_eur"]
    else:
        mean = t["gross_pay_mean_eur"][job]
        s = t["gross_pay_sigma"]
        gross = math.exp(math.log(mean) - s * s / 2 + s * z_income)
        income = gross * t["net_of_gross"]

    z_inc = math.log(income / t["income_reference_eur"])
    return income, z_inc


def _buffer(
    age: int, loan: str, default: str, z_inc: float, e_buffer: float,
    noise_scale: float, t: dict, revolving: bool = False, squeeze: float = 0.0,
) -> float:
    """Compute buffer_months (months of expenses that can be covered)."""
    b = t["buffer"]
    buf_exp = (
        math.log(b["base_months"])
        + b["b_income"] * z_inc
        + b["b_age_per_year"] * (age - b["age_center"])
        + b["b_loan"] * (1.0 if loan == "yes" else 0.0)
        + b["b_default_unknown"] * (1.0 if default == "unknown" else 0.0)
        + b["b_revolving"] * (1.0 if revolving else 0.0)
        + b["b_squeeze"] * max(0.0, squeeze - b["squeeze_free"])
        + b["noise"] * noise_scale * e_buffer
    )
    return math.exp(buf_exp)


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



def _caution_visible(row: Any, revolving: bool, utilisation: float, buffer: float, late: int, c: dict) -> float:
    """Caution from what a bank can see (amendment v0.8): generation, the real fields that define the persona types,
    previous campaign success, card spending, savings and late payments. Higher means more cautious."""
    score = next(v for limit, v in c["age_terms"] if row.age <= limit)
    if row.job == "retired":
        score += c["retired"]
    if row.job in c["manual_jobs"] and row.age >= c["manual_age"]:
        score += c["manual_45_plus"]
    if row.marital == "single" and row.education == "university.degree" and row.age < c["young_age"]:
        score += c["young_single_grad"]
    if row.poutcome == "success":
        score += c["previous_success"]
    if revolving and utilisation > c["big_spender_utilisation"]:
        score += c["big_spender"]
    if buffer < c["low_savings_months"]:
        score += c["low_savings"]
    if late >= c["late_stress_min"]:
        score += c["late_stress"]
    return score


def caution_tier(score: float, c: dict) -> str:
    """Map a caution score to its tier: impulsive, open, balanced, cautious, ultra cautious."""
    return next(name for limit, name in c["tiers"] if score <= limit)


def _digital(u_digital: float, age: int, t: dict) -> bool:
    """Return whether the customer is a digital-native user."""
    return u_digital < t["digital_share_by_age_band"][age_band(age)]


def _literacy(
    age: int, education: str, job: str, z_inc: float, e_lit: float,
    noise_scale: float, t: dict,
) -> float:
    """Compute financial literacy (clipped to [0, 1])."""
    L = t["literacy"]
    if age < 30:
        agec = L["age"]["under_30"]
    elif age <= 59:
        agec = L["age"]["30_59"]
    else:
        agec = L["age"]["60_plus"]
    return max(0.0, min(1.0, (
        L["mean"] + L["education"][education] + L["job"][job] + agec
        + L["b_income"] * z_inc + L["noise"] * noise_scale * e_lit
    )))


def _liquidity_need(
    buffer: float, loan: str, pay_calendar: str, e_liq: float,
    noise_scale: float, t: dict,
) -> float:
    """Compute liquidity_need via sigmoid of a logit model."""
    q = t["liquidity"]
    liq_logit = (
        q["intercept"]
        + q["b_low_buffer"] * (1.0 if buffer < q["low_buffer_months"] else 0.0)
        + q["b_loan"] * (1.0 if loan == "yes" else 0.0)
        + q["b_irregular"] * (1.0 if pay_calendar == "irregular" else 0.0)
        + q["noise"] * noise_scale * e_liq
    )
    return _sigmoid(liq_logit)


def _trust(poutcome: str, e_trust: float, noise_scale: float, t: dict) -> float:
    """Compute trust in financial institutions (clipped to [0, 1])."""
    T = t["trust"]
    return max(0.0, min(1.0, (
        T["base"]
        + T["b_success"] * (1.0 if poutcome == "success" else 0.0)
        + T["b_failure"] * (1.0 if poutcome == "failure" else 0.0)
        + T["noise"] * noise_scale * e_trust
    )))


def _active_hours(pay_calendar: str) -> str:
    """Return the active-hours band based on pay calendar."""
    if pay_calendar in ("pension", "benefit"):
        return "morning"
    else:
        return "evening"


def _one_customer(
    row: Any, t: dict, seed: int, noise_scale: float,
) -> dict[str, Any]:
    """Produce a single trait row from one input record."""
    d = _draws(row.customer_id, seed, t)

    pay_cal = _pay_calendar(row.job, d["u_irregular"], t)
    payday = _payday(pay_cal, d["d_salary"], d["d_transfer"], t)
    income, z_inc = _income(row.job, d["z_income"], d["u_student"], t)
    literacy = _literacy(row.age, row.education, row.job, z_inc, d["e_lit"], noise_scale, t)
    f, fd = t["finance"], _finance_draws(row.customer_id, seed)
    mortgage, personal = _debts(row.housing, row.loan, income, f, fd, noise_scale)
    has_card, revolving, card_balance = _card(row.age, z_inc, literacy, income, f, fd, noise_scale)
    card_min = f["card_min_payment_share"] * card_balance
    squeeze = (mortgage + personal + card_min) / income
    buffer = _buffer(row.age, row.loan, row.default, z_inc, d["e_buffer"], noise_scale, t, revolving, squeeze)
    late = _late_payments(revolving, squeeze, row.default, literacy, f, fd)
    cp = t["caution"]
    utilisation = card_balance / (f["card_limit_income_multiple"] * income) if card_balance > 0 else 0.0
    visible = _caution_visible(row, revolving, utilisation, buffer, late, cp)
    hidden = visible + cp["noise"] * noise_scale * customer_rng(row.customer_id, "caution", seed).standard_normal()
    is_digital = _digital(d["u_digital"], row.age, t)
    liquidity = _liquidity_need(buffer, row.loan, pay_cal, d["e_liq"], noise_scale, t)
    trust = _trust(row.poutcome, d["e_trust"], noise_scale, t)
    active = _active_hours(pay_cal)

    rate = t["app_logins"]["rate_digital"] if is_digital else t["app_logins"]["rate_not_digital"]
    logins = d["rng"].poisson(rate, size=t["app_logins"]["months"])
    logins_mean = float(np.mean(logins))

    return {
        "customer_id": row.customer_id,
        "income_eur": income,
        "pay_calendar": pay_cal,
        "payday_dom": payday,
        "buffer_months": buffer,
        "digital": is_digital,
        "literacy": literacy,
        "liquidity_need": liquidity,
        "trust": trust,
        "active_hours": active,
        "app_logins_month": logins_mean,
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
        "caution": hidden,
        "caution_tier": caution_tier(hidden, cp),
        "caution_visible": visible,
        "caution_tier_visible": caution_tier(visible, cp),
    }


def generate_traits(
    inputs: pd.DataFrame, params: dict, noise_scale: float | None = None,
) -> pd.DataFrame:
    """Generate one trait row per customer in input order.

    Each customer's traits depend only on their own attributes and a
    deterministic RNG seeded by their id — results are batch- and order-invariant.
    """
    if noise_scale is None:
        noise_scale = params["noise_scale"]

    t: dict[str, Any] = params["traits"]
    seed = params["global_seed"]

    rows: list[dict[str, Any]] = []
    for row in inputs.itertuples(index=False):
        rows.append(_one_customer(row, t, seed, noise_scale))

    out = pd.DataFrame(rows, columns=TRAIT_COLUMNS)
    out["payday_dom"] = out["payday_dom"].astype("Int64")
    return out
