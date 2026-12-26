# Rule: Part 4's side runs, fitted again without the variance fault (2026-12-26, before any side run)

Descriptive, computed after Part 4's results. It corrects a computing fault (`docs/checks/part4-variance/README.md`); it changes no data, term or reading rule.

## What is already known

- The published fits (`bam`, fREML, `discrete = TRUE`) lost the department variance. The corrected main run has a department SD of 0.59 to 0.60, a municipality SD of 0.80 to 0.82
  and an urban coefficient of −0.340. Its rows about people did not move; four municipal inputs pass Holm instead of three.
- The published side runs have been read: sections 4 and 5 of `docs/results-part4.md`, `reports/robustez/`.
- Expected, from the main run: rows about people hold; municipal rows and rates by department or identity move. No side run has been fitted again.

## Data

- The raw 2018 microdata, rebuilt with `src/rebuild.py` and `src/person_years.py`. The one part written again is the loader, because the project's own reads every department: here the 4 set-aside
  departments are dropped in the queries that read the files. The code stops if one is present in any table. Only the 18 development departments are ever written, outside iCloud and the repository.
- The 12 municipal inputs are taken from the main run's cells, already standardised on the development municipalities.
- **Checks that stop the work:** the rebuilt main cells equal the main run's cells, row by row; the run without the add-back has 78,047,224 person-years and 126,202 departures in 2008–2017.
- **A known difference in run (b).** The published draws took one random number per emigrant with an unknown year, in an order that included the closed departments. Dropping those first gives other draws from the
  same distribution. So this is a fresh set of 20 imputations, same seeds, not the published 20. The observed rates of the two sets are compared to show how much the draws alone move.

## Model and program

- **Model:** the published one: binomial logit, the seven traits (plus adult schooling in the extended run), the 12 inputs, normal intercepts by department and by municipality.
- **Program:** `docs/checks/part4-replication/fitter.py`, unchanged: Newton steps on every cell, the two SDs by Nelder-Mead on the Laplace restricted likelihood. Standard errors from the inverse penalised
  information, as mgcv's Bayesian covariance. It is not the published `bam` search.
- **Starts:** (0.02, 0.3) and (1.0, 1.0) for the main run and the three single runs; they must agree within 1% on both SDs and 0.01 on the criterion. Imputation 0 of run (b) gets both starts; the other 19 start at imputation 0's answer.
- **Proof first:** on the main cells the program must give a department SD of 0.585 to 0.605, a municipality SD of 0.80 to 0.825 and an urban coefficient of −0.340 ± 0.003. Otherwise no side run is fitted.
- **The fault reproduced:** each run is also fitted with the department SD held at 0.02 (the published main fit's value) and the published map. If that gives the published rates within 1%, a difference between published and corrected is
  the fault, not the cells. Reported either way; for run (b), on imputation 0 only.
- **Rates:** random effects at 0, then the corrected recalibration map (a, b), computed at full precision from the 18 corrected held-out folds in `~/gtm-work/part4-variance` (−0.797 and 0.840). One map for every run, as published.
- **Hidden groups:** the published limits (1,000 person-years, 10 events, complementary suppression); run (b) uses the main run's mask.

## The four runs

1. **Without the add-back:** 41 coefficients, Holm over the 12 inputs (normal p-values), the size reading rule of `docs/rule-part4-addback.md` applied again.
2. **Run (b):** 20 imputations; crossings 1 to 8 averaged, with their range. Coefficients pooled with Rubin's rules, which no published table has.
3. **Without unlisted households:** crossings 1 and 2.
4. **Extended model (adult schooling):** crossings 1, 2 and 9.

Runs 2 to 4 never published coefficients, so theirs are set beside the corrected main run.

## What counts as changed

- **A number** changes when it moves beyond its last printed digit in `docs/results-part4.md`.
- **A verdict** changes when a Holm value crosses 0.05, or when an odds ratio interval that excluded 1 now includes it, or the reverse.
- **A ratio statement** ("1% to 12% higher") changes when the corrected ratio to the corrected main run leaves the published range, or no longer reaches it, at the printed digits.
- Everything that changes is listed, also when it is small. What holds is listed too. Anything not finished is named.
