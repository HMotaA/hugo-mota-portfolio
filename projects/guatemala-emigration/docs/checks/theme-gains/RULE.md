# Rule: how much does each theme improve the prediction beyond earlier emigration?

Written and committed 2026-12-26, before any of these gains was computed. The scripts had been run on invented outcomes only.
**Descriptive, computed after:** every published result of the study was already known, among them that no model with all inputs beats (b), and
that a simple model with municipal history and all 12 conditions misses by 1.46 points. The commit is local, so its date rests on this
repository's history. Development departments only (266 municipalities, 18 departments).

## Models

The form is (b)'s: a binomial GLM of household counts with a logit link and linear terms, fitted on 17 departments, with the 90% interval from the
training residuals (`src/predict_base.py`). The six indices and the z-scores are refitted inside each fold. No department term, no spatial
term, no tuning. "All themes" adds the 11 inputs of the nine themes below to (b).

The plan lists ten themes: Services, Housing, Education, Farm work, Labour market, Age and households, Urban, Identity and language (2 inputs),
Geography (2 inputs) and Earlier emigration. The tenth is (b) itself, so nine can be added to it.

| Table | Compared | Comparisons |
|---|---|---|
| 1. Add | (b) against (b) + one theme (9), and against (b) + all nine (1) | 10 |
| 2. Drop | all themes and (b) without one theme, against all of them (10: Earlier emigration can be dropped too) | 10 |
| 3. Add to history | (h) against (h) + one theme (10, Earlier emigration included), and against (h) + all (1) | 11 |

**(h), the municipality's own 2002-2007 history, from this repository only.** `data/derived/dataset_dev.csv` holds, per municipality, the households
where someone left since 2002 (`hogares_pei1`) and the study's upper bound for 2008-2018 (`hogares_emig_cota_sup`, which also takes in undated and
unlisted departures). The difference is the households whose every departure is dated 2002-2007. It enters as the empirical logit of
its share of households. It is not the history of `docs/checks/municipal-history/`, which also counts households with departures in both periods
(34,997 households in all; 24,871 here) and whose municipal table is outside the repository. It comes from the same 2018 census as the
outcome, so (h) is a benchmark, not something known in 2002.

## Score and reading

- **Gain** = error of the smaller model minus error of the larger one: mean absolute error in points, each municipality once
  (`src/compare.py`). 95% interval: the study's 2,000 resamples of whole departments, same seed stream.
- **The study's rule:** gain at least 0.5 points and interval above 0.
- **Holm** within each table, on two-sided p-values from the same resamples. The adjustment over all 31 comparisons is shown beside it.
- **"Adds a detectable gain":** the rule passes and Holm p is below 0.05 within the table.
- Interval above 0 and Holm p below 0.05, but gain under 0.5: "a gain below the study's bar".
- Interval below 0: "predicts worse". Anything else: "no detectable gain", never "does not matter".
- **Calibration:** the study's limits (slope 0.8 to 1.2, coverage 80% to 97%).
- **Smallest detectable gain:** `src/mde.py`'s simulation, the gain at which the study's rule fires in 80% of 1,000 samples of departments.
  It does not include Holm, so the true figure is somewhat larger.

## Proof that it can fail

1. **The published (b) first:** every prediction within 1e-9 and error 3.447077, or the run stops. The fold inputs must equal those
   of `src/predict_base.py`, the interval that of `src/compare.py`, and changing a held-out department's outcome must not change its prediction.
2. **Planted theme, invented outcomes:** the real 2002 inputs with an invented outcome that follows earlier emigration (0.5 per SD) and one theme (1.0 per
   SD), with department and municipality noise. Pass: added to (b), each theme is found in at least 80% of 20 outcomes. With no planted effect,
   themes pass in at most 5% of runs. A planted 0.5 is shown too, without a pass mark.
3. **Shuffled themes, real outcome:** each theme's values are moved among the 266 municipalities, 100 times. Pass: none passes the study's rule in more than
   5% of shuffles and none has a mean gain above 0.05 points.

If a proof fails, it is reported and the tables are marked not trustworthy.
