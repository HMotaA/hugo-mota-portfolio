# Brief B-006: drawing outcomes, the offer responses and the message history

## Goal
Create `spike/src/generator/sampling.py`. All tests in `spike/tests/` must pass (the new file is
`spike/tests/test_generator_sampling.py`). Do not edit tests.

## Context
- Spec: `docs/spike/generator-spec.md`, sections 3, 6 and 7 ("History design").
- Reuse, do not change: `customer_rng`, `load_params`, `select_inputs` (`inputs.py`);
  `generate_traits` (`traits.py`); `send_context`, `late_context`, `load_offers` (`offers.py`);
  `p1_phase`, `p_read`, `p_understand`, `p_understand_partial`, `p_fit`, `p_decide`, `p_callback`,
  `p_accept` (`response.py`).
- **Common random numbers:** each customer draws ONE set of 8 uniforms on the `"responses"` stream,
  reused for all 64 offer variants. Two variants then differ only where the offer differs.
- **History:** 16 past messages per customer on the `"history"` stream. The offer attributes are drawn
  uniformly and independently of the customer's traits.

## Files to read (only these; everything else you need is in this brief)
- `spike/tests/test_generator_sampling.py`
- `spike/src/generator/response.py` and `spike/src/generator/offers.py` (function names only)
- **Do not read `docs/`, `sealed/` or `config/`**: this brief already contains what you need, and
  long files slow you down.

## Constants (exact)
```python
UNIFORM_KEYS = ["u_read", "u_late", "u_und", "u_fit", "u_dec", "u_cb", "u_noise", "u_noise_draw"]
HISTORY_MESSAGES = 16
HISTORY_MONTHS = (1, 9)          # January to September 2025, inclusive
RESPONSE_COLUMNS = ["customer_id", "offer_id", "p_accept", "read_state", "via_callback", "accepted",
                    "reason_codes"]
HISTORY_COLUMNS = ["customer_id", "msg_id", "send_date", "channel", "clarity", "lock_in_months",
                   "rate_pct", "timing", "opened", "opened_late", "accepted"]
```

## Functions (exact signatures)
```python
def draw_uniforms(rng: np.random.Generator) -> dict[str, float]
    # {key: float(rng.random()) for key in UNIFORM_KEYS}, drawn in UNIFORM_KEYS order

def make_state(inputs_row: pd.Series, traits_row: pd.Series) -> dict
    # plain dict with keys: customer_id (int), loan (str), buffer_months, payday_dom (int, or None when
    # the value is missing: use pd.isna), digital (bool), active_hours (str), literacy, trust,
    # liquidity_need, income_eur (floats)

def sample_offer(state: dict, offer: dict, ctx: dict, late_ctx: dict, params: dict,
                 u: dict[str, float]) -> dict
    # r = params["read"]; n = params["noise"]; reasons = []
    # phase = p1_phase(state, ctx, params); if phase != "none": reasons.append(f"p1_{phase}")
    # pr = p_read(state, offer, ctx, params)
    # read_state = "full"    if u["u_read"] < r["full_share_of_read"] * pr
    #              "partial" elif u["u_read"] < pr
    #              "late"    elif u["u_late"] < r["late_read_probability"]
    #              "none"    otherwise
    # via_callback = read_state == "none" and u["u_cb"] < p_callback(state, offer, params)
    # decide_ctx = late_ctx if read_state == "late" else ctx
    # p_u = p_understand_partial(offer, params) if read_state == "partial" else p_understand(state, offer, params)
    # Then the FIRST stage that fails sets the reason, in this order:
    #   read_state == "none" and not via_callback      -> "not_read"
    #   u["u_und"] >= p_u                               -> "not_understood"
    #   u["u_fit"] >= p_fit(state, offer, ctx, params)  -> "below_minimum" if ctx["balance_eur"] < offer["min_amount_eur"]
    #                                                      "dealbreaker_lockin" elif lock_in_months == 12 and
    #                                                          liquidity_need > params["fit"]["P3_liquidity_threshold"]
    #                                                      "no_fit" otherwise
    #   u["u_dec"] >= p_decide(state, offer, decide_ctx, params) -> "declined"
    #   otherwise accepted -> "accepted"
    # Noise last: if u["u_noise"] < n["replace_probability"]:
    #     accepted = u["u_noise_draw"] < n["replacement_rate"]; reasons.append("noise")
    # return {"read_state": str, "via_callback": bool, "accepted": bool, "reason_codes": "|".join(reasons)}

def generate_responses(inputs: pd.DataFrame, traits: pd.DataFrame, catalogue: dict,
                       params: dict) -> pd.DataFrame
    # inputs and traits are row-aligned (same customers, same order).
    # for each customer: state = make_state(...);
    #   u = draw_uniforms(customer_rng(customer_id, "responses", params["global_seed"]))
    #   for each offer in catalogue["offers"] (in file order):
    #       ctx = send_context(state, offer, catalogue); late = late_context(state, ctx)
    #       one row: customer_id, offer_id, p_accept(state, offer, ctx, late, params),
    #                and the 4 fields of sample_offer(state, offer, ctx, late, params, u)
    # columns exactly RESPONSE_COLUMNS

def history_offer(rng: np.random.Generator, catalogue: dict) -> tuple[int, dict]
    # draw IN THIS ORDER, each with rng.integers(low, high) (high exclusive):
    #   month   = integers(1, 10)                       (HISTORY_MONTHS inclusive)
    #   rate    = [2.0, 3.0][integers(0, 2)]
    #   clarity = ["plain", "jargon"][integers(0, 2)]
    #   lock    = [3, 12][integers(0, 2)]
    #   timing  = ["before_payday", "after_payday"][integers(0, 2)]
    #   channel = ["app", "sms", "email", "call"][integers(0, 4)]
    # return (month, the one catalogue offer with exactly these 5 attributes)

def generate_history(inputs: pd.DataFrame, traits: pd.DataFrame, catalogue: dict,
                     params: dict) -> pd.DataFrame
    # for each customer: state = make_state(...);
    #   rng = customer_rng(customer_id, "history", params["global_seed"])
    #   for msg_id in range(HISTORY_MESSAGES):
    #       month, offer = history_offer(rng, catalogue)
    #       u = draw_uniforms(rng)                  # same rng, right after history_offer
    #       month_catalogue = {**catalogue, "reference_month": f"2025-{month:02d}"}
    #       ctx = send_context(state, offer, month_catalogue)
    #       out = sample_offer(state, offer, ctx, late_context(state, ctx), params, u)
    #       one row: customer_id, msg_id, send_date (a datetime.date from ctx), channel, clarity,
    #                lock_in_months, rate_pct, timing,
    #                opened = read_state != "none", opened_late = read_state == "late",
    #                accepted = out["accepted"]
    # columns exactly HISTORY_COLUMNS
```

## Known pitfalls
- The order of random draws decides every value; the judge compares outputs exactly. Follow it exactly.
- Iterate inputs and traits together: `zip(inputs.iterrows(), traits.iterrows(), strict=True)`.
- `traits["payday_dom"]` is a nullable `Int64` column: a missing value is `pd.NA`. Convert it with
  `None if pd.isna(dom) else int(dom)`, never `int(pd.NA)`.
- A late read is still "opened" (`opened = read_state != "none"`).
- Run tests from the repo root so `spike` imports work.

## Rules
- Only create `spike/src/generator/sampling.py`. Do not edit anything else; never edit `sealed/` or
  `config/`.
- Use only pandas, numpy and the standard library. Type hints on every function. One-line docstrings.
  Keep the functions exactly as listed; a private helper or two for the reason codes is fine.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike` and fix until both pass.
