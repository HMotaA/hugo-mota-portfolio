# Rule: minimum detectable effect of the comparison rule (GT-002, T-007), committed before the run (2026-12-16)

The prediction comparison found "no model beat (b)" (`docs/results-prediction.md`). With 18 development departments,
that verdict means little unless we know how large a real gain the rule could have detected. This run estimates it.
It is labelled **"computed after"**: it uses the development errors, which were already read.

## The rule being assessed (prereg-part2, amendment 3, `src/compare.py`)

A model beats (b) when its gain in pooled municipality MAE is at least **0.5 points** and the 95% interval from
2,000 resamples of whole departments has its lower bound **above 0**.

## Simulation (`src/mde.py`)

- For each model m in a, c, d, e, e_lineal: per municipality, the difference D = (b's absolute error) − (m's
  absolute error), in points, from `reports/prediccion/predicciones.csv`. The residuals r = D − mean(D) (mean over
  the 266 municipalities, each once) keep the observed spread and department clustering with a true gain of 0.
- **1,000 simulated samples.** Each draws 18 departments with replacement (each draw a separate cluster), then
  applies the rule with 2,000 bootstrap resamples of those 18 clusters (`np.quantile`, default method), exactly as
  `src/compare.py`. Draws come from `SeedSequence(20261208)`, **stream 7** (streams 0–6 are used), in this order per
  sample: the 18 departments, then the 2,000 × 18 bootstrap draws. The same draws serve every model.
- A true gain δ adds δ to the estimate and to every bootstrap mean, so each sample has an exact threshold
  t = max(0.5 − estimate, −lower bound) computed at δ = 0: the rule fires for any δ above t. Power(δ) is the share
  of samples with t < δ.
- **MDE** = the smallest δ at which power reaches **80%**: the 800th smallest threshold of 1,000. Also reported per
  model: the power at its observed gain, and the SD of the 1,000 simulated estimates.

## How it is read

The MDE is stated beside "no model beat (b)" in `docs/results-prediction.md`. If the MDE is far above the observed
gains (0.19 to 0.32 points for the models with a positive gain), the verdict reads "this design could not detect a
gain of that size", not "the richer models do not help". No pre-registered result changes.

**Note of 2026-12-30** (the rule and its results are unchanged): the lowest detectable gain it gave, 0.70 points for e-linear, is optimistic. Adding the same δ to every error assumes that the estimate is
equally noisy at any gain. In simulations where the models are fitted again, the noise grows with the gain, and e-linear needs 0.95 points, 0.87 to 1.09 depending on how noisy the comparison is (`docs/checks/design-power/`, exploratory, computed after).

**Correction of the note above** (2026-12-30, after a cold audit): growing noise does not explain the 0.95. Refitting the models gives e-linear 0.95 points at the study's own interval width, and 1.26 if the noise is left to grow with the gain as it does in the simulations.
Why 0.95 and not 0.70 is not settled.

**Second program** (2026-12-30, `docs/checks/design-power/replica/`): with its own code it finds a gain of half a point in 36% to 44% of cases, against 29% at the study's interval width here: roughly 3 to 4 of 10 cases. It did not test the 0.95 or the 1.26.
