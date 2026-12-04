# E8, the 2010 challenge: pass rules (LOCKED)

| | |
|---|---|
| Status | **Locked 2026-11-30** (user approved E8-1 and E8-2 as recommended). Changing these rules after 2010 is opened is not allowed; 2010 is opened once, last (plan v4.5, M6) |
| Date | 2026-11-30 |
| Persona types | 10 (clustering rule amendment 2) |
| Plan | PR-001 v4.4, section 2.1 and E8 |

## Disclosed before writing these rules

- The **overall 2010 yes-rate (52.1%)** and the 2010 customer counts were seen during the data
  profile (B-001), before 2010 was locked. No other 2010 outcome has been looked at: no per-type
  rates and no model scores.
- Synthetic soft data **cannot** improve predictions of real outcomes (spec section 1; the leak alarm
  confirms it). So E8 can compare **real-data systems only**. The funnel's synthetic stages don't
  apply to real outcomes. **This changes plan E8, which listed "the funnel"** (decision E8-1 below).

## What is predicted

From 2010 customers' attributes only (no 2010 outcome), each system predicts every customer's
probability of saying yes:

| System | How |
|---|---|
| **Forest** | The tuned, calibrated forest from 2008–09, applied to 2010 rows (their real `contact` and `campaign_type = targeted`) |
| **Persona types** | Each customer's type membership × the type yes-rates in 2008–09 (membership-weighted) |
| **Forest + types** | The forest with type membership added as features, tuned under the same rule on 2008–09 |

## Pass rules (pre-registered)

1. **Overall level:**
   - **Close enough:** the predicted mean is within ±10 percentage points of the observed 2010 rate.
   - **Excellent:** within ±5 points.
   - **Miss:** otherwise. The result is reported with its 95% bootstrap range (2,000 customer
     resamples).
2. **Ranking:** AUC on 2010 ≥ 0.70 (it was 0.73 out-of-fold on 2008–09). PR-AUC reported against the
   2010 base rate.
3. **Per type:**
   - Spearman rank correlation of predicted vs. observed yes-rate across types ≥ 0.8, over types with
     at least 50 customers in 2010.
   - Median absolute error per type ≤ 10 points.
4. **Which system wins:** the system with the lowest 2010 log-loss. "No measurable difference" if the
   bootstrap range of the log-loss difference includes 0.
5. **What a miss means:**
   - If every system predicts far below 52%, the finding is stated plainly. The bank's 2010 targeting
     used information the dataset doesn't hold: balances, relationship history beyond `poutcome`,
     branch knowledge.
   - That supports the case for richer customer data, which is the project's thesis, without
     claiming more.

## Decisions (approved 2026-11-30)

| # | Question | Recommendation |
|---|---|---|
| E8-1 | Drop "the funnel" from E8, because its synthetic stages can't be tested on real outcomes. Compare forest vs. persona types vs. forest + types | **Approve**: it keeps E8 an honest real-data test |
| E8-2 | Thresholds: ±10 points "close enough", ±5 "excellent", AUC ≥ 0.70, rank correlation ≥ 0.8 | Approve, or tighten |
| E8-3 | Run E8 only after the persona-types decision (12 vs. 10) | Done: 10 types |

Approved as recommended: E8-1 (forest vs. persona types vs. forest + types; the funnel is out) and E8-2
(the thresholds above).

## Amendment 1 (approved 2026-11-30, before 2010 was opened)

A fourth system joins the challenge: **forest + AI persona layer**, `P_AI = clip(F × g / ḡ_2008-09, 0, 1)`, where g is
the share of three sampled 2010-dated moments in which the customer's AI persona passes the gate (understood, no
deal-breaker). It is scored with the rules above, unchanged, on all 2,058 customers. Full protocol and decisions:
`e8-amendment-1.md`.
