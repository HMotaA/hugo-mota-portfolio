# Rule: full-covariance check of the municipality types (ds-audit C5 open item), committed before the run (2026-12-15)

The Parts 1–3 audit (`docs/ds-audit-parts1-3.md`, "Still open" item 3) notes that the Part 3 municipality types come
from a mixture with diagonal covariance (design-part3 §2, mclust "VVI"), while some of its 12 inputs are strongly
correlated. A diagonal model can split correlated inputs into extra types instead of modelling the correlation. This
file fixes the check before it is run.

## What is fitted (`src/gmm_full_check.py`)

- **Same data and scaling as the main run:** the 266 development municipalities, the 12 inputs of
  `src/types_muni.py` `INPUTS`, standardised on the development rows (`src/types_muni.py` `main`, via
  `src/step9.py` `test_frames` and `predict_base.standardise`). The test municipalities are not used.
- **The model:** scikit-learn `GaussianMixture(covariance_type="full", reg_covar=1e-6, max_iter=1000, tol=1e-6,
  n_init=20, init_params="kmeans")`, with the **same seed per k** as the main run (`gmm_types.child_seed(0, k − 1,
  9)`), so the two covariance forms differ only in their covariance.
- **Fits:** k = 1..9, both forms (the diagonal fits are the main run's, refitted with the same seeds), on the same
  standardised data.

## What is compared, and what "held" means

1. **BIC by k, both forms** (lower is better). Reported as a table; the full form's best k is named.
2. **At k = 2** (the only split that reproduced in the main run): the adjusted Rand index (ARI) between the full and
   the diagonal assignment of the 266 development municipalities, and each full-covariance type's share of households
   with an emigrant (2008–2018, lower bound, household-weighted, as `types_muni.shares` computes it for the main run),
   with its interval.
3. **Held** if both hold: ARI ≥ 0.8 (the main run's stability bar), **and** the full-covariance type that matches the
   diagonal type 2 (the one with the higher share; matched by largest overlap) also has the higher share. **Changed**
   otherwise. If the full form's BIC prefers k = 1, that is reported as "no structure beyond correlation" beside the
   verdict.

**Disclosure (2026-12-15).** This text was written at 09:21:34. At 09:22:11, before it was committed, the judge ran
the hidden reference once on the real development data to check that it runs, and saw its output (the BIC table, the
k = 2 ARI and the reading). Nothing above was changed after that run. The committed output comes from the coder's
module, compared with that reference run.

The main run's result and its status ("unstable by the rule") do not change either way. Every number here is labelled
"robustness check, computed after".

## Outputs

- `reports/tipos_municipios/full_cov.csv`: `k, bic_diag, bic_full`.
- `reports/tipos_municipios/full_cov_resumen.json`: the full form's best k, the k = 2 ARI, the shares per full type
  with intervals, the matched type, and `lectura` (`se mantiene` or `cambia`).
