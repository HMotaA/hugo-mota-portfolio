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
        cid = row.customer_id
        age = row.age
        job = row.job
        education = row.education
        loan = row.loan
        default = row.default
        poutcome = row.poutcome

        # --- traits RNG: draw all numbers in fixed order ---
        r = customer_rng(cid, "traits", seed)
        z_income = r.standard_normal()
        u_student = r.random()
        e_buffer = r.standard_normal()
        u_digital = r.random()
        e_lit = r.standard_normal()
        e_liq = r.standard_normal()
        e_trust = r.standard_normal()

        # --- calendar RNG draws (always, even if not needed) ---
        c = customer_rng(cid, "calendar", seed)
        u_irregular = c.random()
        d_salary = int(c.integers(t["salary_payday_min"], t["salary_payday_max"] + 1))
        d_transfer = int(c.integers(t["transfer_payday_min"], t["transfer_payday_max"] + 1))

        # --- pay_calendar ---
        if job == "retired":
            pay_cal = "pension"
        elif job == "student":
            pay_cal = "transfer"
        elif job == "unemployed":
            pay_cal = "benefit"
        elif job in ("self-employed", "entrepreneur"):
            pay_cal = "irregular"
        elif job in ("services", "housemaid"):
            if u_irregular < t["irregular_share_services_housemaid"]:
                pay_cal = "irregular"
            else:
                pay_cal = "salary"
        else:
            pay_cal = "salary"

        # --- payday_dom ---
        if pay_cal == "salary":
            payday = d_salary
        elif pay_cal == "pension":
            payday = t["pension_payday"]
        elif pay_cal == "benefit":
            payday = t["benefit_payday"]
        elif pay_cal == "transfer":
            payday = d_transfer
        else:  # irregular
            payday = None

        # --- income_eur ---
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

        # --- z_inc helper ---
        z_inc = math.log(income / t["income_reference_eur"])

        # --- buffer_months ---
        b = t["buffer"]
        buf_exp = (
            math.log(b["base_months"])
            + b["b_income"] * z_inc
            + b["b_age_per_year"] * (age - b["age_center"])
            + b["b_loan"] * (1.0 if loan == "yes" else 0.0)
            + b["b_default_unknown"] * (1.0 if default == "unknown" else 0.0)
            + b["noise"] * noise_scale * e_buffer
        )
        buffer = math.exp(buf_exp)

        # --- digital ---
        is_digital = u_digital < t["digital_share_by_age_band"][age_band(age)]

        # --- literacy ---
        L = t["literacy"]
        if age < 30:
            agec = L["age"]["under_30"]
        elif age <= 59:
            agec = L["age"]["30_59"]
        else:
            agec = L["age"]["60_plus"]
        literacy = max(0.0, min(1.0, (
            L["mean"] + L["education"][education] + agec
            + L["b_income"] * z_inc + L["noise"] * noise_scale * e_lit
        )))

        # --- liquidity_need ---
        q = t["liquidity"]
        liq_logit = (
            q["intercept"]
            + q["b_low_buffer"] * (1.0 if buffer < q["low_buffer_months"] else 0.0)
            + q["b_loan"] * (1.0 if loan == "yes" else 0.0)
            + q["b_irregular"] * (1.0 if pay_cal == "irregular" else 0.0)
            + q["noise"] * noise_scale * e_liq
        )
        liquidity = _sigmoid(liq_logit)

        # --- trust ---
        T = t["trust"]
        trust = max(0.0, min(1.0, (
            T["base"]
            + T["b_success"] * (1.0 if poutcome == "success" else 0.0)
            + T["b_failure"] * (1.0 if poutcome == "failure" else 0.0)
            + T["noise"] * noise_scale * e_trust
        )))

        # --- active_hours ---
        if pay_cal in ("pension", "benefit"):
            active = "morning"
        else:
            active = "evening"

        # --- app_logins_month ---
        rate = t["app_logins"]["rate_digital"] if is_digital else t["app_logins"]["rate_not_digital"]
        logins = r.poisson(rate, size=t["app_logins"]["months"])
        logins_mean = float(np.mean(logins))

        rows.append({
            "customer_id": cid,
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
        })

    out = pd.DataFrame(rows, columns=TRAIT_COLUMNS)
    out["payday_dom"] = out["payday_dom"].astype("Int64")
    return out
