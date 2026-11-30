# Brief B-007b: contrasts, bootstrap and the recoverability report

## Goal
**Add** to the existing `spike/src/generator/effects.py` (keep everything already in it): the constants
and the six functions below. All tests in `spike/tests/` must pass (the new tests are in
`spike/tests/test_generator_effects_b.py`). Do not edit tests.

## Files to read (only these; everything else you need is in this brief)
- `spike/tests/test_generator_effects_b.py`
- `spike/src/generator/effects.py` (the file you extend)
- **Do not open other source files, `docs/`, `sealed/` or `config/`.**

## What this does
A **contrast** is a difference-in-differences on the message history: condition × treatment, e.g.
"low literacy" × "jargon message". It is computed from the sampled outcomes and exactly from the
probabilities, with customer-level bootstrap ranges. Then each check passes or fails, and a public
report keeps only pass/fail flags (no effect sizes).

## Constants to add (copy exactly)
```python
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
```

## Also fix (small)
The 13 private filter helpers near the top (`_exposed_p1`, `_offer_before_payday`, ... `_not_call`)
have no type hints or docstrings. Add both: customer filters are `(state: dict, params: dict) -> bool`,
offer filters are `(offer: dict) -> bool`, each with a one-line docstring. Do not change their logic.

## Functions to add (exact signatures)
```python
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
- Only edit `spike/src/generator/effects.py`: add the new code, and add hints and docstrings to the
  filter helpers. Do not change existing logic. Do not edit anything else.
- Use only pandas, numpy and the standard library. Type hints on every function. One-line docstrings.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike` and fix until both pass.
