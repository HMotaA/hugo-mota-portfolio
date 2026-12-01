# Simulator design (v0.2, approved)

| | |
|---|---|
| Status | **Approved by the user on 2026-11-30 (S1–S4 as recommended; S5 done).** Revised after a Goldfish design review (2 blockers, 7 majors), log in section 10 |
| Date | 2026-11-30 |
| Builds on | Spec v0.3/v0.4 section 10 (approved: G6, G7); forest rule; persona types (10, amendment 2) |

## 1. Two questions, two kinds of evidence (the key idea)

The simulator answers **two different decisions**, and they rest on different evidence. The product
must never blur them:

| Decision | Example output | Driven by | Status |
|---|---|---|---|
| **A. How to contact a type** (channel, timing, message content) | "For retirees: morning call beats app; plain beats jargon. Robust" | **Synthetic** message history only | A **demonstration** of the method; a real pilot replaces the history with marketing's logs |
| **B. Whom to contact** (which types are worth an offer at all) | "Previous responders and retirees clear the cost of a call; young manual workers don't" | The **real** forest probability per type, × the best contact plan from A | Real 2008–09 evidence, labeled with its date |

Why: the forest's probability is one number per type, so it multiplies every option for that type
equally and **cancels out of decision A**. Real data can only drive decision B. Every A
recommendation carries the line "decided by synthetic history; a real pilot replaces it".

## 2. Inputs (only what a bank could know)

| Input | Source | Real or synthetic |
|---|---|---|
| Persona-type membership probabilities per customer | LCA on the cleaned training block | Real |
| Forest probability per customer, **standardized**: predicted with `contact = cellular` and `campaign_type = mass` for everyone (S4 amendment, below), so it doesn't carry each type's campaign history or count phone reach | 20 left-out bootstrap forests | Real |
| Message history: 16 per customer, opened, opened late, accepted | Generator | Synthetic |

All statistics are **weighted by membership probability**, not by the main type alone. It never
reads `sealed/` or hidden traits (import-graph test).

## 3. Decision A model (synthetic, validated)

For type t and offer o (channel c, timing τ, clarity k, lock-in ℓ, rate r):

```
A_t(o) = R_t(c, τ) · S_t(c, τ, k, ℓ, r)  +  (1 − R_t(c, τ)) · B_t(c)
          opened      yes-rate if opened       not opened    yes without opening (call-back)
```

- **R_t(c, τ):** the weighted share of type t's messages with that channel and timing that were opened.
- **S_t(c, τ, k, ℓ, r):** the yes-rate among opened messages. It's indexed by channel and timing too,
  so timing effects after opening (the payday window, the balance minimum) and channel × content
  interactions are kept. Thin cells are **shrunk** toward the coarser cell S_t(k, ℓ, r) with a
  Beta-binomial prior (strength m = 50 messages).
- **B_t(c):** the yes-rate among *unopened* messages: the call-back route.
- This replaces v0.1's "R × relative lift × forest". Decision A no longer uses the forest at all.

## 4. Ranges (the Monte Carlo)

Each scenario s = 1…200 draws every cell:
- **Estimation uncertainty:** Beta posteriors per cell, with the shrinkage prior above.
- **Model uncertainty:** an extra spread on the logit scale, set from the **structural check**
  (section 6.1), so the ranges also say "the model's shape may be off by this much".
- **Thin data:** an absolute floor of ±0.5 on the logit scale whenever a cell has fewer than 100
  effective messages. It doesn't depend on the observed effect.
- Denominators shared by several cells are drawn **once per type per scenario**, so they add no false
  noise to comparisons within a type.
- **User beliefs:** any cell can be overridden with a low–high range in the demo, labeled "user belief".

## 5. Outputs: decisions, not just win counts

- **Minimum meaningful difference δ = 1 percentage point** (pre-registered constant, editable in the demo).
- For each type and decision (channel, timing, clarity, lock-in): the best option's **expected regret**
  (the average shortfall against the scenario's best, in percentage points) and **P(within δ of best)**.
- **Labels:**
  - **Robust:** P(within δ) ≥ 80%.
  - **Leaning:** 50–80%.
  - **Depends on assumptions:** < 50%, shown with the top swing cells.
- Near-ties within δ are shown as **"equivalent"**, not as unstable.
- **Swing ranking** on the **decision**: how much each cell's 10th→90th percentile draw changes the
  regret of the chosen option. It says what a real pilot should measure first.
- **Decision B:** expected value per contact = best-plan acceptance × F_t × value of a yes − contact
  cost. The value and cost figures are illustrative PM inputs, labeled. F_t comes from the bootstrap
  forests, so its spread is real-data uncertainty. "Contact / don't" carries a win rate across
  scenarios.
- **Absolute P(yes) is shown as illustrative only:** "real 2008–09 level × synthetic contact plan".
  Relative effects and regret come first.

## 6. Checks (pre-registered, fail the build). Synthetic mode only for decision A

1. **Structural check** (does the model's *shape* fit?): fill every R, S and B cell with **exact**
   expected values from the sealed `p_*`, averaged over the type's customers (weighted). Then compare
   A_t(o) with the exact mean `p_accept` over those customers, for all October variants.
   - Report the bias per cell on the logit scale.
   - **Pass:** max |bias| ≤ 0.25 logit and mean |bias| ≤ 0.10.
   - The measured bias also sets the model-uncertainty spread in section 4.
2. **Estimation check** (do the ranges cover the truth?): within each type, for each contrast
   (channel, timing, clarity, lock-in, rate), compare the simulated contrast with the exact observable
   contrast from the sealed values.
   - **Pass:** the sign agrees in ≥ 95% of the contrasts whose true size is ≥ δ, and the 90% ranges
     cover the truth in 80–98% of all contrasts (neither overconfident nor uselessly wide).
3. **Labels are honest:** across all type × decision calls, the "Robust" calls are right (the truly
   best option, or within δ of it) ≥ 90% of the time. **At least 10 Robust calls are required**;
   otherwise the result is "no evidence", not a pass. Rate 3.0 vs 2.0 is excluded (it always wins).
   Calibration by label is reported.
4. **No sealed or hidden input**, by import-graph test.
5. **Python budget:** all types × 64 offers × 200 scenarios in under 2 s, vectorized. The browser
   budget is checked in PR-1c.

Decision B can't be validated against anything in the spike: it uses real outcomes, so its only test
is the locked 2010 challenge (E8). The case study says so.

## 7. What it can't say (case study text)

- Decision A rests on **synthetic** history. It demonstrates the method; a real pilot replaces it.
- Decision B rests on real 2008–09 calls, standardized to one channel and campaign type. It isn't a
  forecast for 2025.
- The model is a funnel by type. Interactions finer than type × channel × timing × content can't be
  represented, and individual customers deviate from their type.

## 8. Build plan (briefs, tests first)

| Brief | What |
|---|---|
| B-013a | Export membership probabilities per customer, and standardized forest predictions |
| B-013b | Weighted cell statistics from the history: R, S (with shrinkage), B |
| B-013c | The scenario engine (vectorized), regret, labels, swing |
| B-013d | Decision B (expected value per type) |
| B-013e | Checks 1–3, and a CLI writing `reports/simulator_pilot.json` |

## 9. Decisions (approved 2026-11-30)

| # | Question | Recommendation |
|---|---|---|
| S1 | Split into decision A (how to contact, synthetic, validated) and decision B (whom to contact, real data) | **Approve**: otherwise the real data would look like it drives recommendations it can't affect |
| S2 | Replace spec section 10's "collapse ranges, match within 1 pt" with the structural and estimation checks (6.1, 6.2): disclosed as an amendment, because the original couldn't pass for a known reason (an average of products isn't a product of averages) | Approve |
| S3 | Regret-based labels with δ = 1 point | Approve |
| S4 | Standardize the forest to cellular + **mass** (amended 2026-11-30, see below; first approved as cellular + targeted) | Approve |
| S5 | Wait for the 12-vs-10 types decision before building | Done: 10 types |

### S4 amendment (user decision, 2026-11-30, after the inputs were exported)

The first export used cellular + **targeted**. Its sanity check showed that this setting rests on a
thin slice of the 2008–09 data:

| Campaign type | Contact | Customers | Says yes |
|---|---|---|---|
| Mass | cellular | 17,284 | 8.0% |
| Mass | telephone | 11,400 | 3.7% |
| Targeted | cellular | 2,274 | 40.6% |
| Targeted | telephone | 336 | 35.4% |

Set to targeted, most types came out at 33–41% yes, an extrapolation from 7% of calls. The user chose
**cellular + mass** (55% of calls) as the default. Cellular + targeted is kept as a labeled
**sensitivity** in decision B ("if every call were a targeted campaign"). Decision A is unaffected.
No decision B output had been computed when this was changed.

## 10. Review log

**v0.2:** Goldfish design review.
- B1: validation in synthetic mode only.
- B2: real data cancels out of decision A, so decisions A and B are split.
- M3: forest standardized; reach not counted twice.
- M4: timing and channel kept in S; call-back term; structural bias measured.
- M5: the check is split into structural and estimation checks, disclosed.
- M6: minimum number of Robust calls; "best" defined; calibration by label.
- M7: model-uncertainty spread; absolute floor; shared denominators.
- M8: regret and δ.
- M9: honest output framing.
- Nits: membership weighting; F spread; "ranges matter" check dropped; Python vs. browser budget.

### S6 note: decision B as built (applies settled decisions; nothing new to approve)

Section 5's shorthand "best-plan acceptance × F_t × value − cost" is not built literally: multiplying decision A's
synthetic acceptance by the real forest would count the yes twice, which was already ruled out (S1: real data drives
decision B; PR-001: "nothing is counted twice"; M3 above: reach not counted twice; E8 draft: redistribute, never
multiply). Decision B as built:

- **Decision B = the real forest alone:** contact type t when F_t × value of a yes > cost of a contact. F_t is the
  membership-weighted mean out-of-bag probability of each of the 20 bootstrap forests (cellular + mass), so the spread
  across forests is real-data uncertainty.
- **No euro figures are invented:** the decision depends only on the ratio value / cost. Each type gets its
  **break-even ratio** (1 / F_t); the demo has a ratio slider, labelled as a PM input. Labels use the share of forests
  that agree (Robust ≥ 80%, Leaning ≥ 50%).
- **Decision A stays separate** (how to contact, synthetic), and the **AI persona layer** joins decision B only through
  the E8 amendment's redistribution (`F × g / ḡ`), once approved.

First result (real data, 2008–09): the ten types' standardized yes-rates run from 6.3% to 31.7%, so the break-even
ratio runs from 15.9 down to 3.2 (contacting the top type pays if a yes is worth more than about 3 contacts).
