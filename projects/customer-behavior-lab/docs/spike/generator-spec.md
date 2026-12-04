# Behavior generator and simulator spec (v0.4)

| | |
|---|---|
| Status | **Approved v0.3 (2026-11-29)**: G1–G7 approved; G7 changed to "now". **v0.4 amendment (section 14)**: recoverability rule and P6 strength, decided under G1. |
| Date | 2026-11-29 |
| Plan | PR-001 v4.4, section 3 (generator), 4.6 (decision engine), 4.7 (funnel), 4.9 (simulator), E2, E3, E7 |
| Sources | `docs/sources.md` (S1–S9). Every rule cites one, or is labeled **Assumption** or **Design choice** |
| v0.3 | v0.2 was rewritten after three Goldfish reviews; v0.3 adds the Monte Carlo simulator (section 10). Change log in section 13 |

**Labels:**
- **Sourced (S#):** follows a real published figure, and is tested against it.
- **Assumption:** plausible, but there is no public data. Shown as an assumption in the product.
- **Design choice:** a planted pattern. It exists so E2, E3 and E7 have right answers to score against.
  It is not a claim about real people.

---

## 1. What the synthetic layer is for (read this first)

**The hypothesis:** soft behavior (channel, timing, needs, clarity of the message) shapes whether a
customer accepts an offer, beyond what hard data shows.

**What the synthetic layer does:** it **demonstrates the method**. If soft behavior works the way we
assume, the system detects it, explains it, and picks better offers, channels and timing. This is
a proof of concept for the method, labeled as a demonstration.

**What it cannot do:** prove that the hypothesis holds for real customers. That needs **real soft
data from marketing** in a real pilot (plan, backlog: "Real-life pilot design"). The case study says
so in these words.

Two technical consequences:
1. **Synthetic soft data can never improve predictions of the real yes/no.** It is made from the hard
   attributes plus random noise, so it holds nothing about what real customers did. On real outcomes,
   the evidence comes from the **real-data** persona types (E4) and the 2010 challenge (E8).
2. **On synthetic outcomes, the size of the soft-data advantage is a dial we set:** the `noise_scale`
   (section 4). It is reported, and E3 is run at three settings (0.5, 1, 2), so nobody mistakes the
   dial for a discovery.

A **leak alarm** guards point 1: a forest on hard + soft features must not beat hard-only on the real
yes/no of the development block beyond its confidence range. If it does, a leak is assumed and the
build fails (section 8).

## 2. Scope for the spike

| In the spike (PR-1a) | Deferred to the engine (PR-1c) |
|---|---|
| 5,000 customers drawn from the 2008–09 development block (seed 0) | All 39,130 customers of 2008–09, and the scale test |
| Traits, pay calendar, a closed-form balance at the moment an offer is sent | A daily 365-day ledger |
| Randomized past messages with outcomes (the observable history) | Spending by category (S2), card vs. cash (S4), branch visits |
| The true response to 64 offer variants | Allowance-month pattern, contact fatigue, allowances paid in twelfths, detailed irregular income |
| Planted patterns P1–P4, P6, a call-back route, decoys, F1, F2 | Running on 2010 customers (only at E8) |
| Simulator pilot in Python (section 10) | The simulator in the browser |

The deferred items are realism the full product shows in customer cards. None of the spike
experiments need them.

## 3. Inputs, IDs, randomness and outputs (data contracts)

**Allowed inputs (enforced).** The generator's only entry point takes a frame built by
`select_inputs(raw)`:

| Column | From |
|---|---|
| `customer_id` | Row position in the raw CSV after `load_raw` (0-based). Stable, unique even for duplicate rows |
| `age`, `job`, `marital`, `education`, `default`, `housing`, `loan`, `previous`, `poutcome` | Raw columns, unchanged |
| `never_contacted` | `pdays == 999` |

Everything else (`y`, `duration`, `campaign`, `pdays`, `month`, `day_of_week`, `contact`, economic
indicators, `year`, `period`, `campaign_type`) is never passed in. **Test:** scrambling all of those
columns before `select_inputs` changes no output byte.

**No learned parameters.** All constants live in `sealed/params.json`. The generator loads that file
at run time, and its hash is written into the output metadata. **Test:** generating one customer
alone, or inside any batch, or with the input rows shuffled, gives identical output for that customer.

**Randomness.** One generator per customer and stream:
`np.random.default_rng(np.random.SeedSequence([20251129, customer_id, STREAM]))` (PCG64), with
`STREAM` = 1 traits, 2 calendar, 3 history, 4 offer responses. Each stream is independent, so adding a
later brief never changes earlier outputs.

**Outputs** (folder `generated/<run_id>/`, gzip CSV + JSON; no new libraries):

| File | One row per | Columns (type) |
|---|---|---|
| `traits.csv.gz` | customer | `customer_id` int · `income_eur` float (net €/month) · `pay_calendar` str {salary, pension, irregular, transfer, benefit} · `payday_dom` int 1–31 or empty · `buffer_months` float ≥0 · `digital` bool · `literacy` float 0–1 · `liquidity_need` float 0–1 · `trust` float 0–1 · `active_hours` str {morning, evening} · `app_logins_month` float ≥0 |
| `history.csv.gz` | customer × past message (16 each) | `customer_id` · `msg_id` 0–15 · `send_date` date · `channel` · `clarity` · `lock_in_months` · `rate_pct` · `timing` · `opened` bool · `opened_late` bool · `accepted` bool |
| `responses.csv.gz` | customer × offer variant (64 each) | `customer_id` · `offer_id` · `p_read` · `p_understand` · `p_fit` · `p_decide` · `p_accept` (floats 0–1) · `read_state` str {none, partial, full, late} · `via_callback` bool · `accepted` bool · `reason_codes` str (pipe-joined) |
| `meta.json` | run | `synthetic: true`, `params_sha256`, `noise_scale`, `n_customers`, `global_seed`, generator version |

The `synthetic: true` flag is carried once per run in `meta.json`. **Test:** every loader refuses a
generated table whose `meta.json` lacks it.

**What the models may see.** This split decides whether E2 and E3 mean anything:

| Observable (a bank could know it) | Hidden truth (sealed, never a model input) |
|---|---|
| All allowed hard inputs and the persona-type membership | `buffer_months`, `literacy`, `liquidity_need`, `trust`, `digital` |
| `income_eur`, `pay_calendar`, `payday_dom` (the bank sees deposits) | All `p_*` columns, `read_state`, `via_callback`, `reason_codes` |
| `app_logins_month` (proxy for `digital`) | Everything in `sealed/` |
| Days to payday and balance ratio at send time (section 5) | |
| `history.csv.gz`: what was sent, `opened`, `opened_late`, `accepted` | |

## 4. Hidden traits (one set per customer)

`noise_scale` (default 1) multiplies every noise term. `z_inc = ln(income_eur / 1200)`.

| Trait | Formula | Label |
|---|---|---|
| **Gross pay, employees** | Log-normal with σ = 0.3, mean = the S8 figure for the job: `admin.` 1,198 · `blue-collar` 1,085 · `management` 3,543 · `entrepreneur` 3,543 · `services` 1,014 · `technician` 1,723 · `housemaid` 929 · `self-employed` and `unknown` 1,479 | S8; mapping for entrepreneur, self-employed and unknown **Assumption** |
| **Net income** | Gross × 0.75 (income tax and 11% social security). 2022 pay used for 2025 with no uprating | **Assumption** |
| Retirees | Pension, log-normal with median €462 and mean €645 (σ = 0.817) | S9 |
| Students | Uniform €150–€500, family transfers | **Assumption** |
| Unemployed | Benefit of 65% of €1,479 gross, × 0.75 | **Assumption** (simplified rule) |
| **Pay calendar** | `salary`: employees, except 30% of `services` and `housemaid`. `irregular`: `self-employed`, `entrepreneur`, and those 30%. `pension`: `retired`. `transfer`: `student`. `benefit`: `unemployed` | S5, S6; split **Assumption** |
| **Payday** | `salary`: day 25–28, uniform; moved to the last working day before it if it falls on a weekend. `pension`: day 8. `benefit`: day 10. `transfer`: day 1–5. `irregular`: no payday | S5, S6 for the calendar; exact days **Assumption** |
| **Savings buffer** (months) | `exp(ln 1.5 + 0.5·z_inc + 0.02·(age − 40) − 0.4·[loan] − 0.4·[default unknown] + 0.6·noise·ε)` | **Assumption** |
| **Digital** | Bernoulli with the S3 2025 share for the age band: 17–24 62% · 25–34 87% · 35–44 85% · 45–54 76% · 55–64 56% · 65–74 29% · 75+ 15%. Internet-banking use stands in for app use | S3; 75+ and the stand-in **Assumption** |
| **Financial literacy** | `clip(0.63 + edu + agec + 0.05·z_inc + 0.15·noise·ε, 0, 1)`. edu: university +0.12, professional course +0.05, high school 0, basic 9y −0.05, basic 6y −0.08, basic 4y −0.12, illiterate −0.30, unknown −0.05. agec: under 30 −0.05, 30–59 +0.03, 60+ −0.06 | S9 for direction; values **Assumption** |
| **Liquidity need** | `sigmoid(−1 + 1.5·[buffer < 1] + 1.0·[loan] + 1.0·[irregular] + 0.8·noise·ε)` | **Assumption** |
| **Trust** | `clip(0.5 + 0.3·[poutcome success] − 0.15·[poutcome failure] + 0.1·noise·ε, 0, 1)` | **Assumption** |
| **Active hours** | `evening` for salary, irregular and transfer customers; `morning` for pension and benefit customers | **Assumption** |
| **App logins** (observable) | Mean of 9 monthly Poisson draws: rate 6 if digital, 0.3 if not | **Assumption** |

Noise draws are standard normal ε from the customer's trait stream, one per trait. The realized R²
of each trait on the hard inputs is reported for every run.

## 5. The moment an offer arrives (closed form, no daily ledger)

- **Reference month:** October 2025, used for all 64 offer variants.
- **Send date:** `before_payday` is 3 days before the October payday. `after_payday` is 2 days after it.
  For irregular earners, there is no payday: the dates are 12 and 17 October, and P1 never applies.
- **Monthly spending:** `0.95 × income_eur`.
- **Balance ratio at send date:** `buffer_months + max(0, 1 − days_since_payday / 30)`, in months of
  spending. For irregular earners: `buffer_months + 0.5`.
- **Balance in €:** `balance_ratio × monthly spending`.
- **Send hour:** app, SMS and email go at 19:00; calls at 10:00.

## 6. The true response to an offer

**Offer variants** (`offers.json`, 64 in total: 2 × 2 × 2 × 2 × 4):

| Field | Values |
|---|---|
| `rate_pct` | 2.0 (standard) · 3.0 (clearly better). Reference rate 2.0 | **Assumption**, to verify against Banco de Portugal 2025 deposit rates |
| `clarity` | plain · jargon |
| `lock_in_months` | 3 · 12 |
| `timing` | before_payday · after_payday |
| `channel` | app · sms · email · call |
| fixed | fees €0, minimum amount €500 |

**Each probability is a pure function** of the customer's state and the offer, so it can be tested
without randomness. Every effect is added on the **logit** scale, so effects combine cleanly and no
probability goes above 1.

| Stage | Logit | Notes |
|---|---|---|
| **Read** `p_read` | `a_read + channel_fit[digital][channel] + hour_fit[active_hours][channel] + P1_read` | P4 lives in the two fit tables |
| **Understand** `p_understand` | `a_und − jargon_penalty·[jargon] − P2·[jargon and literacy < 0.4]`, with the jargon terms halved when `trust ≥ 0.7` (P6) | |
| **Fit** `p_fit` | `a_fit − P3·[lock-in 12 and liquidity_need > 0.6]`. If balance € < minimum amount: `p_fit = 0.02` | Reason codes `dealbreaker_lockin`, `below_minimum` |
| **Decide** `p_decide` | `a_dec + b_rate·(rate − 2.0) + b_trust·(trust − 0.5) + P1_decide` | Base has **no** job or age terms, so no knowledge of the real yes-rates leaks in |

`P1_read` and `P1_decide` apply only when `buffer_months < 1`, the customer has a loan (`loan = yes`)
and the offer is sent before payday. They take a smaller positive value after payday.

**Drawing the outcome (common random numbers).** For each customer, one set of uniform numbers is
drawn per stage from stream 4 and reused for **all 64 variants**. So two variants differ only where the
offer differs. This is what makes "a better offer never lowers acceptance" testable.

1. **Read state:** `u1 < p_read × 0.75` → full; `< p_read` → partial (first line only); otherwise,
   with probability 0.10 → late (read 2 days later, and P1 is re-checked at the new date); otherwise none.
2. **Understand:** a full or late read uses `p_understand`. A partial read uses 0.5, unless the rate is
   3.0, in which case 0.75: **a strong rate in the first line can carry an average message.** The funnel
   model has no such mechanism.
3. **Fit**, then **Decide**, each against its own uniform number.
4. **Call-back:** a customer who did **not** read a non-call message, and has `trust ≥ 0.7`, calls the
   bank with probability 0.08 and then decides as if they had read it in full. This breaks the funnel's
   "not read → no" gate on purpose.
5. **Noise:** with probability 0.10, the outcome is replaced by a fresh draw at 10%.

`p_accept` is the exact probability of the whole process, computed in closed form. The
**known answer for each planted pattern** is computed by the generator itself: the same customers and
the same random numbers, with only the pattern's condition switched off. The result is the effect on
acceptance in percentage points, stored in `sealed/known_effects.json`. E2 and E7 are scored against
those numbers, not against the parameters.

## 7. Planted patterns, decoys and stereotypes

Effect sizes are in `sealed/params.json`, not here, so this document can't leak them into persona
prompts. Directions only:

| # | Pattern (Design choice) | Observable signal a model or persona could use |
|---|---|---|
| P1 | Low buffer + loan → reads and accepts far less just before payday, a little more just after | `loan`, payday timing, balance ratio |
| P2 | Low literacy → rejects jargon, accepts the same offer in plain words | `education`, age, history by clarity |
| P3 | High liquidity need → rejects a 12-month lock-in, accepts 3 months | `loan`, balance ratio, irregular pay, history by lock-in |
| P4 | Digital customers read app and SMS in the evening; others answer morning calls and rarely open email | Age, `app_logins_month`, history by channel |
| P6 | Previous success → a jargon-heavy message still works | `poutcome`, history by clarity |
| CB | Call-back route: trusting non-readers sometimes call and accept | `poutcome`, history (accepted without opening) |
| D1 | **Decoy:** marital status has no effect on anything | — |
| D2 | **Decoy:** a housing loan (`housing = yes`) has no effect on lock-in response; only a personal loan does | — |

**Stereotypes the data must contradict:**
- **F1 (synthetic):** "Retirees never use the app." About 29% of 65–74s are digital (S3). The test:
  among digital customers, the app read rate of 65–74s is within 5 points of 25–54s.
- **F2 (real):** "Students are poor prospects for savings products." In the cleaned real 2008–09
  **development block**, students say yes **24.5%** of the time (531 students), against a 9.1% base
  rate. This rests on the job itself, not on a persona type (revised 2026-11-30, after the persona
  types became 10, with no student type).

**History design (so the patterns can be found).** Each customer has 16 past messages, sent on random
dates from January to September 2025. Their rate, clarity, lock-in, timing and channel are drawn
**uniformly and independently of the customer's traits**, so channel effects are not confused with
who got which channel. The October variants never appear in the history. With 5,000 customers that
is 80,000 messages. The smallest planted cell (P6: previous success × low literacy × jargon) is
expected to hold about 250 messages. The build fails if any planted cell has fewer than 100.

**Sealing.**
- `sealed/` holds `params.json` and `known_effects.json`. Only the generator reads it.
- The future persona pipeline (package `persona/`) must never import the generator package or open
  anything under `sealed/`. A static import-graph test enforces this.
- Persona prompt templates and the **aggregate catalogue** are frozen and committed before any
  generation. The catalogue covers every observable attribute × every offer attribute × timing,
  including the decoys. So personas see the same generic table whether or not a pattern exists.
- E2 is scored on **precision** (no claimed effects for D1, D2) as well as recall.
- The case study states that the author of the prompts knew the patterns.

## 8. Checks that fail the build

**Sanity and logic:**
- Retirees have only pensions, students only transfers, the unemployed only benefits.
- `p_accept` never decreases when the rate goes from 2.0 to 3.0, everything else equal (tested on a
  grid of customer states). A plain message never lowers `p_accept` against jargon.
- The sampled outcome follows `p_accept`: across all customers, the mean of `accepted` is within the
  95% range of the mean `p_accept`.

**Match the sources** (tested on 200,000 simulated customers per group, so chance can't fail it):

| Check | Tolerance |
|---|---|
| Digital share by age band (S3, 2025) | ±1 percentage point |
| Mean gross pay by job (S8) | ±2% |
| Median and mean pension (S9) | ±2% |

**Planted patterns are recoverable, and only with soft data:** logistic regression on the history with
the hidden condition × treatment interaction.
- (a) With the true hidden condition, the estimate is within ±50% of the known effect, and its 95%
  range excludes 0.
- (b) With observable signals only, it has the right sign at p < 0.01.
- (c) With hard attributes only, P1 and P4 are **not** recoverable.
- The decoys D1 and D2 show no effect: their 95% range includes 0.

**Leak alarm (section 1):** on the real development block, a forest on hard + soft features does
not beat hard-only. The AUC difference's 95% range must include 0.

## 9. What changes in E3 (needs your approval: plan change)

To stop the funnel from winning by construction, E3 compares four models on synthetic outcomes:
1. Forest on hard data.
2. Forest on hard + soft + offer features: the **same information the funnel gets**.
3. Stacking on the same features.
4. The funnel.

Rule, fixed before running:
- The funnel "adds value through its structure" only if it beats model 2 beyond the 95% range.
- Otherwise the finding is stated plainly: the value comes from the soft data, not from the funnel's
  structure.
- The funnel's selling point then becomes **explainability**: where customers are lost, and why.

Also dropped from the plan: "the term-deposit offer also checked on real outcomes" (E7). Comparing a
synthetic outcome with the real one invites tuning the generator until they match, which is learning
from the answer.

## 10. The simulator: the funnel run many times (Monte Carlo)

**Two different things, never mixed:**

| | The "true world" (sections 4–7) | The simulator (this section) |
|---|---|---|
| What it is | The sealed generator: one fixed, hidden version of how customers behave | The product's planning tool: what **we believe** about behavior, run many times |
| Who uses it | The tests (E2, E3, E7) as the right answers | The PM or marketer in the demo, and the funnel in E3 |
| Behavior rules | Fixed values in `sealed/params.json` | **Ranges** per persona type: a default plus low and high values, editable |
| Reads `sealed/`? | Yes | **Never** (import-graph test, as for the persona pipeline) |

**How one simulation works**, for one persona type and one offer:
```
stage 1-2  the type's behavior rules (read, understand, fit), each drawn from its range
stage 3    the calibrated random forest probability for the type's customers, from one of
           20 bootstrap forests (scenario s uses forest s mod 20)
           (stage 3 from the forest, stages 1-2 from behavior: nothing counted twice)
repeat     S scenarios (default 200), each a fresh draw of every behavior rule from its range
```

**Two kinds of noise, reduced in two ways:**
- **Chance:** the same rules with different coin flips. Inside a scenario, each stage's probability is
  computed exactly, which is what infinite coin flips would give. Where a count is shown ("yes out of
  1,000 contacts"), it is drawn from a binomial, and its spread is shown.
- **Uncertainty about the rules:** handled by the S scenarios.
- **Uncertainty in what the history says:** handled by the 20 bootstrap forests, each trained on a
  different resample of customers.
- The spread across scenarios therefore covers both behavior and history: it is the honest range of
  the answer.

**Where the default ranges come from**, each labeled:
- Sources (S1–S9) where they exist.
- Estimates per persona type from the **observable** history (section 3): read rate by channel,
  acceptance by clarity, by lock-in and by timing. Each is shown with its confidence range, and the
  range is widened to at least ±50% of the effect if the data is thin.
- **Assumption** ranges where neither exists.
- In the demo, a marketer can widen, narrow or move any range and rerun. Changed ranges are marked
  "user belief".

**What sticks.** For each persona type, the simulator compares channels, timings and offer variants in
every scenario. A recommendation's **win rate** is the share of scenarios where it is the best choice.

| Win rate | Label |
|---|---|
| 80% or more | **Robust**: holds whatever the uncertain rules turn out to be |
| 50–80% | **Leaning** |
| under 50% | **Depends on assumptions**, shown with the one or two rules that swing it most |

**Which assumption matters most:** for each rule, how much the expected acceptance moves between the low
and high end of its range, with the other rules at random. Rules are ranked by that swing. The top
ones are what marketing should measure first in a real pilot.

**Checks that fail the build:**
- **Convergence:** if every range is collapsed to the sealed true values, the simulator's expected
  acceptance per type and offer matches the true world within 1 percentage point.
- **Ranges matter:** with all ranges collapsed to single values, every win rate is 0% or 100%.
- **What sticks is right** (pass rule fixed before running): with the default ranges, at least 90% of
  "Robust" recommendations are also the best choice in the sealed true world. A "Robust" label that is
  often wrong would be worse than no label.
- **Scale:** 12 types × 64 offers × 200 scenarios runs in the browser in under 2 seconds (static site,
  no server).

## 11. How it gets built (coder briefs, tests first)

| Brief | What |
|---|---|
| B-004 | `select_inputs`, seeding, `sealed/params.json` loader, `meta.json`; traits and pay calendar; source-match tests, the input-scramble test and the batch-invariance test |
| B-005 | `offers.json` and the pure probability functions; monotonicity tests and unit tests per pattern on hand-built customer states |
| B-006 | History and offer sampling with common random numbers; the call-back and noise steps; `responses.csv.gz`; the known-effects calculation |
| B-007 | Recoverability tests, the leak alarm and the command-line run on the 5,000-customer spike sample |
| B-008 | Tuned, calibrated random forest on the development block (rule: `docs/spike/forest-tuning-rule.md`); its probability feeds the simulator's decide stage |
| B-009 | Simulator pilot in Python: ranges per type from the observable history, S scenarios, win rates, swing ranking; the convergence, ranges-matter and "what sticks is right" checks. The browser version is built in PR-1c |

As before, each brief gets exact constants, signatures, a pitfalls list, tests and a reference written
first and checked against the reference, then the local coder, then judging of the full output.

## 12. Decisions for you

| # | Question | My recommendation |
|---|---|---|
| G1 | Effect sizes in `sealed/params.json` (I'll show them to you in chat; they stay out of this doc) | Approve; the recoverability check tells us if one is too weak |
| G2 | Keep F1 (synthetic) and F2 (real) | **Yes** |
| G3 | Persona types stay the 12 found in the **real** data; soft behavior is summarized per type | **Yes**: it keeps real and synthetic separate |
| G4 | Spike scope cut (section 2): no daily ledger, spending categories, cash or branch until PR-1c | **Yes**: none of the spike experiments use them |
| G5 | E3 compares the funnel with a forest given the same information, and the E7 real-outcome check is dropped (section 9) | **Yes**: otherwise E3 is rigged |
| G6 | Simulator defaults: 200 scenarios; "Robust" at an 80% win rate; ranges at least ±50% of the effect when data is thin | **Yes**; all three are visible and editable in the demo |
| G7 | Also vary the hard-data model (bootstrap forests) in the simulator | **Approved: now.** 20 bootstrap forests, one per scenario draw (forest rule, amendment 1) |

## 13. Change log

- **v0.3 approved (2026-11-29):** G1–G7 approved. G7 changed from "later" to "now": 20 bootstrap forests in
  the simulator. Forest tuning raised to 100 combinations × 3 repeats of 5-fold.

- **v0.3:** added the Monte Carlo simulator (section 10), from your framing: the forest's probability plus
  persona-type behavior rules, run many times, to see what sticks. Added briefs B-008 (tuned forest, needed by the simulator)
  and B-009 (simulator pilot), and decisions G6 and G7.

- **v0.2:**
  - Added section 1, on what synthetic data can and cannot prove, plus the leak alarm.
  - Added data contracts and seeding, enforced allowed inputs, and the observable vs. hidden split.
  - Every trait now has a formula.
  - The offer model is now logit-scale pure functions with common random numbers.
  - The known answers are now counterfactual effects.
  - History is randomized, and decoys and precision scoring were added.
  - Sealing is stronger.
  - The source tests now use large simulated groups.
  - Added a rate dimension, a payday-relative send date and the call-back route.
  - Scope cut to a 5,000-customer spike.
  - Fixed: mortgage double counting, the loan day, students' "part-time work", and the fifths based
    on population quantiles.
  - Removed: risk attitude (it was covered by liquidity need), the allowance-month pattern and fatigue
    (both deferred).
- **v0.1:** first draft.

## 14. Amendment v0.4 — 2026-11-29, after the generator was built, before any persona or model saw data

Decided under G1 ("the recoverability check tells us if one is too weak"). The original sections stay
as written; this section overrides them where they differ.

**1. What "the known answer" means for recoverability (overrides section 8, "Planted patterns are
recoverable").** The first prototype compared the history contrast with the switch-off effect of
each parameter. These are different quantities. P1 is the example: what the history shows also
includes low balances falling under the €500 minimum before payday. So there are now two known
answers, both computed by the generator from the formulas, never estimated:
- **Switch-off effect:** the change in `p_accept` when only that pattern's parameter is set to zero,
  with the same customers. Used for **E7**.
- **Observable contrast:** the exact expected value of the same comparison the test makes on the
  history. This is a difference-in-differences of acceptance (or opening, for P4): condition ×
  treatment. It is computed by replaying the seeded history draws through `p_accept`. Used for the
  recoverability check and for **E2**.

**2. The recoverability check, as pre-registered now:**
- **Sample:** the full 2008–09 development block (31,304 customers, 500,864 messages). It replaces
  the 5,000-customer sample everywhere in the spike, because the small planted cells need the data
  and generation takes seconds.
- **Ranges:** customer bootstrap, 1,000 resamples.
- **Sampler matches the exact value:** the 99.9% range contains the exact observable contrast. This
  is a correctness check, so false alarms are costly. The sampler is also verified directly against
  `p_accept` with fresh draws: 2 million draws for the hardest case.
- **The pattern is real:** the 99% range excludes 0.
- **Findable from observable data:** the same contrast using only signals a bank could see. P1 uses
  `loan` × timing, P2 basic education × jargon, P3 loan or irregular pay × 12 months, P4 fewer than 2
  app logins a month × call. The 99% range must exclude 0. A pattern that fails this is reported as
  **"real but not visible in the data"**, and E2 does not score personas on it.
- **Decoys D1 and D2:** the 99% range includes 0.
- **Dropped:** the old check (c), "not recoverable from hard attributes alone". Age predicts digital
  use, so hard data does carry part of P4, and that is realistic. The fair comparison of hard vs.
  soft data is E3's job.
- **Disclosed:** the 99.9% / 99% levels were set after a 95% check failed **by chance**. P3 under
  the official seed fell 0.01 points outside the range; under seeds 1 and 2, and in a direct
  2-million-draw test, there was no bias. Seven checks at 95% would fail by luck about 30% of the time.

**3. P6 made findable in principle (parameter change, before any persona exists).** In the first
version, almost only past-campaign successes had trust ≥ 0.7. That left 17 low-literacy, trusting
customers in 5,000, too few for any method.
- **Trust noise:** 0.1 → 0.2. Trust now varies between people beyond the last campaign, which is
  also more realistic.
- **P6 jargon multiplier:** 0.5 → 0.2.
- **Result on the full block:** P6's exact contrast is +3.5 points, and its 99% range excludes 0.
- **Not findable from observable data:** trust has no observable proxy, so P6 is the example of a
  real driver that bank data cannot show. That is the reason the simulator treats behavior as ranges.

**4. Briefs, renumbered:**

| Brief | What |
|---|---|
| B-007 | Switch-off effects, exact observable contrasts, the bootstrap, and the recoverability report |
| B-008 | The leak alarm (real outcomes) and the command-line run that writes `generated/<run_id>/` |
| B-009 | The tuned, calibrated random forest and the 20 bootstrap forests (rule: `docs/spike/forest-tuning-rule.md`) |
| B-010 | The simulator pilot (section 10) |

## 15. Amendment v0.5: section 10 superseded (approved 2026-11-30)

Section 10 is replaced by `docs/spike/simulator-design.md` v0.2, approved by the user on 2026-11-30
(S1–S4). Disclosed changes:

- **Split (S1):** decision A (how to contact a type) uses synthetic history only; decision B (whom to
  contact) uses the real forest. The forest's per-type probability cancels out of decision A, so
  section 10's stage 3 never drove those comparisons.
- **Checks (S2):** "Convergence within 1 point" is replaced by a structural check and an estimation
  check. The original could not pass for a known reason (an average of products is not a product of
  averages), so this is disclosed as a change, not a fix after a failure: it was never run.
  "Ranges matter" is dropped.
- **Labels (S3):** win rate is replaced by expected regret and P(within δ of best), δ = 1 point.
- **Forest (S4):** standardized to `contact = cellular`, `campaign_type = mass` (amended the same day
  from `targeted`, which rests on 7% of calls; targeted is kept as a sensitivity).

## 16. Amendment v0.6: the answer key follows the research (approved 2026-11-30)

**Why.** The AI-persona pilots compared AI gate decisions with this synthetic world. Global research
(`docs/research/money-behaviour.md`) then showed that the synthetic world itself is too optimistic about reading bank
messages and about money ("no deal-breaker"). The user approved correcting it. **Disclosed:** the targets below come
from the research only, were fixed before tuning, and no AI result was used to set them. The parameters were then
tuned to hit the targets on a 3,000-customer sample.

| Gate | v0.5 | Target (source) | v0.6 parameters | Result |
|---|---|---|---|---|
| Read SMS | 68% | 40–60% (no credible source for higher; vendor ~55%) | `read.a_read` 0.0 → −0.8 | 52% |
| Open email | 50% | 20–31% (finance email benchmarks) | `channel_fit.*.email` −0.4 more | 29% |
| Read app push | 67% | no good source | (same shift) | 54%, **assumption** |
| Answer a call | 39% | 19% answer unknown numbers (Pew 2020); a bank is a known caller | (same shift) | 27% |
| No deal-breaker | ~82% before the lock-in rule | 55–65% on average; lower for indebted and low-buffer households (PT 2023 survey, SHED, FCA) | `fit.a_fit` 1.5 → 1.0; new `fit.debt_penalty` 0.8 (personal loan = yes, real field); new `fit.thin_buffer_penalty` 0.8 (buffer < 1 month) | 63% average; 43% with a personal loan; 51% thin buffer; 73% neither |
| **Inertia (new gate)** | none | "can't be bothered": 84% of PT savers leave savings in the current account; no per-offer figure | new `inertia.a_inertia` = logit(0.70) | 70%, **assumption** |

**The inertia gate** sits after fit and before the decision: a customer who read, understood and has no deal-breaker
still acts only with probability `sigmoid(a_inertia)`. Reason code `inertia`. In the closed form, `p_accept` gains the
factor on every path that reaches the decision.

**Consequences:** generated data moves to `spike-v0.7`; every generator check (planted patterns, decoys, recoverability)
is re-run and must still pass; the leak alarm too. The sealed parameter file becomes v0.6. The AI-persona scoring (E2,
E7) uses v0.6 only.

## 17. Amendment v0.6b: 32 past messages per customer (approved 2026-11-30)

**What happened.** With the v0.6 rates, acceptance in the history roughly halved (8.6% → 4.4%). Every estimate still
contained its exact value (the generator is correct), but three small planted effects no longer cleared the 99% bar
with 16 messages per customer: P6 (a real-pattern check, which must pass), P1 and P2 from bank-visible data.

**Change (user decision, option A of three).** The history has **32 messages per customer** (about 3.5 bank messages a
month over 9 months), raising statistical power without changing any planted effect. Rejected: making the planted
effects stronger (tuning a test after it failed), and keeping 16 (P6 fails).

**Result on the full development block:** P1–P4 and P6 real; P1, P3 and P4 visible from bank data; both decoys silent;
leak alarm quiet. **P2 is real but not visible in the data**: at realistic response rates, a bank can't see from
education alone who is confused by jargon. As the rule in section 14 already says, it is reported with that label and
E2 does not score personas on it. (The AI persona judges comprehension from the actual wording, which is where it adds
value.)

**The generator script now follows that rule:** a bank-visible check that contains its exact value but whose range
includes zero is reported as "real but not visible in the data" instead of failing the build. A wrong estimate, a
pattern check, a decoy or the leak alarm still fails it. Every check also gets a plain verdict in the public report.

## 18. Amendment v0.7: financial background (approved 2026-11-30, F1–F4)

Strategy: `docs/spike/financial-background.md`. New attributes come from the real fields; their random numbers use a
**new stream** (`finance`), so every existing trait draw is unchanged. All amounts and coefficients below are
**assumptions** unless a source is named (no Portuguese source was found for card ownership or revolving).

| Attribute | Formula (z_inc = ln(income / 1200); σ(x) = 1 / (1 + e^−x)) |
|---|---|
| Literacy (changed) | as before **+ job term**: management +0.08, admin. +0.04, technician +0.04, entrepreneur +0.03, self-employed +0.02, services −0.03, blue-collar −0.05, housemaid −0.06, unemployed −0.03, student / retired / unknown 0 |
| Mortgage payment | if housing = yes: income × exp(ln 0.22 + 0.3·ε) |
| Personal-loan payment | if loan = yes: income × exp(ln 0.08 + 0.4·ε); mortgage + personal capped at 50% of income (Banco de Portugal's debt-service limit, 2018) |
| Credit card | P = σ(−0.3 + 1.0·z_inc + age term), age term: under 25 −0.5, 25–64 +0.4, 65+ −0.8 |
| Revolving (carries a balance) | if card: P = σ(−0.6 − 5.0·(literacy − 0.6) + 0.03·(40 − age)) |
| Card utilisation | if revolving: clip(0.35 + 0.8·(0.6 − literacy) + 0.15·ε, 0.05, 1); balance = utilisation × 1.5 × income; minimum payment 5% of the balance |
| Debt-to-income ("squeeze") | (mortgage + personal loan + card minimum payment) / income; column `debt_to_income` |
| Late payments, last 12 months | Poisson(exp(−2.3 + 1.8·[revolving] + 2.0·max(0, squeeze − 0.4) + 0.8·[default unknown] + 2.0·[default yes] + 2.0·(0.5 − literacy))) |
| Savings buffer (changed) | as before **− 0.8·[revolving] − 1.0·max(0, squeeze − 0.3)** inside the exponent |
| Why short (hidden label) | short = buffer < 1 month; structural = squeeze > 0.4 or income < EUR 700; behavioural = revolving and ≥ 1 late payment; label none / structural / behavioural / both |

**Answer key.** Deposit fit: as v0.6 **− 0.3 per late payment** (up to 3). **Debt consolidation (new):** relevant only
with two or more debts (housing loan, personal loan, revolving card), otherwise fit 0.02; understanding as for
deposits (literacy × wording); interest P = σ(−1.0 + 2.0·min(squeeze, 1) + 1.0·[revolving] + 0.5·[any late payment]).

**P7 (new planted pattern, checked in the answer key's functions):** at the same income, a behavioural overspender
(revolving, late payments, low squeeze) is more interested in consolidation than a careful squeezed customer, and both
fit deposits worse than a solvent customer.

**Tuned for plausibility before any result (disclosed):** the first draft gave flat loan payments (EUR 330 mortgage on a
EUR 473 pension: 40% of retirees over 40% debt-to-income, 25–30% of retirees and students late) and too few
overspenders (3%). Payments became shares of income with the 50% cap; the revolving links became 1.8 (late payments) and
−0.8 (savings). Result on the development block: card 46%, revolving 14%, at least one late payment 15% (managers 8%,
manual workers 19%; unknown default 22%, known default 50%); short of money: structural 15%, behavioural 4%, both 2%.
The new random numbers use stream `finance` (generator 0.4.0); income, payday and every other trait are unchanged.

Every existing check and the leak alarm must still pass after regeneration (world v0.8).

## 19. Amendment v0.8: caution tier and CRM notes (approved 2026-11-30)

Strategy: `docs/spike/financial-background.md` sections 8–10. New random streams `caution` (6) and `notes` (7), so every
existing draw is unchanged. Values are **assumptions** unless a source is named; directions follow the research.

**Caution score** c (higher = more cautious), hidden truth:
generation (under 25 −1.0, 25–34 −0.5, 35–44 0, 45–54 +0.4, 55–64 +0.8, 65+ +1.4) + persona-type tilt from the real
fields that define the types (retired +0.4; blue-collar or housemaid aged 45+ +0.2; single university graduates under 35
−0.2) − 0.6·[previous campaign success] − 0.8·[revolving and utilisation > 0.5] + 0.3·[savings < 0.5 months] +
0.3·[late payments ≥ 2] + 0.4·ε. Tiers: ≤ −1.0 impulsive, ≤ −0.3 open, ≤ 0.4 balanced, ≤ 1.2 cautious, above that
ultra cautious. The persona sees the tier computed **without ε** (`caution_visible`).

*Corrected before any code (disclosed):* the draft used "accepted an offer in the message history", which is circular
(the history is generated from caution), and counted previous responders twice (type tilt and success term). Both are
replaced as above; the type tilt uses the defining real fields, so the generator doesn't depend on the clustering.

**Answer key:** deposit fit logit − 0.4·c; decision logit − 0.5·c; consolidation interest logit − 0.5·c (the relevance
rule stays). A balance below the minimum stays a near-certain no.

**CRM notes** (bank-held text; template-based, seeded, never written by an AI):
- Number per customer: Poisson(2.0), at most 5. Each note is, independently: **informative** (50%): a cue drawn from a
  category the customer truly belongs to; **neutral** (40%): routine service; **misleading** (10%): a cue from a
  category the customer does *not* belong to.
- Categories and when a customer belongs to them: **structural** (debt-to-income > 0.4 or income < EUR 700),
  **behavioural** (revolving with ≥ 1 late payment), **upcoming expense** (liquidity need > 0.6, the hidden trait
  behind the 12-month lock-in deal-breaker), **cautious** (tier cautious or ultra), **open** (tier open or impulsive).
  A customer in no category gets a neutral note instead of an informative one.
- Each category has 4–6 paraphrases written in CRM shorthand, with indirect cues rather than labels (e.g. structural:
  "Cust asked to move DD to after the 28th", "Mentioned overtime cut since spring"; behavioural: "Requested card limit
  increase, 2nd time this yr", "Disputed late fee on card"; upcoming expense: "Asked about early withdrawal rules, car
  needs work"; cautious: "Asked if deposits are covered by the guarantee fund"; open: "Asked about the new savings
  goals in the app"). The full list lives in `sealed/params.json`.
- Output: `notes.csv.gz` (customer_id, note_id, text) and, sealed, the source of each note (category, informative /
  neutral / misleading).

**Checks:** every existing check and the leak alarm (notes and caution must not improve prediction of the real
2008–09 yes/no); tier shares by age go the research direction; notes per customer and the informative share match the
rates above within sampling error.
