# The corrected Part 4 model, refitted from scratch (2026-12-26)

**Answer: the correction is right.** A fitter written from zero in Python puts the department standard deviation (SD) at
0.59, not 0.02. The correction said 0.60. With the same SDs, both programs give the same coefficients and errors.

**What still needs changing** is how the SD is described. "Known to a few percent" is true of the computing only. With
18 departments the data allow anything from **0.39 to 0.95**.

## Side by side

| | This refit | Correction (`part4-variance`) | Gap |
|---|---|---|---|
| Department SD | 0.591 | 0.60 | 1.6% |
| Municipality SD | 0.818 | 0.80 | 2.1% |
| Fall in the score at the faulty answer (department SD 0.02) | 25.58 | 25.47 | 0.11 |
| 29 terms of people's traits and years | | | at most 0.001 standard errors |
| 12 municipal inputs, coefficients | | | at most 0.045 standard errors (distance to the Mexican border) |
| 12 municipal inputs, standard errors | | | at most 2.04% (labour) |
| Holm at 0.05 over the 12 inputs | 4 pass | the same 4 pass | none differs |

The four are farm work (0.006), urban share (0.007), earlier emigration (0.023) and education (0.025), Holm values from
normal p-values. All terms are in `comparison.csv`.

**Errors that also carry the uncertainty of the SDs** (`coefficients.csv`; added 2026-12-31): at most 4.1% larger for an input (distance to the Mexican border) and at most 0.6% for the others. The same four pass Holm.

**Against the rule set beforehand:** the municipality SD (2.1%) and four standard errors fall just outside the 2% limits: labour,
age, education and urban share, 2.03% to 2.04% (corrected 2026-12-31: only the largest was named). The rest pass.

**Cause of the gaps.** The correction's search stops once the SDs move by less than 10%, and its SDs are published to one
digit. Refitted at exactly 0.6 and 0.8, this program matches every coefficient to 0.0001 standard errors and every
standard error to 0.01%, so the SDs explain the gaps. The two programs also use slightly different approximations. The
one mgcv uses (PQL) gives 0.587 and 0.812 here, about a third of the municipality gap. The score at 0.6 and 0.8 is only
0.10 below its best, so the gap has no practical weight.

## How certain is the department SD?

`profile.csv` has the score at 17 fixed values, with the municipality SD refitted at each.

| Department SD | 0.02 | 0.2 | 0.3 | 0.4 | 0.5 | 0.59 | 0.7 | 0.8 | 1.0 | 1.5 | 2.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Fall from the best score | 25.6 | 11.9 | 5.1 | 1.7 | 0.3 | 0 | 0.3 | 0.8 | 2.4 | 6.5 | 10.2 |

- Values near 0 are ruled out. The 95% interval (a fall of 1.92) is **0.39 to 0.95**; between 0.5 and 0.7 the score is
  almost flat.
- **For rates.** In a department outside the data, the odds of leaving would be, for 95 departments in 100, within 3.2 times
  higher or lower than in a typical one with the same traits, at an SD of 0.59. At the ends of the interval that factor is 2.1 and 6.4. An interval
  for a new department that takes 0.60 as exact is too sure of itself. Rates of the 18 departments in the data depend on
  it far less; the 200 refits behind their published intervals were not repeated here.
- **For the municipal inputs.** With normal intervals, which assume the same association in every department (doubtful:
  `docs/checks/part4-coverage/`), farm work, urban share and education pass Holm at both ends of the interval
  (`holm_by_sd.csv`). **Earlier emigration does not:** its Holm value goes from 0.0002 at 0.39 to 0.40 at 0.95.
- **Normal p-values flatter these inputs.** Computed after the results: with a t distribution of 17 degrees of freedom,
  a rough allowance for 18 departments, only farm work (0.033) and urban share (0.037) pass; education is at
  0.074 and earlier emigration at 0.073. The correction's stricter check, leaving out departments, passes none. That check was
  repeated later the same day, with the same verdicts (`docs/checks/part4-jackknife/`).

## Suggested changes to the correction

1. Give the SDs as 0.59 and 0.82, or keep 0.60 and 0.80 and say that they are rounded.
2. Beside "known to a few percent", add the interval 0.39 to 0.95.
3. Say that the verdict on earlier emigration depends on the department SD.

## How it was done

- **Method:** penalised Newton steps for the 42 fixed terms and 284 intercepts; the SDs maximise a Laplace-approximate
  restricted likelihood (REML) with a Nelder-Mead search. No mgcv, statsmodels or lme4.
- **Data:** 2,278,657 cells, 86,968,189 person-years, 144,639 departures, 18 departments, 266 municipalities.
- **Five starts, one answer:** from (0.02, 0.3) to (1.5, 1.5), the SDs agree to 0.02% and the score to 0.00001.
- **Proof on made-up data (`proof.json`):** 15,120 rows and the same data split into 1,512,000 sparse rows give the same
  answer. Over 40 data sets with a true department SD of 0.8, the mean estimate is 0.81 and the interval holds the truth
  in 38. With a true SD of 0, 20 estimates average 0.03, so the program does not invent a department effect.

## What was known beforehand

`RULE.md` was committed before any real result was read. The brief had said that the published fit was wrong, that its
department SD was near 0.02 and that a correction existed; the corrected values were not known. The correction was opened
only after the blind numbers were committed (4e32223).

Two interruptions. The real fit was first started by mistake before the rule was committed, and was stopped with its
result unread. A power cut then ended the second run after the coefficients; they were committed, and a full rerun of
the same code gave an identical file. `compare.py` was written after both results were known.

## Files

`fitter.py`, `prove.py`, `run.py` (blind) and `compare.py`; `summary.json`, `coefficients.csv`, `profile.csv` and
`starts.log` (blind); `comparison.csv`, `comparison.json` and `holm_by_sd.csv` (after). To repeat:
`python run.py train.csv`, then `python compare.py train.csv` (about 18 minutes and 1 minute). `train.csv` holds the
2,278,657 development cells made from INE's 2018 microdata; it is not in this repository, so neither runs from a clone.
`python prove.py` does: it uses made-up data only and writes `proof.json`.
