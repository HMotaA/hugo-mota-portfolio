"""Switch-off effects and history replay for generator patterns."""

import copy

import numpy as np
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

def _exposed_p1(state: dict, params: dict) -> bool:
    """Check if customer is exposed to P1 (low buffer, has loan, known payday)."""
    return (state["buffer_months"] < params["P1_payday_window"]["buffer_threshold_months"]
            and state["loan"] == "yes" and state["payday_dom"] is not None)


def _offer_before_payday(offer: dict) -> bool:
    """Check if offer is timed before payday."""
    return offer["timing"] == "before_payday"


def _offer_after_payday(offer: dict) -> bool:
    """Check if offer is timed after payday."""
    return offer["timing"] == "after_payday"


def _low_lit(state: dict, params: dict) -> bool:
    """Check if customer has literacy below the P2 threshold."""
    return state["literacy"] < params["understand"]["P2_literacy_threshold"]


def _offer_jargon(offer: dict) -> bool:
    """Check if offer uses jargon clarity."""
    return offer["clarity"] == "jargon"


def _high_liq(state: dict, params: dict) -> bool:
    """Check if customer has liquidity need above the P3 threshold."""
    return state["liquidity_need"] > params["fit"]["P3_liquidity_threshold"]


def _offer_lock12(offer: dict) -> bool:
    """Check if offer has a 12-month lock-in."""
    return offer["lock_in_months"] == LONG_LOCK_IN_MONTHS


def _not_digital(state: dict, params: dict) -> bool:
    """Check if customer is not digital."""
    return not state["digital"]


def _offer_call(offer: dict) -> bool:
    """Check if offer uses the call channel."""
    return offer["channel"] == "call"


def _offer_app(offer: dict) -> bool:
    """Check if offer uses the app channel."""
    return offer["channel"] == "app"


def _high_trust_low_lit(state: dict, params: dict) -> bool:
    """Check if customer has high trust and low literacy (P6 condition)."""
    return (state["trust"] >= params["understand"]["P6_trust_threshold"]
            and state["literacy"] < params["understand"]["P2_literacy_threshold"])


def _high_trust(state: dict, params: dict) -> bool:
    """Check if customer trust exceeds the callback threshold."""
    return state["trust"] >= params["callback"]["trust_threshold"]


def _not_call(offer: dict) -> bool:
    """Check if offer does not use the call channel."""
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


# --- Contrast analysis (part b) ---

LONG_LOCK_IN_MONTHS = 12  # the catalogue's long lock-in option (config/offers.json)
FEW_APP_LOGINS_PER_MONTH = 2

N_BOOT = 1000
BOOT_CHUNK = 100
BOOT_SEED = 0

# (name, kind, subset flag or None, condition flag, treatment flag, observed column, exact column)
CONTRASTS = [
    ("P1", "pattern", None, "exposed", "before", "accepted", "p_accept"),
    ("P2", "pattern", None, "low_literacy", "jargon", "accepted", "p_accept"),
    ("P3", "pattern", None, "liquidity_high", "lock_12", "accepted", "p_accept"),
    ("P4", "pattern", None, "not_digital", "call", "opened", "p_open"),
    ("P6", "pattern", "low_literacy", "trusting", "jargon", "accepted", "p_accept"),
    ("P1_observable", "observable", None, "loan_yes", "before", "accepted", "p_accept"),
    ("P2_observable", "observable", None, "basic_education", "jargon", "accepted", "p_accept"),
    ("P3_observable", "observable", None, "loan_or_irregular", "lock_12", "accepted", "p_accept"),
    ("P4_observable", "observable", None, "few_app_logins", "call", "opened", "p_open"),
    ("D1", "decoy", None, "married", "jargon", "accepted", "p_accept"),
    ("D2", "decoy", None, "housing_yes", "lock_12", "accepted", "p_accept"),
]


def add_flags(
    history: pd.DataFrame,
    exact: pd.DataFrame,
    inputs: pd.DataFrame,
    traits: pd.DataFrame,
    params: dict,
) -> pd.DataFrame:
    """Merge sources and add boolean flag columns for contrast analysis."""
    h = history.merge(exact, on=["customer_id", "msg_id"])
    h = h.merge(traits, on="customer_id")
    h = h.merge(
        inputs[["customer_id", "loan", "marital", "housing", "education"]],
        on="customer_id",
    )
    u = params["understand"]
    h["exposed"] = (
        (h["buffer_months"] < params["P1_payday_window"]["buffer_threshold_months"])
        & (h["loan"] == "yes")
        & h["payday_dom"].notna()
    )
    h["before"] = h["timing"] == "before_payday"
    h["low_literacy"] = h["literacy"] < u["P2_literacy_threshold"]
    h["jargon"] = h["clarity"] == "jargon"
    h["liquidity_high"] = h["liquidity_need"] > params["fit"]["P3_liquidity_threshold"]
    h["lock_12"] = h["lock_in_months"] == LONG_LOCK_IN_MONTHS
    h["not_digital"] = ~h["digital"]
    h["call"] = h["channel"] == "call"
    h["trusting"] = h["trust"] >= u["P6_trust_threshold"]
    h["loan_yes"] = h["loan"] == "yes"
    h["basic_education"] = h["education"].isin({"basic.4y", "basic.6y", "illiterate"})
    h["loan_or_irregular"] = (h["loan"] == "yes") | (h["pay_calendar"] == "irregular")
    h["few_app_logins"] = h["app_logins_month"] < FEW_APP_LOGINS_PER_MONTH
    h["married"] = h["marital"] == "married"
    h["housing_yes"] = h["housing"] == "yes"
    return h


def _did(sums: np.ndarray, counts: np.ndarray) -> np.ndarray:
    """Difference-in-differences from sums and counts over the last axis of length 4."""
    with np.errstate(invalid="ignore", divide="ignore"):
        m = sums / counts
    return (m[..., 3] - m[..., 2]) - (m[..., 1] - m[..., 0])


def contrast(
    df: pd.DataFrame,
    cond: str,
    treat: str,
    observed: str,
    exact: str,
    n_boot: int = N_BOOT,
    seed: int = BOOT_SEED,
) -> dict:
    """Compute DiD contrast with bootstrap confidence intervals."""
    cell = (df[cond].astype(int) * 2 + df[treat].astype(int)).values

    def _agg(val_col):
        """Aggregate sums by (customer_id, cell) into shape (n_customers, 4)."""
        grouped = pd.DataFrame({
            "customer_id": df["customer_id"].values,
            "cell": cell,
            "val": val_col,
        }).groupby(["customer_id", "cell"])["val"].sum()
        return grouped.unstack("cell", fill_value=0).reindex(
            columns=[0, 1, 2, 3], fill_value=0
        ).values.astype(float)

    n_cust = df["customer_id"].nunique()
    O = _agg(df[observed].values)
    E = _agg(df[exact].values)
    N = _agg(np.ones(len(df)))

    rng = np.random.default_rng(seed)
    boot_vals = []
    start = 0
    while start < n_boot:
        chunk = min(BOOT_CHUNK, n_boot - start)
        w = rng.multinomial(n_cust, np.full(n_cust, 1.0 / n_cust), size=chunk).astype(float)
        boot_vals.append(_did(w @ O, w @ N))
        start += chunk

    all_vals = np.concatenate(boot_vals)
    lo_999, lo_99, hi_99, hi_999 = np.nanpercentile(
        all_vals, [0.05, 0.5, 99.5, 99.95]
    )

    return {
        "sampled": float(_did(O.sum(0), N.sum(0))),
        "exact": float(_did(E.sum(0), N.sum(0))),
        "lo_99": float(lo_99),
        "hi_99": float(hi_99),
        "lo_999": float(lo_999),
        "hi_999": float(hi_999),
        "cell": int(N[:, 3].sum()),
    }


def judge(kind: str, c: dict) -> dict:
    """Determine pass/fail for a contrast result based on its kind."""
    contains = c["lo_999"] <= c["exact"] <= c["hi_999"]
    excludes_zero = not (c["lo_99"] <= 0.0 <= c["hi_99"])
    if kind == "decoy":
        passed = not excludes_zero
    else:  # pattern or observable
        passed = bool(contains and excludes_zero)
    return {"passed": passed, "contains_exact": contains, "excludes_zero": excludes_zero}


def recoverability(
    flagged: pd.DataFrame, n_boot: int = N_BOOT, seed: int = BOOT_SEED
) -> dict:
    """Run all CONTRASTS against flagged data and judge each result."""
    results = {}
    for name, kind, subset, cond, treat, observed, exact in CONTRASTS:
        df = flagged[flagged[subset]] if subset else flagged
        c = contrast(df, cond, treat, observed, exact, n_boot, seed)
        results[name] = {"kind": kind, **c, **judge(kind, c)}
    return results


NOT_VISIBLE = "real but not visible in the data"


def verdict(r: dict) -> str:
    """Plain-language verdict for one contrast (spec section 14 and amendment v0.6b)."""
    if r["kind"] == "decoy":
        return "decoy silent" if r["passed"] else "decoy shows an effect"
    if not r["contains_exact"]:
        return "estimate wrong"
    if r["passed"]:
        return "visible" if r["kind"] == "observable" else "real"
    return NOT_VISIBLE if r["kind"] == "observable" else "not detectable"


def build_passed(results: dict, leak_passed: bool) -> bool:
    """The build passes when every pattern and decoy passes, every observable estimate contains its exact value
    (an observable that is real but not visible is reported, not failed: amendment v0.6b), and the leak alarm is quiet."""
    for r in results.values():
        if r["kind"] == "observable":
            if not r["contains_exact"]:
                return False
        elif not r["passed"]:
            return False
    return leak_passed


def public_report(results: dict) -> dict:
    """Strip effect sizes from results for a publicly shareable report."""
    pub = {}
    for name, r in results.items():
        pub[name] = {
            "kind": r["kind"],
            "passed": r["passed"],
            "contains_exact": r["contains_exact"],
            "excludes_zero": r["excludes_zero"],
            "cell": int(r["cell"]),
            "verdict": verdict(r),
        }
    return pub
