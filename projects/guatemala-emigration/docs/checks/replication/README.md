# Independent replication of Parts 1 to 3 (2026-12-26)

Written from the rules only, in R 4.4.2 (`mgcv`, base R, and one small C file for boosting). The code, its results and
the two sections "What was already known" and "Guesses" were committed (`6eac079`) before any published table or results
document was opened. Everything else here was added in the second commit, after comparing and after reading `src/`.

## Result

**Every published verdict checked was reached again from the rules alone.** One published coefficient (earlier
emigration) differs because the pre-registration contradicts the plan. One published stability test (types, k = 2) is
close to a coin flip, but the types' verdict does not hang on it.

| What | Published | Blind replication | Match |
|---|---|---|---|
| Explained variance of the 6 theme indices (D-22) | 0.57, 0.55, 0.75, 0.50, 0.62, 0.49 | the same | 6 of 6 at 2 decimals |
| Part 2, 15 of 16 coefficients with their intervals | border -0.5173, urban -0.2929, education 0.2261, ... | -0.5183, -0.2934, 0.2265, ... | all 45 numbers within 0.2%: SD with n - 1 against n |
| **Part 2, earlier emigration** | **0.717 (0.319 to 1.115)** | **0.645 (0.279 to 1.011)** | **no**: the rule is ambiguous (A1) |
| Part 2, "stable" | border, urban, earlier, education | the same 4 | 16 of 16 rows (both direct border rows included) |
| Share of refits that keep the sign | 200 subsets | other 200 subsets; also all 816 | within 0.03; all 816 give the same verdicts |
| Holm over the 12 | urban 0.0005, earlier 0.005, education 0.11, border 0.14 | 0.0005, 0.006, 0.11, 0.14 | same 2 survive |
| Prediction (a) to (d): both errors, slope, coverage | 4.00, 3.45, 3.46, 3.25 (main error) | the same | 16 of 16 at the printed decimals |
| Gain over (b): (a), (c), (d) | -0.56, -0.01, 0.19 | the same | 3 of 3 |
| Intervals of the gains | -1.11 to 0.02; -0.80 to 0.57; -0.59 to 0.78 | -1.10 to 0.03; -0.86 to 0.58; -0.60 to 0.78 | within 0.06: other random draws |
| No model beats (b) by the 0.5-point rule | none of (a), (c), (d) | none | yes |
| Types: BIC, k = 1 to 9 | 9 values | equal at k = 1, 2, 3, 4, 7, 8 after a constant 11.02 (n - 1 against n) | 6 of 9; at 5, 6 and 9 my 20 starts stopped at a worse fit (my error) |
| **Types: median agreement at k = 2** | **0.84, passes** | **0.63, fails** | **no**: luck of the draw (A2) |
| Types: the other 20 tests of the rule | | | 20 of 20 |
| Types: verdict | no k passes; 2 types, unstable | the same | yes |
| The two types: sizes, shares | 158 and 108; 2.87% and 6.03% | the same | yes, the same municipalities; interval ends within 0.1 points |

**Second run, after reading `src/`** (`compare.R`, `compare_part2.csv`), with the study's SD, its department means in
the earlier-emigration model and its own 200 subsets: all 16 estimates and 32 interval ends agree within 0.00005, and
15 of 16 sign shares are equal (labour differs by 1 refit of 200). The blind predictions of (a), (b) and (c) agree with
the published ones to 9 decimals of a point or better in all 266 municipalities. For (d) the predictions, depths and
tree counts are equal, and the interval ends differ by at most 0.06 points. With the study's own bootstrap draws, the
three gain intervals are equal at 2 decimals.

## Discrepancies and their class

| | Where | Cause | Class |
|---|---|---|---|
| A1 | Earlier emigration, 0.645 against 0.717 | Pre-registration section 3 says its model "gets none" (no department means). Plan amendment 3 gives means to "each municipal variable in its adjustment set", and the code does that. No verdict changes | ambiguous rule: two binding texts disagree |
| A2 | k = 2 agreement, 0.63 against 0.84 | The 200 values fall in two groups, near 0.2 and near 0.9; 53% of 4,000 refits reach 0.8. So a median of 200 moves between 0.60 and 0.90 (95% range) and passes 77 times in 100 (`stability_types.py`, with scikit-learn and the study's settings) | rule too sensitive to the seed |
| A3 | k = 3 BIC, 6,647.8 | A better fit exists (6,418.8). 16 of 1,000 single scikit-learn starts find it (`starts_types.py`); 20 starts, mine and the study's, missed it. It has a very small variance (0.0001) in one input. With it, test (a) still fails at k = 2 (69%) and k = 3 (41%), so the verdict stands | optimiser |
| A4 | Sign shares of labour | The 200 refits use `bam` with fREML; pre-registration amendment 2 names `gam` with REML. `docs/results-part2.md` discloses it | departure from the rule, no effect |
| A5 | 0.2% scale of every coefficient | SD with n or n - 1 | rounding-size, rule silent |
| A6 | BIC at k = 5, 6, 9 | My 20 starts in R stopped early. 300 starts reach the published values at 5 and 6, and pass 9 by 1.1 | my own error; the first results are left as committed |

**What A2 means for the text.** `docs/results-part3-municipios.md` called two types "stable under resampling (0.84)" and said they "fail only the BIC test". The three extra seeds of `docs/rule-seeds.md` (0.88 to 0.90) all passed, which a
77% chance allows. "Half of the refits reproduce the two types well and most of the rest do not" is what the data support.

## Sentences that would remove the ambiguities

1. **Department means in the earlier-emigration model** (pre-registration section 3): "Earlier emigration has no
   department mean of its own; its model still includes the department means of the two Geography and the two Identity
   variables."
2. **Agreement at each k** (design-part3 section 2): "Report the share of refits with an index of at least 0.8 beside
   the median; if the 95% bootstrap range of the median includes 0.8, the test is called undecided."
3. **Starts:** "Use enough starts that two seeds reach the same BIC within 0.1 at every k."
4. **Standardising:** "z-scores divide by the standard deviation with n (`ddof=0`), for shares, indices and inputs."
5. **PC1:** "The first component of the correlation matrix of the shares."
6. **Refit engine** (amendment 2): "The 200 refits use `bam` with fREML; the main fit uses `gam` with REML."
7. **Holm:** "Two-sided normal p-values from each estimate and SE; the family is the 12 own coefficients of the 10 theme
   models, without the 4 direct ones."
8. **Fold graph:** "Keep the edges between training municipalities; do not triangulate again."
9. **Number of inputs:** `docs/rule-full-cov.md` says 12 inputs for the types; the design and the code use 11.

Tolerances and run times on this page were printed by the scripts, not saved in a table.

## Not replicated, and why


- (e), both Gaussian processes: no such package in R here. "No model beat (b)" is checked for (a), (c) and (d) only.
- The Moran's I that triggers the spatial term (taken as given), the diagram checks, the spatial sensitivities, the
  test departments (sealed), household types and Part 4 (need the 2018 microdata).
- The data itself: this starts from `dataset_dev.csv`. An error made before that file would be repeated here.
- This is not a fully separate tool for (c) and the main Part 2 fits: the study also uses `mgcv`. For Part 2,
  `laml.R` computes the same likelihood without `mgcv` and agrees to 4 decimals. The C boosting equals scikit-learn on
  made-up data to 14 decimals.

## Run it

From this folder: `Rscript part2.R` (4 minutes), `Rscript types.R` (keep its 5 processes: its random draws depend on the number, checked 2026-12-30), `Rscript prediction.R` (8 minutes, 5 processes). No
municipal value is written here. `compare.R` prints only the largest gap over the 266.

## What was already known before the first commit

- `README.md` and the rule files, which the task allowed, print some results: gains of 0.32 (best), 0.56 for (b) over
  (a), (b)'s error 3.45, (c)'s slope 0.70 and coverage 88.3%, a k = 2 agreement of 0.84, a ratio of 2.1 between types.
- One text search over `docs/*.md` for "Holm" also printed five cut lines of `docs/ds-audit-parts1-3.md` and one of
  `docs/ds-audit-part4.md`, which were not on the allowed list. They gave the urban share's p-value (0.00004).
- No setting was changed to approach any of these.

## Guesses the written rules forced

1. PC1 is taken on z-scored shares (correlation matrix). The plan says only "first principal component".
2. "z-scored" divides by the standard deviation with n - 1. The rules do not say which.
3. Seeds: the rules name numpy streams, which R cannot draw. Own seeds are used.
4. Holm over the 12: no rule before the results defines it. Used: two-sided normal p-values from estimate and SE, the
   10 theme models' 12 own coefficients, the 4 direct ones left out.
5. "Graph rebuilt within the fold": edges between the remaining municipalities are kept; no new triangulation.
6. Model (c) has no department means, and its variances are the squares of `gam.vcomp` SDs.
7. Model (d)'s inner deviance is household-weighted binomial deviance.
8. The types use 11 inputs (`design-part3.md`); `rule-full-cov.md` says 12.
9. k-means starts for the mixture use R's `kmeans` from k-means++ centres.
