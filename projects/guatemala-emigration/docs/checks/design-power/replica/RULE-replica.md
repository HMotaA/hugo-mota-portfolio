# Rule of the replica (written 2026-12-30, 17:40, before any simulated result; the colleague's code, results and report unopened)

Exploratory, computed after the study. No real municipal outcome is read: from `dataset_dev.csv` only 2002 input columns, department, and the household count.

## World
logit p = mu + 0.717 z + f(X) + u_dep + k (log n - mean) + v; households Y ~ Binomial(n, p).
- z: the 18 real department rates of 1992-2002 emigration (public 2002 table), standardised over the 266 municipalities, with the 18 real sizes. Not Gaussian draws.
- X: 11 Gaussian conditions, department part (correlated with z as in the inputs) plus municipal part. f is linear in X and z, with z's share removed, so (b) is unharmed by it.
  Weights are random directions, constrained so that f explains the same share of the department and of the municipal variance.
- Combination signal: product of two such indexes (primary) and product of two single conditions (secondary). What f explains is taken out of u and v.
- mu, k: solved for household rate 3.83% and mean municipal share 5.29%. The municipal SD 0.845 contains the size pattern.
- **Level.** World A ("matched"): both SDs times one factor so that (b)'s mean simulated MAE in the full procedure is 3.45. World B ("as fitted"): factor 1. If B is already within 0.05 of 3.45, only B is run.
  A is read first; B is there to find causes of differences.
- True gain = MAE of the best predictor knowing z (median) minus MAE of the best knowing z and X (median), endless population, solved by Monte Carlo.

## Procedure
Leave one department out, 18 folds. (a) household-weighted mean; (b) binomial GLM on z; (c) binomial multilevel model, Laplace REML, department and municipality effects, prediction from the fixed part
(no spatial term: the world has no spatial pattern); (d) boosting, own C code, study's settings, **full** inner leave-one-department-out tuning, stopping rule of the study;
(e), (e-linear) ARD Gaussian processes, own gradients, few starts instead of 11. If the clock is short the GPs run in fewer datasets, said so.
Pass: gain at least 0.5 in pooled municipality MAE and 2.5% percentile of 2,000 department resamples above 0. "Reports a gain" = any of the five; also (c) or (d) alone, and each model.

## Cells
True gain 0, 0.5, 1, 1.5 straight line; 1 combination. 300 or more datasets each. Random 18 folds at true gain 0 on the same datasets (inner tuning also on random groups), interval by department and by municipality.
Wilson 95% intervals. Two shares agree when the 95% interval of their difference (Newcombe) contains 0.

## Checks before reading
Own (c) against mgcv, (d) against scikit-learn with the study's tuning, (e) against scikit-learn's likelihood; planted zero and planted large gain through the pass rule; null of (b) against 3.45, (a) against 4.00.

## Amendment 1 (2026-12-30 17:38; a handful of World B datasets had run, one line of one of them seen, no share read)
- The product of two indexes, as first written, put 80% of its variance inside departments and could not reach 1 point (ceiling 0.94). Now each index has a larger department share, so the
  product explains the same share of the department and of the municipal variance, as the straight-line signal does. The product cells already run are set aside in `dropped/`, unread.
- Calibration: factor 0.889 for World A (calib.txt). As fitted, (b)'s mean MAE is 3.77.

## Amendment 2 (2026-12-30 19:53; after both freezes and after reading the colleague's REPORT.md, not their code)
Search for causes, World B, true gain 1, first 200 datasets, same seeds as the frozen run, one change at a time: z = earlier emigration drawn as 18 normals; X unrelated to z;
index weights drawn evenly over functions (whitened) instead of evenly over conditions; department and municipal parts of the index scaled separately, weights unconstrained. These numbers explain; they replace nothing.
