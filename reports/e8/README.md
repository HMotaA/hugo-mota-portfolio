# E8: the 2010 challenge, result

| | |
|---|---|
| Opened | 2026-12-02, once, with the user's go-ahead, under the rules locked on 2026-11-30 (`docs/spike/e8-pass-rules.md`, amendment 1) |
| Customers | All 2,058 customers of 2010; all four systems scored on the same people |
| Frozen before opening | `predictions_2010.csv` (SHA-256 `29ca2c8d…777d7`), commit `6c02234`; AI answers (12,348) in `decisions_2010_run.jsonl.gz` (SHA-256 `34d9d564…b2b83`) |
| Result file | `result_2010.json` (written once by `score_2010.py`, which refuses to run again) |

**Observed 2010 yes-rate: 52.1%** (it was 9.1% in the 2008–09 development block).

## The four systems against what happened

| System | Predicted mean | Level gap (95% range) | Level | AUC (95% range) | AUC ≥ 0.70 | PR-AUC | Type order (Spearman) | Median type error | Log-loss |
|---|---|---|---|---|---|---|---|---|---|
| Forest | 45.3% | −6.9 pts (−8.9 to −4.9) | Close enough | 0.689 (0.665–0.711) | No | 0.696 | 0.19 | 2.4 pts | 0.643 |
| Persona types | 25.7% | −26.4 pts (−28.4 to −24.4) | Miss | 0.667 (0.644–0.689) | No | 0.684 | 0.67 | 27.5 pts | 0.868 |
| Forest + types | 45.3% | −6.9 pts (−8.9 to −4.9) | Close enough | 0.690 (0.667–0.711) | No | 0.703 | 0.21 | 2.3 pts | 0.643 |
| Forest + AI persona layer | 37.9% | −14.2 pts (−17.0 to −11.4) | Miss | 0.517 (0.495–0.541) | No | 0.551 | 0.57 | 10.5 pts | 5.651 |

PR-AUC is read against the 2010 base rate of 0.521. Per-type scores use the 8 types with at least 50 customers in
2010 (types 1, 2, 3, 5, 6, 7, 8, 9).

> **Numbering note (added 2026-12-03):** type numbers in this file and in `result_2010.json` count from 0 (the
> model's index). The site counts from 1, so add one: these are the site's types 2, 3, 4, 6, 7, 8, 9 and 10 (type 10,
> Previous responders, is the 711-customer group). `spike/src/site_export/evidence.py` converts them and a test pins it.

**Pass rules, plainly:**
- **Level:** the forest and forest + types are *close enough* (within 10 points); persona types and the AI layer miss.
- **Ranking:** no system reaches AUC 0.70. The forest and forest + types come closest (0.69, with 0.70 inside their
  ranges); the AI layer ranks at about chance (0.52).
- **Per type:** no system reaches a type-order correlation of 0.8. The forest and forest + types pass the median-error
  bar (about 2 points); the AI layer just misses it (10.5 points); persona types miss.
- **Closest to what happened (lowest log-loss):** forest + types, with **no measurable difference** from the forest
  alone. Both are measurably closer than persona types and the forest + AI layer.

## What this says

- **The real-data forest carried to 2010 well on level** (45% predicted vs 52% observed, for a year whose rate was
  nearly six times 2008–09's), and ranked people about as well as it did on 2008–09 (0.69 vs 0.73 out of fold).
- **Adding persona types to the forest changed nothing measurable**: the tuning picked the same settings and the
  predictions are almost identical.
- **The AI persona layer, as defined and locked, made the forest worse on 2010.** It ranked people at about chance and
  its log-loss is far higher, because the formula gives a probability of 0 to every customer whose persona passed none
  of its three moments.

## Diagnostic (after opening, NOT pre-registered; descriptive only)

Real 2010 yes-rate by the AI persona's gate-pass share g:

| g (moments passed of 3) | Customers | Real yes-rate | Forest mean |
|---|---|---|---|
| 0 | 1,147 | 52.6% | 44.1% |
| 1 | 538 | 51.5% | 45.6% |
| 2 | 283 | 51.6% | 47.9% |
| 3 | 90 | 52.2% | 50.7% |

- In 2010, **whether a customer's AI persona passed the gate had no visible relation to whether they really said yes**
  (AUC of g alone 0.495).
- 56% of customers passed no moment, so the layer set them to 0, yet 53% of them said yes.
- The personas pass the gate far less often (19% in 2008–09, 22% in 2010) than real customers said yes in 2010 (52%).
- In the rejection map, most refusals cite money right now and lock-in.

Possible reasons, **not tested here**:
- the personas are too strict about cash timing and lock-in;
- the gate is a poor proxy for a yes;
- the redistribution formula is too harsh at g = 0;
- 2010's targeting used information this dataset doesn't hold (rule 5).

2010 can no longer test any refinement: it has been opened, so any fix built from this diagnostic must be checked on
other data.

## Honest limits

- One year, one product (a term deposit by phone), one bank. The 2010 campaign was small and unusual (52% yes).
- The AI layer is one design (card v6, plain script, three independent moments, the redistribution formula). The
  result is about this design, not about AI personas in general.
- The persona backgrounds (finances, history, notes) are synthetic. Only the forest's inputs and the outcomes are
  real.
