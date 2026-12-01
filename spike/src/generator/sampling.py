"""Sampling: outcomes, offer responses and message history."""

import numpy as np
import pandas as pd

from .inputs import customer_rng
from .offers import late_context, send_context
from .response import (
    p1_phase,
    p_accept,
    p_callback,
    p_decide,
    p_fit,
    p_inertia,
    p_read,
    p_understand,
    p_understand_partial,
)

UNIFORM_KEYS = ["u_read", "u_late", "u_und", "u_fit", "u_dec", "u_cb", "u_noise", "u_noise_draw"]
HISTORY_MESSAGES = 32
HISTORY_MONTHS = (1, 9)

RESPONSE_COLUMNS = ["customer_id", "offer_id", "p_accept", "read_state", "via_callback",
                    "accepted", "reason_codes"]

HISTORY_COLUMNS = ["customer_id", "msg_id", "send_date", "channel", "clarity",
                   "lock_in_months", "rate_pct", "timing", "opened", "opened_late", "accepted"]


def draw_uniforms(rng: np.random.Generator) -> dict[str, float]:
    """Draw 8 uniforms in UNIFORM_KEYS order."""
    return {key: float(rng.random()) for key in UNIFORM_KEYS}


def make_state(inputs_row: pd.Series, traits_row: pd.Series) -> dict:
    """Build a plain state dict from an inputs row and its traits row."""
    dom = traits_row["payday_dom"]
    return {
        "customer_id": int(inputs_row["customer_id"]),
        "loan": str(inputs_row["loan"]),
        "buffer_months": float(traits_row["buffer_months"]),
        "payday_dom": None if pd.isna(dom) else int(dom),
        "digital": bool(traits_row["digital"]),
        "active_hours": str(traits_row["active_hours"]),
        "literacy": float(traits_row["literacy"]),
        "trust": float(traits_row["trust"]),
        "liquidity_need": float(traits_row["liquidity_need"]),
        "income_eur": float(traits_row["income_eur"]),
        "late_payments_12m": int(traits_row["late_payments_12m"]),
        "revolving": bool(traits_row["revolving"]),
        "debt_to_income": float(traits_row["debt_to_income"]),
        "n_debts": int(traits_row["n_debts"]),
        "caution": float(traits_row["caution"]),
    }


def sample_offer(state: dict, offer: dict, ctx: dict, late_ctx: dict,
                 params: dict, u: dict[str, float]) -> dict:
    """Walk the decision pipeline for one offer and return outcome + reasons."""
    r = params["read"]
    n = params["noise"]
    reasons: list[str] = []

    phase = p1_phase(state, ctx, params)
    if phase != "none":
        reasons.append(f"p1_{phase}")

    pr = p_read(state, offer, ctx, params)

    if u["u_read"] < r["full_share_of_read"] * pr:
        read_state = "full"
    elif u["u_read"] < pr:
        read_state = "partial"
    elif u["u_late"] < r["late_read_probability"]:
        read_state = "late"
    else:
        read_state = "none"

    via_callback = (read_state == "none" and u["u_cb"] < p_callback(state, offer, params))
    decide_ctx = late_ctx if read_state == "late" else ctx

    p_u = (p_understand_partial(offer, params) if read_state == "partial"
           else p_understand(state, offer, params))

    accepted = True
    if read_state == "none" and not via_callback:
        accepted = False
        reasons.append("not_read")
    elif u["u_und"] >= p_u:
        accepted = False
        reasons.append("not_understood")
    elif u["u_fit"] >= p_fit(state, offer, ctx, params):
        if ctx["balance_eur"] < offer["min_amount_eur"]:
            reasons.append("below_minimum")
        elif (offer["lock_in_months"] == params["fit"]["P3_lock_in_months"]
              and state["liquidity_need"] > params["fit"]["P3_liquidity_threshold"]):
            reasons.append("dealbreaker_lockin")
        else:
            reasons.append("no_fit")
        accepted = False
    elif u["u_dec"] >= p_inertia(params):
        reasons.append("inertia")
        accepted = False
    elif u["u_dec"] >= p_inertia(params) * p_decide(state, offer, decide_ctx, params):
        reasons.append("declined")
        accepted = False
    else:
        reasons.append("accepted")

    if u["u_noise"] < n["replace_probability"]:
        accepted = bool(u["u_noise_draw"] < n["replacement_rate"])
        reasons.append("noise")

    return {
        "read_state": read_state,
        "via_callback": via_callback,
        "accepted": accepted,
        "reason_codes": "|".join(reasons),
    }


def generate_responses(inputs: pd.DataFrame, traits: pd.DataFrame,
                       catalogue: dict, params: dict) -> pd.DataFrame:
    """Generate response rows for every customer x offer combination."""
    rows = []
    for (_, inputs_row), (_, traits_row) in zip(inputs.iterrows(), traits.iterrows(), strict=True):
        state = make_state(inputs_row, traits_row)
        u = draw_uniforms(customer_rng(state["customer_id"], "responses", params["global_seed"]))
        for offer in catalogue["offers"]:
            ctx = send_context(state, offer, catalogue)
            late = late_context(state, ctx)
            out = sample_offer(state, offer, ctx, late, params, u)
            rows.append({
                "customer_id": state["customer_id"],
                "offer_id": offer["offer_id"],
                "p_accept": p_accept(state, offer, ctx, late, params),
                **out,
            })
    return pd.DataFrame(rows, columns=RESPONSE_COLUMNS)


def history_offer(rng: np.random.Generator, catalogue: dict) -> tuple[int, dict]:
    """Draw one offer from the catalogue with uniformly random attributes."""
    month = int(rng.integers(1, 10))
    rate = [2.0, 3.0][int(rng.integers(0, 2))]
    clarity = ["plain", "jargon"][int(rng.integers(0, 2))]
    lock = [3, 12][int(rng.integers(0, 2))]
    timing = ["before_payday", "after_payday"][int(rng.integers(0, 2))]
    channel = ["app", "sms", "email", "call"][int(rng.integers(0, 4))]
    for offer in catalogue["offers"]:
        if (offer["rate_pct"] == rate and offer["clarity"] == clarity
                and offer["lock_in_months"] == lock and offer["timing"] == timing
                and offer["channel"] == channel):
            return (month, offer)
    raise ValueError(f"No catalogue match for rate={rate}, clarity={clarity}, "
                     f"lock={lock}, timing={timing}, channel={channel}")


def generate_history(inputs: pd.DataFrame, traits: pd.DataFrame, catalogue: dict,
                     params: dict) -> pd.DataFrame:
    """Generate 16 past-message rows per customer."""
    rows = []
    for (_, inputs_row), (_, traits_row) in zip(inputs.iterrows(), traits.iterrows(), strict=True):
        state = make_state(inputs_row, traits_row)
        rng = customer_rng(state["customer_id"], "history", params["global_seed"])
        for msg_id in range(HISTORY_MESSAGES):
            month, offer = history_offer(rng, catalogue)
            u = draw_uniforms(rng)
            month_catalogue = {**catalogue, "reference_month": f"2025-{month:02d}"}
            ctx = send_context(state, offer, month_catalogue)
            out = sample_offer(state, offer, ctx, late_context(state, ctx), params, u)
            rows.append({
                "customer_id": state["customer_id"],
                "msg_id": msg_id,
                "send_date": ctx["send_date"],
                "channel": offer["channel"],
                "clarity": offer["clarity"],
                "lock_in_months": offer["lock_in_months"],
                "rate_pct": offer["rate_pct"],
                "timing": offer["timing"],
                "opened": out["read_state"] != "none",
                "opened_late": out["read_state"] == "late",
                "accepted": out["accepted"],
            })
    return pd.DataFrame(rows, columns=HISTORY_COLUMNS)
