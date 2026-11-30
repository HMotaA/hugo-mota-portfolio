"""Switch-off effects and history replay for generator patterns."""

import copy

import pandas as pd

from .inputs import customer_rng
from .offers import late_context, send_context
from .response import p_accept, p_read
from .sampling import HISTORY_MESSAGES, draw_uniforms, history_offer, make_state

SWITCHES = {
    "P1_before": [("P1_payday_window.before_payday_read", 0.0), ("P1_payday_window.before_payday_decide", 0.0)],
    "P1_after": [("P1_payday_window.after_payday_read", 0.0), ("P1_payday_window.after_payday_decide", 0.0)],
    "P2": [("understand.P2_low_literacy_jargon", 0.0)],
    "P3": [("fit.P3_lockin_dealbreaker", 0.0)],
    "P4": [(f"read.{table}.{row}.{ch}", 0.0) for table, rows in
           (("channel_fit", ("digital", "not_digital")), ("hour_fit", ("evening", "morning")))
           for row in rows for ch in ("app", "sms", "email", "call")],
    "P6": [("understand.P6_jargon_multiplier", 1.0)],
    "CB": [("callback.probability", 0.0)],
}


# --- named filter functions (no lambdas) ---

def _exposed_p1(state, params):
    return (state["buffer_months"] < params["P1_payday_window"]["buffer_threshold_months"]
            and state["loan"] == "yes" and state["payday_dom"] is not None)


def _offer_before_payday(offer):
    return offer["timing"] == "before_payday"


def _offer_after_payday(offer):
    return offer["timing"] == "after_payday"


def _low_lit(state, params):
    return state["literacy"] < params["understand"]["P2_literacy_threshold"]


def _offer_jargon(offer):
    return offer["clarity"] == "jargon"


def _high_liq(state, params):
    return state["liquidity_need"] > params["fit"]["P3_liquidity_threshold"]


def _offer_lock12(offer):
    return offer["lock_in_months"] == 12


def _not_digital(state, params):
    return not state["digital"]


def _offer_call(offer):
    return offer["channel"] == "call"


def _offer_app(offer):
    return offer["channel"] == "app"


def _high_trust_low_lit(state, params):
    return (state["trust"] >= params["understand"]["P6_trust_threshold"]
            and state["literacy"] < params["understand"]["P2_literacy_threshold"])


def _high_trust(state, params):
    return state["trust"] >= params["callback"]["trust_threshold"]


def _not_call(offer):
    return offer["channel"] != "call"


SWITCH_OFF_EFFECTS = [
    ("P1_before", "P1_before", _exposed_p1, _offer_before_payday),
    ("P1_after", "P1_after", _exposed_p1, _offer_after_payday),
    ("P2", "P2", _low_lit, _offer_jargon),
    ("P3", "P3", _high_liq, _offer_lock12),
    ("P4_not_digital_call", "P4", _not_digital, _offer_call),
    ("P4_not_digital_app", "P4", _not_digital, _offer_app),
    ("P6", "P6", _high_trust_low_lit, _offer_jargon),
    ("CB", "CB", _high_trust, _not_call),
]


def switch_off(params: dict, name: str) -> dict:
    """Deep-copy params and set each dotted path to its switch-off value."""
    result = copy.deepcopy(params)
    for dotted, value in SWITCHES[name]:
        parts = dotted.split(".")
        d = result
        for part in parts[:-1]:
            d = d[part]
        d[parts[-1]] = value
    return result


def states_of(inputs: pd.DataFrame, traits: pd.DataFrame) -> list[dict]:
    """Build state dicts from paired inputs and traits rows."""
    return [make_state(i, t) for (_, i), (_, t) in zip(inputs.iterrows(), traits.iterrows(), strict=True)]


def switch_off_effects(states: list[dict], catalogue: dict, params: dict) -> dict:
    """Compute average acceptance-probability change when each pattern is switched off."""
    result = {}
    for name, switch, who, which in SWITCH_OFF_EFFECTS:
        off = switch_off(params, switch)
        diffs = []
        for s in states:
            if not who(s, params):
                continue
            for o in catalogue["offers"]:
                if not which(o):
                    continue
                ctx = send_context(s, o, catalogue)
                late = late_context(s, ctx)
                diffs.append(p_accept(s, o, ctx, late, params) - p_accept(s, o, ctx, late, off))
        result[name] = {"effect_pp": float(sum(diffs) / len(diffs) * 100 if diffs else 0.0), "n": len(diffs)}
    result["D1"] = {"effect_pp": 0.0, "n": 0}
    result["D2"] = {"effect_pp": 0.0, "n": 0}
    return result


def history_exact(states: list[dict], catalogue: dict, params: dict) -> pd.DataFrame:
    """Replay seeded history draws to obtain each message's exact probabilities."""
    rows = []
    for s in states:
        rng = customer_rng(s["customer_id"], "history", params["global_seed"])
        for msg_id in range(HISTORY_MESSAGES):
            month, o = history_offer(rng, catalogue)
            draw_uniforms(rng)
            ctx = send_context(s, o, {**catalogue, "reference_month": f"2025-{month:02d}"})
            pr = p_read(s, o, ctx, params)
            rows.append({
                "customer_id": s["customer_id"],
                "msg_id": msg_id,
                "p_accept": p_accept(s, o, ctx, late_context(s, ctx), params),
                "p_open": pr + params["read"]["late_read_probability"] * (1 - pr),
            })
    return pd.DataFrame(rows, columns=["customer_id", "msg_id", "p_accept", "p_open"])
