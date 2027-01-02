# How does the rate of false findings depend on the spread between departments?

**Exploratory, computed after** (2026-12-30). Rule: `RULE.md`, committed before any run, on the author's computer; one dated amendment, marked below. The public history was condensed, so it cannot show that order ([why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)). Association, never cause.

## Verdict

**The published 22% to 46% is confirmed, and it is one point on a curve.** With every average association at zero, the study's published intervals with
Holm over 12 conditions report something in 21.4% (plain) and 45.1% (hard) of simulated datasets at the assumed spread of 0.17. "Spread" is the standard
deviation (SD), between departments, of each condition's association.

- **In the plain setting the spread drives the rate:** 6.1% with none, 11.3% at 0.10, 21.4% at 0.17, 36.2% at 0.25, 51.8% at 0.35.
- **In the hard setting much of it does not come from the spread.** It is 35.0% with no spread at all and 45.1% at 0.17, because neighbouring municipalities are alike there
  and the model ignores it. So "the rate depends on the spread" tells only part of the upper figure, 46%.
- **The recommended intervals stay low at every spread:** 1.1% to 3.5% plain, 5.5% to 7.4% hard. **The 22% to 46% belongs to the published
  intervals only.** The intervals
  recommended by `../interval-coverage` keep the 5% promised in the plain setting; in the hard one they pass it slightly.
- **The real data put the spread at 0.235, 95% interval (0.166–0.326),** if it is the same for the 11 conditions and neighbours are independent. The assumed 0.17
  is near the low end. At the estimate the published intervals would report something in about 33% (plain) or 52% (hard); over the interval, 21% to 48% (plain).
  In the hard setting neighbours are alike, and the interval that allows this, below, gives 35% to 59%; the other one gives 45% to 59% (corrected 2026-12-30: this gave only the second).
- **The recommended intervals at the same spreads** (added 2026-12-31): about 3.4% at the estimate (2.8% to 3.5%) in the plain setting. In the hard one 6.5%, and 5.7% to 7.4% over the interval that allows alike neighbours; the other one gives 5.7% to 7.3%.
- **Equal associations** are excluded under that model. **They are not excluded once neighbours may be alike** (added after): 0.235 (0–0.327).

## Rates

Percent of 3,000 datasets with any condition reported, with 95% Monte Carlo (Wilson) intervals. Every finding here is false for the average association.

| Spread | Plain, published | Plain, recommended | Hard, published | Hard, recommended |
|---|---|---|---|---|
| 0.0 | 6.1 (5.3–7.0) | 1.3 (0.9–1.7) | 35.0 (33.3–36.8) | 7.2 (6.4–8.2) |
| 0.05 | 6.2 (5.4–7.1) | 1.1 (0.8–1.5) | 34.6 (32.9–36.3) | 6.8 (6.0–7.8) |
| 0.1 | 11.3 (10.2–12.5) | 2.1 (1.7–2.7) | 39.5 (37.7–41.2) | 7.4 (6.5–8.4) |
| 0.17 | 21.4 (20.0–22.9) | 2.8 (2.2–3.4) | 45.1 (43.3–46.9) | 7.3 (6.4–8.3) |
| 0.25 | 36.2 (34.5–38.0) | 3.5 (2.9–4.2) | 53.3 (51.5–55.1) | 6.3 (5.5–7.2) |
| 0.35 | 51.8 (50.0–53.6) | 3.5 (2.9–4.2) | 61.0 (59.2–62.7) | 5.5 (4.7–6.4) |

- With no spread the plain rate is a little over 5%. The normal test is somewhat too easy for earlier emigration, which has one value per department: alone it
  rejects 7.3%, while the other 11 average 4.95% (`single_tests.csv`).
- The rates at the estimate and at the interval's ends are read off this table by straight lines between spreads.

## Agreement with the published figures

| Setting and intervals | Published, % | Here, % | Standard errors apart | Verdict |
|---|---|---|---|---|
| plain, published | 22.0 | 21.4 | -0.59 | agrees |
| plain, recommended | 2.6 | 2.8 | 0.46 | agrees |
| hard, published | 45.9 | 45.1 | -0.68 | agrees |
| hard, recommended | 6.8 | 7.3 | 0.83 | agrees |

The rule allows 2.5. The outside figures (24%, 51%, 10% and 5%, 400 datasets each) also agree; the 51% is 2.2 apart, so our 45.1% sides with the published
45.9% (`comparison.csv`).

## What the real data say about the spread

| Interval, 95% | Estimate and interval |
|---|---|
| By simulation, the one the rule named | 0.235 (0.166–0.326) |
| Profile of the criterion | 0.235 (0.165–0.315) |
| By simulation, neighbours alike and heavy-tailed slopes (added after) | 0.235 (0–0.327) |

- **It is wide:** with 18 departments the upper end is twice the lower one.
- **The third one was added after the results were read** (amendment in `RULE.md`). With no spread but neighbours alike, 3.8% of simulated datasets still gave an
  estimate of 0.235 or more. That is just over the 2.5% needed to leave 0 out.
- **Second view,** one condition at a time: the median of the 11 slope SDs is 0.301 on the real data. Among the spreads simulated in the plain setting, 0.10, 0.17
  and 0.25 are compatible with it; 0, 0.05 and 0.35 are not (`slope_sds.csv`).

## Methods

- **Model:** binomial multilevel model with department and municipality intercepts, in each condition's own theme (`src/part2.py`), fitted by Laplace-approximate REML.
  The municipality effect is eliminated by hand; Newton steps find the mode, and L-BFGS-B with the exact gradient finds the variances (`multilevel.py`).
- **Published intervals:** normal test. **Recommended,** as `../interval-coverage` simulated them: a random slope for the condition, Student's t on 17; for earlier
  emigration, the delete-one-department jackknife, t on 17. Holm at 5% over the 12.
- **Data:** the real 266 municipalities, 2002 inputs and household counts; counts drawn anew (`study.py`). Hard: municipality effects from an intrinsic
  autoregression on the 5-nearest-neighbour graph, slopes from a t with 3 degrees of freedom.
- **The spread on the real data:** one model with the 12 conditions and 11 department means, in which 11 sets of department slopes share one SD. The interval by
  simulation inverts a parametric bootstrap: 13 true spreads, 500 datasets each.

## Checks

- **The program was written without opening the original's code.** Only its README, PLAN and tables were read.
- **Real data:** every published estimate and standard error comes back within 0.0004; 0.01 was allowed (`real_data_check.csv`).
- **Shared datasets:** on 100 datasets drawn by the original's code, both programs' figures differ by at most 0.0002, and all 100 answers after Holm are the same for both
  columns (`shared_datasets.csv`, `compare.py`).
- **Planted faults, all caught as the rule asked:** a fit without the REML term (off by 0.0465), a jackknife with 1/18 (off by 0.2497), a spread of 0.10
  labelled 0.17 (contradicted in both published columns), no Holm (contradicted in all four). The mislabelled spread does not show in the recommended columns, whose
  rate hardly moves with the spread.
- **The shared spread by a second program** (added after): mgcv, with the 11 sets of slopes under one penalty, gives 0.2353, the same to four decimals
  (`second_fit.R`, `second_fit.csv`).
- **Fits that did not converge** touch at most 28 of 3,000 datasets in a cell. They were kept; without them no rate moves by more than 0.2 points.
- The interval for the real spread was run twice, with the same numbers.

## Limits

- One shared SD for 11 conditions is an assumption. Fitted one at a time, the SDs go from 0.02 to 1.01.
- The other two SDs (departments 0.55, municipalities 0.76) stay fixed as the spread changes, as in the original.
- The hard setting changes two things at once, neighbours and heavy tails. With no spread, only the neighbours are left.
- In the third interval, the SDs come from a model with independent neighbours, and the neighbour process also adds spread between departments.
- The simulated recommended column uses the random slope for the border distance too, although `../interval-coverage` later replaced it with CR2.
- Not done: spatial models, conditions that are real, other numbers of departments.
- Added later on 2026-12-30: `../neighbour-intervals/` tries four other intervals in the same two settings. One, with a spatial model, keeps the 5% in both, but only in part when neighbours are alike in another way.

## Run it

From the project root, with `OPENBLAS_NUM_THREADS=1`: `spread.py check WORK`, `spread.py simulate WORK` (37 minutes with 5 processes on a busy Mac, resumable; no
new part starts after 16:20 local time), `spread.py real WORK`, `spread.py tables WORK`, `compare.py`; for mgcv,
`spread.py frame WORK`, then `Rscript second_fit.R WORK/frame.csv OUT`. Test: `tests/test_holm_spread.py`.
