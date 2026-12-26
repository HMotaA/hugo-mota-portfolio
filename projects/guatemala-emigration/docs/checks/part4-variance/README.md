# Part 4's fits lost their department effect (found 2026-12-26)

**Status: method, committed before any corrected number was computed.** What was known by then: a code review of this day's scripts
suspected the fault on made-up traits; on the real development cells, the published fit has a department SD of 0.02 and a score (fREML, lower is
better) of 2,301,150.05, and fixing the SDs at 0.5 and 0.8 gives 2,301,124.89. Those trial fits also showed women against men unchanged (−1.474), urban share near
−0.33 (published −0.245) and education near 0.31 (published 0.401).

## The fault

`src/part4_glm.R` and `src/part4_coef.R` call `bam(..., method = "fREML", discrete = TRUE)`, as the pre-registration says. On 2.28 million sparse rows the search for
the variances stopped with the department SD near 0 and still reported convergence. The model written in the rule has a department effect; the fitted one
in effect had none. `docs/results-part4.md` section 7 said that these variances had not been checked.

## The correction

- **Same model, data, terms and engine.** Only the search changes: the SDs are fixed, the score is read, and a quadratic on the log SDs finds the lowest
  score (`fit.R`), repeated until the SDs move by less than 10%.
- **Data:** the 18 development departments, from the file already extracted for `docs/checks/cluster-intervals/part4_departments.py`. No sealed file is read again, so the
  score on the 4 departments set aside is **not** redone here: that is Hugo's decision.
- **Outputs:** the 41 coefficients; intervals leaving out each department (t, 17 degrees of freedom) with Holm over the 12 conditions; the four slopes that may differ by department; the
  held-out predictions of the 18 folds with their calibration; the recalibration map of Amendment 1 and the rates it gives; then the 200 refits behind the published intervals.
- **Reading:** this is a correction of a computing fault, made after the results. The published tables stay, marked as superseded where they differ. A published statement changes if its number moves beyond
  its last printed digit, and a verdict changes if its interval or its Holm value crosses the line it was judged by. Everything that changes is listed.

## Can it be trusted?

`validate.R`: simulated data with known SDs, once with few rows (where the usual call works) and once with every cell split into many sparse rows (where it fails). The corrected fit must give the same answer in both.
