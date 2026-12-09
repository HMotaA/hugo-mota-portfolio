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

- Base rate is 3.83%; a typical miss of 3.1 to 3.5 points is close to the rate itself. Municipal emigration varies
  far more than 2002 conditions explain once a department is unseen.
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
- **Not done:** the length-scale reading of plan §5 (e) and per-department errors are in `predicciones.csv` and
  `ajustes.json` but not yet summarised; the test departments stay locked until step 9.
