"""Offer catalogue loading, send-context calendar helpers and late-read context."""

import json
from datetime import date, timedelta
from pathlib import Path

OFFERS_FILE = Path(__file__).resolve().parents[3] / "config" / "offers.json"
SPENDING_SHARE = 0.95
LATE_READ_DAYS = 2


def load_offers(path: str | Path = OFFERS_FILE) -> dict:
    """Load and return the offers catalogue JSON as a dict."""
    with open(path) as f:
        return json.load(f)


def actual_payday(year: int, month: int, dom: int) -> date:
    """Return the actual payday for a given year/month/day-of-month, clamping to month end and moving weekends back."""
    import calendar as cal

    day = min(dom, cal.monthrange(year, month)[1])
    d = date(year, month, day)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def payday_distances(date: date, dom: int) -> tuple[int, int]:
    """Return (days since last payday, days to next payday) for a given date and day-of-month."""
    year, month = date.year, date.month

    if month == 1:
        prev_year, prev_month = year - 1, 12
    else:
        prev_year, prev_month = year, month - 1

    if month == 12:
        next_year, next_month = year + 1, 1
    else:
        next_year, next_month = year, month + 1

    candidates = [
        actual_payday(prev_year, prev_month, dom),
        actual_payday(year, month, dom),
        actual_payday(next_year, next_month, dom),
    ]

    since = min((date - d).days for d in candidates if d <= date)
    to_next = min((d - date).days for d in candidates if d > date)

    return (since, to_next)


def send_context(state: dict, offer: dict, catalogue: dict) -> dict:
    """Compute the send context for a state and offer given the catalogue."""
    ref_month = catalogue["reference_month"]
    year, month = map(int, ref_month.split("-"))

    channel = offer["channel"]
    hour = catalogue["send_hour"][channel]

    if state["payday_dom"] is None:
        timing = offer["timing"]
        send_date = date(year, month, catalogue["irregular_send_day"][timing])
        days_since_payday = None
        days_to_payday = None
        balance_ratio = state["buffer_months"] + 0.5
    else:
        payday_dom = state["payday_dom"]
        payday = actual_payday(year, month, payday_dom)
        timing = offer["timing"]
        send_date = payday + timedelta(days=catalogue["send_offset_days"][timing])
        days_since_payday, days_to_payday = payday_distances(send_date, payday_dom)
        balance_ratio = state["buffer_months"] + max(0.0, 1.0 - days_since_payday / 30.0)

    balance_eur = balance_ratio * SPENDING_SHARE * state["income_eur"]

    return {
        "send_date": send_date,
        "hour": hour,
        "days_since_payday": days_since_payday,
        "days_to_payday": days_to_payday,
        "balance_ratio": balance_ratio,
        "balance_eur": balance_eur,
    }


def late_context(state: dict, ctx: dict) -> dict:
    """Return a new context with send_date moved LATE_READ_DAYS later and payday distances recomputed."""
    new_date = ctx["send_date"] + timedelta(days=LATE_READ_DAYS)

    if state["payday_dom"] is None:
        return {**ctx, "send_date": new_date}

    days_since_payday, days_to_payday = payday_distances(new_date, state["payday_dom"])

    return {
        **ctx,
        "send_date": new_date,
        "days_since_payday": days_since_payday,
        "days_to_payday": days_to_payday,
    }
