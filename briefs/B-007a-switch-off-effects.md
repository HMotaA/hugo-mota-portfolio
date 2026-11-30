# Brief B-007a: switch-off effects and the history replay

## Goal
Create `spike/src/generator/effects.py` with the constants and the four functions below. The tests in
`spike/tests/test_generator_effects_a.py` must pass (part b of this file comes in a later brief, so
`test_generator_effects_b.py` is expected to fail for now). Do not edit tests.

## Files to read (only these; everything else you need is in this brief)
- `spike/tests/test_generator_effects_a.py`
- **Do not open other source files.** The names you need: `customer_rng` (inputs.py);
  `send_context(state, offer, catalogue)`, `late_context(state, ctx)` (offers.py);
  `p_accept(state, offer, ctx, late_ctx, params)`, `p_read(state, offer, ctx, params)` (response.py);
  `HISTORY_MESSAGES`, `draw_uniforms(rng)`, `history_offer(rng, catalogue) -> (month, offer)`,
  `make_state(inputs_row, traits_row)` (sampling.py). All are in `spike/src/generator/`.
- **Do not read `docs/`, `sealed/` or `config/`.**

## What this does
The generator plants patterns. This computes the **switch-off effect** of each one: the average change
in acceptance probability when only that pattern's parameter is turned off. It also **replays** the
seeded message history to get each message's exact probabilities.

## Constants (copy exactly)
```python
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
```

`SWITCH_OFF_EFFECTS` is a list of 4-tuples `(effect name, switch name, customer filter, offer filter)`.
Write each filter as a small **named** function (no lambdas): a customer filter takes `(state, params)`,
and an offer filter takes `(offer)`. `P = params`, `s = state`, `o = offer`:

| Effect name | Switch | Customer filter | Offer filter |
|---|---|---|---|
| P1_before | P1_before | exposed: `s["buffer_months"] < P["P1_payday_window"]["buffer_threshold_months"] and s["loan"] == "yes" and s["payday_dom"] is not None` | `o["timing"] == "before_payday"` |
| P1_after | P1_after | exposed (same) | `o["timing"] == "after_payday"` |
| P2 | P2 | `s["literacy"] < P["understand"]["P2_literacy_threshold"]` | `o["clarity"] == "jargon"` |
| P3 | P3 | `s["liquidity_need"] > P["fit"]["P3_liquidity_threshold"]` | `o["lock_in_months"] == 12` |
| P4_not_digital_call | P4 | `not s["digital"]` | `o["channel"] == "call"` |
| P4_not_digital_app | P4 | `not s["digital"]` | `o["channel"] == "app"` |
| P6 | P6 | `s["trust"] >= P["understand"]["P6_trust_threshold"] and s["literacy"] < P["understand"]["P2_literacy_threshold"]` | `o["clarity"] == "jargon"` |
| CB | CB | `s["trust"] >= P["callback"]["trust_threshold"]` | `o["channel"] != "call"` |

## Functions (exact signatures)
```python
def switch_off(params: dict, name: str) -> dict
    # copy.deepcopy(params), then for each (dotted path, value) in SWITCHES[name]: walk the keys and set it

def states_of(inputs: pd.DataFrame, traits: pd.DataFrame) -> list[dict]
    # [make_state(i, t) for (_, i), (_, t) in zip(inputs.iterrows(), traits.iterrows(), strict=True)]

def switch_off_effects(states: list[dict], catalogue: dict, params: dict) -> dict
    # for each (name, switch, who, which) in SWITCH_OFF_EFFECTS:
    #   off = switch_off(params, switch); diffs = []
    #   for each state passing who, for each offer in catalogue["offers"] passing which:
    #       ctx = send_context(s, o, catalogue); late = late_context(s, ctx)
    #       diffs.append(p_accept(s, o, ctx, late, params) - p_accept(s, o, ctx, late, off))
    #   result[name] = {"effect_pp": mean(diffs) * 100 as float (0.0 if no diffs), "n": len(diffs)}
    # then add result["D1"] = result["D2"] = {"effect_pp": 0.0, "n": 0}   (decoys have no effect)

def history_exact(states: list[dict], catalogue: dict, params: dict) -> pd.DataFrame
    # REPLAY the history draws exactly as generate_history does (same order of draws!):
    # for s in states: rng = customer_rng(s["customer_id"], "history", params["global_seed"])
    #   for msg_id in range(HISTORY_MESSAGES):
    #       month, o = history_offer(rng, catalogue); draw_uniforms(rng)     # consume the uniforms
    #       ctx = send_context(s, o, {**catalogue, "reference_month": f"2025-{month:02d}"})
    #       pr = p_read(s, o, ctx, params)
    #       row: customer_id, msg_id, p_accept(s, o, ctx, late_context(s, ctx), params),
    #            p_open = pr + params["read"]["late_read_probability"] * (1 - pr)
    # columns exactly ["customer_id", "msg_id", "p_accept", "p_open"]
```

## Known pitfalls
- `history_exact` must consume random numbers exactly like `generate_history`: `history_offer(rng, ...)`
  then `draw_uniforms(rng)` for every message, even though the uniforms are not used.
- Convert numpy floats to Python `float` in returned dicts.
- Run tests from the repo root so `spike` imports work.

## Rules
- Only create `spike/src/generator/effects.py`. Do not edit anything else.
- Use only pandas, numpy and the standard library. Type hints on every function. One-line docstrings.
- Run `.venv/bin/python -m pytest spike/tests -q --ignore=spike/tests/test_generator_effects_b.py` and
  `.venv/bin/ruff check spike` and fix until both pass. Be quick: write the file in one go, then test.
