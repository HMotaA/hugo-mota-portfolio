# Rule: residual checks for the Part 2 models (ds-audit C4), committed before the run (2026-12-09)

The first `ds-audit` (`docs/ds-audit-parts1-3.md`, C4) found that the per-theme models behind the Part 2 claims were
never checked against the data. Their overdispersion is handled by a municipality random effect, but nobody checked
whether their linear form fits, or whether their residuals cluster on the map. This file fixes the checks and what a
result means, before any check is run.

## What is computed (`src/residual_checks.py`, B-018)

- **The residual:** for each of the 12 Part 2 models (`src/part2.py` `model_specs`), the municipality random effect
  (its posterior mean, from `src/spatial.R` mode `re`: the same formula as `src/glmm.R`, `gam`, REML). With an
  observation-level random effect, this is the part of each municipality's outcome the model does not explain.
- **Curvature,** per model and per focal input (the theme's own variables; for the two direct models, the theme's
  variables): ordinary least squares of the residual on the input and its square. The p-value of the square is
  Holm-adjusted across all model-input pairs.
- **Deciles:** the mean residual (and its standard error) in each tenth of each focal input, reported as a table.
- **Map:** Moran's I of each model's residual on the Delaunay graph (100 km cap), 999 permutations, as in
  `src/spatial.py`.

## What a result means

- **Curvature (Holm p < 0.05):** the linear form of that input is questioned. The claim gets a note, and the model is
  not changed without a dated amendment.
- **Moran's I (p < 0.05):** the model's residuals cluster on the map. That is expected after the primary model's
  result (I = 0.18) and is already covered by the spatial sensitivity. The value is reported per model.
- **Deciles:** described, not tested.

Every result is labelled "diagnostic, computed after".
