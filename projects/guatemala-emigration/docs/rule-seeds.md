# Rule: seed sensitivity (ds-audit E2), committed before the run (2026-12-09)

The first `ds-audit` (`docs/ds-audit-parts1-3.md`, E2) found two results that depend on random seeds and were run
on one seed only:
- the Gaussian process (models (e) and e_lineal), whose optimiser restarts depend on the seed;
- the Part 3 bootstrap stability (median ARI), whose resamples and starts depend on the seed. For k = 2 it is 0.84,
  close to the 0.8 bar.

This file fixes what is rerun and what would count as "the finding changed", before any rerun result exists.

## What is rerun (`src/seed_check.py`, B-017)

1. **GP:** both versions, in all 18 development folds, with 3 more seeds per fold. The seeds come from
   `SeedSequence(20261208)`, stream 6 (streams 0–5 are used), spawned once per replicate and then once per fold.
   Each replicate is scored with the formulas of `src/compare.py` (MAE, calibration slope, 90% coverage,
   "calibrated").
2. **Part 3 stability:** the median ARI for k = 2 and k = 3 on the 266 development municipalities, with 200
   bootstrap refits of 5 starts, using streams 6, 7 and 8 of `SeedSequence(20261210)` (streams 0–5 are used or
   reserved). The labels are the main fit's, exactly as in `src/types_muni.py`.

## What counts as "the finding changed"

- **GP:** any replicate flips the "calibrated" verdict of (e) or e_lineal, **or** e_lineal's municipality MAE
  range over the 4 seeds (the original plus 3) reaches (b)'s 3.447 points.
- **Part 3:** any k = 2 median ARI below 0.8, or any k = 3 median ARI at 0.8 or above.

## In every case

The spread (minimum to maximum over the 4 seeds) is reported beside the original numbers. The original results are
not replaced: they stay the pre-registered ones, and this run is labelled "seed sensitivity, computed after".
