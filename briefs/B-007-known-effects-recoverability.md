# Brief B-007: known effects and the recoverability check

## Goal
Create `spike/src/generator/effects.py`. All tests in `spike/tests/` must pass (the new file is
`spike/tests/test_generator_effects.py`). Do not edit tests.

## Files to read (only these; everything else you need is in this brief)
- `spike/tests/test_generator_effects.py`
- Function names only in `spike/src/generator/sampling.py`, `offers.py`, `response.py`, `inputs.py`.
- **Do not read `docs/`, `sealed/` or `config/`.**

## What this does (plain words)
The generator plants patterns ("P1"...). This file computes the **right answers** two ways, and checks
that the patterns can be found in the message history:
1. **Switch-off effect:** the average change in acceptance probability when one pattern's parameter is
   turned off, for the customers and offers it applies to.
2. **Contrast:** a difference-in-differences on the history, computed twice: from the sampled
   outcomes (`accepted`, `opened`), and exactly from the probabilities (`p_accept`, `p_open`). A
   customer-level bootstrap gives ranges.

## Constants (copy exactly)
```python
N_BOOT = 1000
BOOT_CHUNK = 100
BOOT_SEED = 0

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

def add_flags(history, exact, inputs, traits, params) -> pd.DataFrame
    # h = history.merge(exact, on=["customer_id", "msg_id"]).merge(traits, on="customer_id")
    # h = h.merge(inputs[["customer_id", "loan", "marital", "housing", "education"]], on="customer_id")
    # then add bool columns (u = params["understand"]):
    #   exposed  = (buffer_months < P1 buffer_threshold_months) & (loan == "yes") & payday_dom.notna()
    #   before = timing == "before_payday";  low_literacy = literacy < u["P2_literacy_threshold"]
    #   jargon = clarity == "jargon";  liquidity_high = liquidity_need > params["fit"]["P3_liquidity_threshold"]
    #   lock_12 = lock_in_months == 12;  not_digital = ~digital;  call = channel == "call"
    #   trusting = trust >= u["P6_trust_threshold"];  loan_yes = loan == "yes"
    #   basic_education = education in {"basic.4y", "basic.6y", "illiterate"}
    #   loan_or_irregular = (loan == "yes") | (pay_calendar == "irregular")
    #   few_app_logins = app_logins_month < 2;  married = marital == "married";  housing_yes = housing == "yes"

def _did(sums: np.ndarray, counts: np.ndarray) -> np.ndarray
    # m = sums / counts over the LAST axis of length 4 (cells 0..3); return (m[...,3]-m[...,2]) - (m[...,1]-m[...,0])
    # (wrap in np.errstate(invalid="ignore", divide="ignore"))

def contrast(df, cond, treat, observed, exact, n_boot=N_BOOT, seed=BOOT_SEED) -> dict
    # cell = df[cond].astype(int) * 2 + df[treat].astype(int)       (0..3)
    # per customer and cell: o = sum(observed), e = sum(exact), n = count  -> three arrays
    #   O, E, N of shape (customers, 4)  (unstack the cell, fill missing cells with 0,
    #   make sure all 4 cell columns exist in order 0,1,2,3)
    # rng = np.random.default_rng(seed); bootstrap in chunks of BOOT_CHUNK:
    #   w = rng.multinomial(len(O), np.full(len(O), 1.0 / len(O)), size=min(BOOT_CHUNK, n_boot - start)).astype(float)
    #   boot values = _did(w @ O, w @ N)
    # lo_999, lo_99, hi_99, hi_999 = np.nanpercentile(all boot values, [0.05, 0.5, 99.5, 99.95])
    # return {"sampled": _did(O.sum(0), N.sum(0)), "exact": _did(E.sum(0), N.sum(0)),
    #         "lo_99", "hi_99", "lo_999", "hi_999" (floats), "cell": int(N[:, 3].sum())}

def judge(kind: str, c: dict) -> dict
    # contains = c["lo_999"] <= c["exact"] <= c["hi_999"]
    # excludes_zero = not (c["lo_99"] <= 0.0 <= c["hi_99"])
    # decoy:            passed = not excludes_zero
    # pattern/observable: passed = contains and excludes_zero
    # return {"passed": bool, "contains_exact": bool, "excludes_zero": bool}

def recoverability(flagged: pd.DataFrame, n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict
    # for each CONTRASTS row: df = flagged[flagged[subset]] if subset else flagged
    #   c = contrast(df, cond, treat, observed, exact, n_boot, seed)
    #   results[name] = {"kind": kind, **c, **judge(kind, c)}       (dict keeps CONTRASTS order)

def public_report(results: dict) -> dict
    # for each name: {"kind", "passed", "contains_exact", "excludes_zero", "cell"} ONLY
    # (no effect sizes: this file may be shown publicly; the sizes stay sealed)
```

## Known pitfalls
- `history_exact` must consume random numbers exactly like `generate_history`: `history_offer(rng, ...)`
  then `draw_uniforms(rng)` for every message, even though the uniforms are not used.
- Convert numpy floats to Python `float` / `int` in returned dicts.
- `pd.DataFrame.unstack(..., fill_value=0)` then `reindex` so all 4 cells exist, even when a cell is
  empty for every customer.
- Run tests from the repo root so `spike` imports work.

## Rules
- Only create `spike/src/generator/effects.py`. Do not edit anything else.
- Use only pandas, numpy and the standard library. Type hints on every function. One-line docstrings.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike` and fix until both pass.
