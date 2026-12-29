# Rule: can finding 1 ("no model beat earlier emigration") be broken?

Written and committed on 2026-12-26, before any script of this folder read an outcome (only the running time of the published models had been measured).
The commit is local: nothing is pushed, so its date rests on this repository's history. **Everything here is exploratory, computed after.**
The 18 development departments only. The 4 test departments and every sealed file stay closed. Influential departments are never named.

## 1. What I already know

- All published numbers: the gains, intervals and detectable gains of `docs/results-prediction.md`, the three sensitivity runs, the seeds, the boosting tuned on the
  scored error, the theme gains (`theme-gains`), the municipal history (`municipal-history`), the interval study (`interval-coverage`), and the test departments' scores.
- **The published error of each model in each development department.** From it I worked out roughly, by hand, what some deletions do when the predictions are kept: the
  Gaussian process with the linear mean (e-linear) moves between about 0.2 and 0.45, so I expect no flip there; the national rate (a) may become detectably worse than (b).
  That part of test 1 is therefore not blind. The intervals, the detectable gains and every refit are unknown.
- Household-weighted, (c), (d) and (e-linear) miss by 2.3 to 2.5 points against 2.95 for (b). Their gains have no published interval, so test 2 starts with a hint in the models' favour.
- (b) gives one value to a whole department. It cannot rank the municipalities inside one, by construction.
- Not known: anything about the three challengers, the two new targets, the measurement-error runs.

## 2. Verdict words, the same everywhere

- **Beats:** gain of at least 0.5 points and 95% interval above 0 (the published rule; percentile bootstrap, 2,000 resamples of whole departments, published stream).
- **Detectable:** the interval excludes 0, whatever the size.
- **Flip:** one of the two words changes for one of the five published gains.
- Beside each interval, a second one: leave-one-department-out jackknife, t with (departments - 1) degrees of freedom. p-values come from it. The percentile bootstrap is known to
  be narrow with 18 unequal clusters, so a flip that only the bootstrap shows is called **weak**.
- **Detectable gain:** `src/mde.py`'s simulation, 1,000 samples, written again here.

**First, the published numbers must come back** from my own code: errors, gains, intervals and detectable gains, at the printed decimals. If not, stop and say so.

## 3. Tests

**1. Influence.** Each of the 18 departments is dropped, in two ways.
- *Scoring:* published predictions kept, the department left out of the score. All five gains, and their detectable gains.
- *Whole comparison:* the department leaves the training sets as well. For departments i and j, one fit without both serves "j held out in a world without i" and the reverse: 153
  fits a model. For (a), (b), (d), (e), (e-linear) and challenger 1. **Model (c) takes 3 minutes a fit,** so it is refitted only for the two deletions that raise its scoring gain most, if time allows.
- **Reading.** The finding "rests on one department" if any deletion makes a model **beat** (b). It is "shaken" if a deletion makes a model's gain detectable on both intervals.
  The sub-claim "the baseline does not detectably beat the national rate" is read in the same way, both directions.
- 18 deletions are 18 chances. As a yardstick: in 1,000 simulated sets with a true gain equal to the observed one, how often does at least one deletion flip a verdict that did not hold on the full set?
- *Can it fail?* A planted table where one department alone hides a gain of 1 point must be flagged; one with the same mean gain spread evenly must not.

**2. The measure.** Fixed in advance: absolute error in points with each municipality counted once (primary, decides), and weighted by households (secondary, decides nothing). New, each against (b), for the five models:
(i) households; (ii) root mean squared error; (iii) absolute error on the empirical logit; (iv) each department counts once; (v) binomial deviance per household, municipalities counted once;
(vi) Spearman's rank correlation over all municipalities; (vii) Spearman's inside departments (mean over departments, weighted by municipalities), where (b) is 0 by construction.
A model "wins under a measure" if its gain is detectable on the jackknife interval after **Holm over the 35** (7 measures, 5 models). A win that only the unadjusted interval shows is called a lean.
The 0.5-point bar applies to (i) and (iv) only. Measure (vii) is a different question (order inside a department) and is worded so.

**3. The target.** Already published: without split municipalities, 2009-2018, upper bound. New, from the committed table, all six models refitted in 18 folds:
households that declare any emigrant of any date (`hogares_pei1`), and emigrants of 2008-2018 per 100 households. Holm over these 10. The first holds departures of 1992-2002 too, the same ones that make (b), so it leans to (b).

**4. The unit.** The bar and the gains in households: misplaced households = sum over municipalities of |predicted - observed share| x households. Also a use: rank municipalities by prediction, take the
top ones until they hold 20% of households, count the emigrant households in them, for each model and for the perfect order. The wording is judged by the interval's upper end against the 0.5 bar: if it is above, "no detectable gain" must
come with "and a gain of the size we asked for is not ruled out".

**5. Three challengers, no more.** Same folds, inputs refitted in each fold, no tuning by me after seeing a score.
1. **H, hierarchical linear model:** empirical logit with its known binomial variance; intercept and earlier emigration free; the other 11 inputs share one normal prior whose variance is estimated (ridge by restricted maximum
   likelihood); department and municipality random effects. A held-out department gets the fixed part. Its **control H0** is the same model with earlier emigration only, to separate the conditions from the form. H0 is not a challenger.
2. **M, plain average:** on the logit scale, half (b), half the mean of (c), (d), (e) and (e-linear). No model is picked.
3. **S, super learner** (stacking): weights that are at least 0 and add to 1 over (a), (b), (d), (e), (e-linear) and H, chosen in each fold to give the least absolute error, municipalities counted once, on the 17 inner held-out departments (the pair fits of test 1).
Each against (b) by the published rule; Holm over the 3. H also against H0 (descriptive).

**6. Error in the baseline.** The rate comes from a full census count printed in the 2002 report, so there is no sampling error; there is reporting error (whole households gone, uneven memory), whose size nobody knows.
Simulation: multiply each department's rate by a lognormal error, SD of the log 0.1, 0.2, 0.3 and 0.5, 200 draws each, refit (a), (b) and H; read (b)'s error, its gain over (a), and H's gain over (b).
Then SIMEX (simulation-extrapolation, quadratic) back to "no error" if the present error is 0.1, 0.2 or 0.3. Reading: does a cleaner baseline make the finding firmer (harder to beat) or weaker? No verdict comes from this test.

## 4. How many comparisons

35 (measures) + 10 (targets) + 3 (challengers) = **48 tests**. Holm inside each family decides; Holm over all 48 is shown beside it. The 90 deletions are a sensitivity, not tests: they get the simulated yardstick instead.

## 5. What would break the finding

- **Broken:** a challenger or a new target's model beats (b), family Holm p < 0.05; or a deletion makes a model beat (b).
- **Weakened:** a model wins under one of the measures (i) to (vi) after Holm, or a flip that is not weak.
- **Holds:** neither. Then the wording is still judged by test 4.

## 6. What is kept where

Predictions and fold files stay in `~/gtm-work/finding3/`. Here: this rule, scripts, rounded tables. Deletions are listed by size, without a department's name, number or count of municipalities.
Mixed-model fits behind a published number get rows in `docs/checks/fit-audit/fits.csv` with each variance confirmed by a second method, as `scripts/fit_gate.py` asks.
