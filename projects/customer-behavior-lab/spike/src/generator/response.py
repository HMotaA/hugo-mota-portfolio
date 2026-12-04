"""Pure response probability functions for the offer generator."""

import math


def _sigmoid(x: float) -> float:
    """Return 1 / (1 + exp(-x))."""
    return 1.0 / (1.0 + math.exp(-x))


def p1_phase(state: dict, ctx: dict, params: dict) -> str:
    """Return the P1 payday phase: 'before', 'after' or 'none'."""
    q = params["P1_payday_window"]

    exposed = (state["buffer_months"] < q["buffer_threshold_months"]
               and state["loan"] == "yes"
               and state["payday_dom"] is not None)

    if not exposed:
        return "none"

    if 1 <= ctx["days_to_payday"] <= q["days_before_max"]:
        return "before"

    if 0 <= ctx["days_since_payday"] <= q["days_after_max"]:
        return "after"

    return "none"


def _p1_term(phase: str, params: dict, stage: str) -> float:
    """Return the P1 logit term for a given phase and stage."""
    q = params["P1_payday_window"]

    if phase == "before":
        return q[f"before_payday_{stage}"]
    elif phase == "after":
        return q[f"after_payday_{stage}"]
    else:
        return 0.0


def p_read(state: dict, offer: dict, ctx: dict, params: dict) -> float:
    """Return the probability of reading the offer."""
    r = params["read"]
    key = "digital" if state["digital"] else "not_digital"

    logit = (r["a_read"]
             + r["channel_fit"][key][offer["channel"]]
             + r["hour_fit"][state["active_hours"]][offer["channel"]]
             + _p1_term(p1_phase(state, ctx, params), params, "read"))

    return _sigmoid(logit)


def p_understand(state: dict, offer: dict, params: dict) -> float:
    """Return the probability of understanding the offer."""
    u = params["understand"]

    penalty = 0.0
    if offer["clarity"] == "jargon":
        penalty = u["jargon_penalty"]
        if state["literacy"] < u["P2_literacy_threshold"]:
            penalty += u["P2_low_literacy_jargon"]
        if state["trust"] >= u["P6_trust_threshold"]:
            penalty *= u["P6_jargon_multiplier"]

    return _sigmoid(u["a_und"] - penalty)


def p_understand_partial(offer: dict, params: dict) -> float:
    """Return the understanding probability for a partial read."""
    u = params["understand"]

    if offer["rate_pct"] >= params["decide"]["reference_rate_pct"] + 1.0:
        return u["partial_read_p_strong_rate"]
    else:
        return u["partial_read_p"]


def p_fit(state: dict, offer: dict, ctx: dict, params: dict) -> float:
    """Return the probability that the offer fits."""
    f = params["fit"]

    if ctx["balance_eur"] < offer["min_amount_eur"]:
        return f["below_minimum_p"]

    dealbreaker = (offer["lock_in_months"] == f["P3_lock_in_months"]
                   and state["liquidity_need"] > f["P3_liquidity_threshold"])

    logit = (f["a_fit"]
             - (f["P3_lockin_dealbreaker"] if dealbreaker else 0.0)
             - (f["debt_penalty"] if state["loan"] == "yes" else 0.0)
             - (f["thin_buffer_penalty"] if state["buffer_months"] < f["thin_buffer_months"] else 0.0)
             - f["late_penalty"] * min(state["late_payments_12m"], f["late_cap"])
            - f["b_caution"] * state["caution"])
    return _sigmoid(logit)


def p_consolidation_fit(state: dict, params: dict) -> float:
    """Debt consolidation (amendment v0.7): relevant only with two or more debts (housing loan, personal loan,
    revolving card); otherwise a near-certain deal-breaker."""
    c = params["consolidation"]
    if state["n_debts"] < c["min_debts"]:
        return c["not_relevant_fit"]
    return _sigmoid(c["a_fit"])


def p_consolidation_interest(state: dict, params: dict) -> float:
    """Wanting consolidation, once relevant: higher with debt-to-income (the lower payment), a revolving card and any
    late payment (amendment v0.7)."""
    c = params["consolidation"]
    return _sigmoid(c["a_interest"]
                    + c["b_squeeze"] * min(state["debt_to_income"], c["squeeze_cap"])
                    + c["b_revolving"] * (1.0 if state["revolving"] else 0.0)
                    + c["b_late"] * (1.0 if state["late_payments_12m"] > 0 else 0.0)
                    - c["b_caution"] * state["caution"])


def p_inertia(params: dict) -> float:
    """Return the probability of acting once the offer fits (spec amendment v0.6: the inertia gate)."""
    return _sigmoid(params["inertia"]["a_inertia"])


def p_decide(state: dict, offer: dict, ctx: dict, params: dict) -> float:
    """Return the probability of deciding to accept."""
    d = params["decide"]

    logit = (d["a_dec"]
             + d["b_rate"] * (offer["rate_pct"] - d["reference_rate_pct"])
             + d["b_trust"] * (state["trust"] - 0.5)
             - d["b_caution"] * state["caution"]
             + _p1_term(p1_phase(state, ctx, params), params, "decide"))

    return _sigmoid(logit)


def p_callback(state: dict, offer: dict, params: dict) -> float:
    """Return the callback probability."""
    c = params["callback"]

    if offer["channel"] == "call":
        return 0.0

    if state["trust"] < c["trust_threshold"]:
        return 0.0

    return c["probability"]


def p_accept(state: dict, offer: dict, ctx: dict, late_ctx: dict, params: dict) -> float:
    """Return the overall acceptance probability in closed form."""
    r = params["read"]
    n = params["noise"]

    pr = p_read(state, offer, ctx, params)
    pu = p_understand(state, offer, params)
    pf = p_fit(state, offer, ctx, params) * p_inertia(params)   # fit, then inertia
    pd = p_decide(state, offer, ctx, params)
    pd_late = p_decide(state, offer, late_ctx, params)

    full = r["full_share_of_read"] * pr
    partial = (1 - r["full_share_of_read"]) * pr
    late = r["late_read_probability"] * (1 - pr)
    none = (1 - r["late_read_probability"]) * (1 - pr)

    core = (full * pu * pf * pd
            + partial * p_understand_partial(offer, params) * pf * pd
            + late * pu * pf * pd_late
            + none * p_callback(state, offer, params) * pu * pf * pd)

    return ((1 - n["replace_probability"]) * core
            + n["replace_probability"] * n["replacement_rate"])
