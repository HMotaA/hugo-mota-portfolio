# Brief B-005: offers, send context and pure response probabilities

## Goal
Create `spike/src/generator/offers.py` and `spike/src/generator/response.py`. All tests in
`spike/tests/` must pass (the new file is `spike/tests/test_generator_response.py`). Do not edit tests.

## Context
- Spec: `docs/spike/generator-spec.md`, sections 5 and 6. This brief adds **no randomness**: every
  function here is a pure function of its inputs. The random drawing comes in a later brief.
- `config/offers.json` (already written, do not edit) holds the 64 offer variants plus the send rules.
- `sealed/params.json` (do not edit) holds every constant. Load it with `load_params()` from
  `spike/src/generator/inputs.py`. Never hard-code a number that is in it.
- A **state** is a plain dict for one customer with these keys: `buffer_months` float, `loan` str
  ("yes"/"no"/"unknown"), `payday_dom` int or **None** (irregular earners), `digital` bool,
  `active_hours` "morning"/"evening", `literacy` float, `trust` float, `liquidity_need` float,
  `income_eur` float. It may contain other keys (ignore them).
- An **offer** is one dict from `catalogue["offers"]`: `offer_id`, `code`, `rate_pct`, `clarity`,
  `lock_in_months`, `timing`, `channel`, `fees_eur`, `min_amount_eur`.

## `spike/src/generator/offers.py`
```python
OFFERS_FILE = Path(__file__).resolve().parents[3] / "config" / "offers.json"
SPENDING_SHARE = 0.95
LATE_READ_DAYS = 2

def load_offers(path: str | Path = OFFERS_FILE) -> dict          # json.load

def actual_payday(year: int, month: int, dom: int) -> dt.date
    # day = min(dom, last day of that month)  (use calendar.monthrange)
    # then while it is Saturday or Sunday, move back one day (weekend -> Friday before)

def payday_distances(date: dt.date, dom: int) -> tuple[int, int]
    # candidates = actual paydays in the previous, same and next month of `date`
    # since   = smallest (date - d).days over candidates with d <= date   (payday itself -> 0)
    # to_next = smallest (d - date).days over candidates with d >  date
    # return (since, to_next)

def send_context(state: dict, offer: dict, catalogue: dict) -> dict
    # year, month from catalogue["reference_month"] ("2025-10")
    # hour = catalogue["send_hour"][offer["channel"]]
    # if state["payday_dom"] is None (irregular):
    #     send_date = date(year, month, catalogue["irregular_send_day"][offer["timing"]])
    #     days_since_payday = None; days_to_payday = None
    #     balance_ratio = buffer_months + 0.5
    # else:
    #     payday = actual_payday(year, month, payday_dom)
    #     send_date = payday + timedelta(days=catalogue["send_offset_days"][offer["timing"]])
    #     days_since_payday, days_to_payday = payday_distances(send_date, payday_dom)
    #     balance_ratio = buffer_months + max(0.0, 1.0 - days_since_payday / 30.0)
    # balance_eur = balance_ratio * SPENDING_SHARE * income_eur
    # return {"send_date", "hour", "days_since_payday", "days_to_payday", "balance_ratio", "balance_eur"}

def late_context(state: dict, ctx: dict) -> dict
    # a NEW dict: ctx with send_date moved LATE_READ_DAYS later, and days_since_payday /
    # days_to_payday recomputed for the new date (unchanged None for irregular earners).
    # balance_ratio and balance_eur stay as they were at the original send date.
```

## `spike/src/generator/response.py`
Notation: `P = params`, `sigmoid(x) = 1 / (1 + exp(-x))`.
```python
def p1_phase(state: dict, ctx: dict, params: dict) -> str
    # q = P["P1_payday_window"]
    # exposed = buffer_months < q["buffer_threshold_months"] and loan == "yes" and payday_dom is not None
    # not exposed -> "none"; else "before" if 1 <= days_to_payday <= 5;
    # else "after" if 0 <= days_since_payday <= 3; else "none"

def _p1_term(phase: str, params: dict, stage: str) -> float
    # stage is "read" or "decide": "before" -> q[f"before_payday_{stage}"],
    # "after" -> q[f"after_payday_{stage}"], "none" -> 0.0

def p_read(state, offer, ctx, params) -> float
    # r = P["read"]; key = "digital" if state["digital"] else "not_digital"
    # sigmoid(r["a_read"] + r["channel_fit"][key][channel] + r["hour_fit"][active_hours][channel]
    #         + _p1_term(p1_phase(state, ctx, params), params, "read"))

def p_understand(state, offer, params) -> float
    # u = P["understand"]; penalty = 0.0
    # if clarity == "jargon":
    #     penalty = u["jargon_penalty"]
    #     if literacy < u["P2_literacy_threshold"]: penalty += u["P2_low_literacy_jargon"]
    #     if trust >= u["P6_trust_threshold"]:     penalty *= u["P6_jargon_multiplier"]
    # sigmoid(u["a_und"] - penalty)

def p_understand_partial(offer, params) -> float
    # u["partial_read_p_strong_rate"] if rate_pct >= P["decide"]["reference_rate_pct"] + 1.0
    # else u["partial_read_p"]

def p_fit(state, offer, ctx, params) -> float
    # f = P["fit"]
    # if ctx["balance_eur"] < offer["min_amount_eur"]: return f["below_minimum_p"]
    # dealbreaker = lock_in_months == 12 and liquidity_need > f["P3_liquidity_threshold"]
    # sigmoid(f["a_fit"] - (f["P3_lockin_dealbreaker"] if dealbreaker else 0.0))

def p_decide(state, offer, ctx, params) -> float
    # d = P["decide"]
    # sigmoid(d["a_dec"] + d["b_rate"] * (rate_pct - d["reference_rate_pct"])
    #         + d["b_trust"] * (trust - 0.5) + _p1_term(p1_phase(state, ctx, params), params, "decide"))

def p_callback(state, offer, params) -> float
    # c = P["callback"]; 0.0 if channel == "call" or trust < c["trust_threshold"], else c["probability"]

def p_accept(state, offer, ctx, late_ctx, params) -> float
    # r = P["read"]; n = P["noise"]
    # pr = p_read(state, offer, ctx, params)
    # pu = p_understand(state, offer, params)
    # pf = p_fit(state, offer, ctx, params)
    # pd = p_decide(state, offer, ctx, params)
    # pd_late = p_decide(state, offer, late_ctx, params)
    # full    = r["full_share_of_read"] * pr
    # partial = (1 - r["full_share_of_read"]) * pr
    # late    = r["late_read_probability"] * (1 - pr)
    # none    = (1 - r["late_read_probability"]) * (1 - pr)
    # core = (full * pu * pf * pd
    #         + partial * p_understand_partial(offer, params) * pf * pd
    #         + late * pu * pf * pd_late
    #         + none * p_callback(state, offer, params) * pu * pf * pd)
    # return (1 - n["replace_probability"]) * core + n["replace_probability"] * n["replacement_rate"]
```

## Known pitfalls
- Functions must not modify their inputs (no `state[...] = ...`, no editing `params`). `late_context`
  returns a **new** dict (`{**ctx, ...}`).
- `payday_dom` is `None` for irregular earners; check it before any arithmetic.
- `calendar.monthrange(year, month)[1]` gives the last day of a month; `date.weekday() >= 5` means
  Saturday or Sunday.
- Previous / next month across a year boundary: January's previous month is December of the year
  before; December's next month is January of the year after.
- Run tests from the repo root so `spike` imports work.

## Rules
- Only create `spike/src/generator/offers.py` and `spike/src/generator/response.py`. Do not edit
  anything else; never edit `sealed/` or `config/`.
- Use only the standard library (`json`, `math`, `datetime`, `calendar`, `pathlib`). Type hints on every
  function. One-line docstrings. Keep each function as written above; no extra public names.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike` and fix until both pass.
