# Prediction comparison: can 2002 conditions predict a held-out department's 2008–2018 emigration?

Pre-registered: plan §5 steps 5–7, `docs/prereg-part2.md` amendments 2 and 3 (committed before any prediction was
scored). Source tables: `reports/prediccion/` (`src/compare.py`, `src/predict_*.py`, `src/glmm_pred.R`). 18 folds,
each holding out one whole development department; 266 held-out predictions in all. The locked test departments were
not used.

## Answer

**No model beat the baseline that uses only earlier emigration (b).** The rule needed a gain of at least 0.5 points in
mean absolute error with a 95% interval above zero. The best gain was 0.32 points, with an interval from −0.13 to
+0.72: "no detectable improvement at this sample size".

| Model | MAE, points (municipality-weighted, primary) | MAE, points (household-weighted) | Gain over (b), 95% interval | Calibration slope | 90% interval coverage | Calibrated |
|---|---|---|---|---|---|---|
| (a) national mean | 4.00 | 3.39 | −0.56 (−1.11 to +0.02) | not meaningful* | 90% | no |
| **(b) earlier emigration only** | **3.45** | 2.95 | — | 1.16 | 89% | **yes** |
| (c) multilevel model, all inputs, spatial term | 3.46 | 2.53 | −0.01 (−0.80 to +0.57) | 0.70 | 88% | no (slope) |
| (d) gradient boosting | 3.25 | 2.33 | +0.19 (−0.59 to +0.78) | 0.75 | 89% | no (slope) |
| (e) Gaussian process, all inputs | 3.95 | 3.19 | −0.51 (−1.26 to +0.01) | 0.06 | 79% | no |
| (e) Gaussian process, earlier emigration as linear mean | 3.13 | 2.31 | +0.32 (−0.13 to +0.72) | 0.76 | 83% | no (slope) |

\* (a) predicts one value per fold, so its slope only reflects 18 fold means; it is shown, not read.

## Reading

- Base rate is 3.83%; a typical miss of 3.1 to 3.5 points is close to the rate itself. Once a department is
  unseen, the 2002 inputs account for little of how municipal emigration varies.
- The richer models (c, d, e-linear) do better on the **household-weighted** score (2.3–2.5 vs 2.95 points): they
  fit large municipalities better. That score is secondary by pre-registration and decides nothing.
- They are **over-confident in spread**: slopes 0.70–0.76 mean their predictions vary more than the outcomes do.
- The Gaussian process with earlier emigration inside the kernel fails (slope 0.06): a department-level value acts
  like a department label, which a held-out department cannot use. Putting it in the linear mean fixes that, as the
  plan anticipated.
- Boosting's inner tuning stopped early in every fold (50 to 200 trees at learning rate 0.05; depth 2 in 11 folds).

## Checks

- **Exact reproduction:** the committed code's four output files are byte-identical to the hidden reference run.
- **Independent recompute:** the MAE of (a) and (b) recomputed in R with its own fold loop: 4.002887 and 3.447077,
  equal to six decimals.
- **Rules before results:** amendment 3 (comparison details) was committed and pushed before any prediction was
  scored; one run was stopped for processor overload before it wrote any result, and restarted with the same models and only one math thread per worker.
- **Test departments** stay locked until plan step 9.

## Second readings (`src/summaries.py`, B-012)

**Length-scale rule (plan §5 (e), first GP run).** An input is read only if it ranks in the top 3 by shortest length
scale in at least 80% of the 18 folds (`reports/prediccion/escalas_gp.csv`): distance to the Mexican border (18 of 18),
distance to the capital (17) and earlier emigration (17). No theme index passes (Services and Mayan language 1 each).
**Caveat:** this run is the miscalibrated one (slope 0.06), so the reading says what that GP leaned on, not what drives
emigration; it agrees with the per-theme models only in pointing at geography and earlier emigration.

**Errors per held-out department** (`reports/prediccion/errores_departamento.csv`, mean absolute error in points):
- Department 13 (31 municipalities, the largest fold) has the largest misses for every model: 5.7 (e, linear) to
  9.5 (a); department 9 (24 municipalities) is next, 5.0 to 8.1.
- Model (c) fails on department 17 (12 municipalities): 7.1 points against 0.75 to 1.6 for the others; its fixed part
  extrapolates badly there. Model (d) fails on department 8 (8 municipalities): 6.5 against 1.7 for (a).
- No model is best everywhere, which is what the wide intervals of the comparison already say.
