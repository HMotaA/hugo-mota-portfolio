# Rule: how far does the other reading of model (c)'s graph reach?

Written 2026-12-30. Local commit, not pushed. **Exploratory, computed after.** It changes no published number and no verdict, whatever comes out: the published row of (c) stays the study's answer, and the other reading is shown beside it.

**The two readings.** `docs/prereg-part2.md` §5 says that the graph is "rebuilt within each fold's municipalities", and Amendment 3, item 6, that (c) uses "the capped graph rebuilt over the training municipalities". Neither says how.

- **Edges dropped (published, `src/glmm_pred.R`):** the Delaunay graph of all 331 municipalities, without the edges that touch a municipality outside the training set.
- **Triangulated again:** a new Delaunay graph of the training municipalities only. Both leave out edges over 100 km.

**Already seen when this was written** (all from a code review of the same day):

- (c) with the graph triangulated again, 18 folds, one start: error 3.24 points, household error 2.16, gain over (b) 0.20 (−0.13 to 0.52), slope 0.87, coverage 87.6%, calibrated by the rule. Published: 3.46, 2.53, −0.01 (−0.80 to 0.57), 0.70, 88.3%, not calibrated.
- Nearly all the difference is in one fold. There, both graphs' fits reached the same criterion (REML) from two starts each, and one slope of the model falls from 0.47 to 0.18.
- The number of edges of both graphs in each fold.

So the main row can't be a test. What follows is new.

## What is run now

1. **A second start** for the 18 fits with the graph triangulated again: the same `mgcv` call, started from a department SD of 1.2, a municipality SD of 0.05 and a map-term SD of 0.3, far from the usual answers.
   "The same answer" means that no prediction moves by more than 0.1 points. Where one does, both REML values are computed, the lower one is used, and the page says so.
2. **The gap map** (`src/gap_map.py`, unchanged) for the 266 development municipalities, with these predictions. Only counts are published: how many are flagged, and how many change class, at 90% and 95%. No place is named.
3. **The three sensitivity runs** of `docs/rule-sensitivity.md` for (c) only, one start each: without the split municipalities, 2009 to 2018, and the upper bound. (b) is refitted beside it and must equal the published scores.
4. **The mechanism:** for each fold, how many training municipalities lose at least one neighbour, more than half of them, or all, when edges are dropped. Folds are listed by size of the loss, without a department or a number of municipalities that would give it away.
   Also the rank correlation (Spearman) over the 18 folds between the share that lose a neighbour and the mean change of the predictions. 18 folds are few: it is described, not tested.

**Not run:** the 4 test departments, which stay closed, so their predictions, their part of the gap map and the test scores are not known under the other reading; the seed check (it reruns only the Gaussian processes, which use no graph); the detectable gain; the reading-error draws.

## How each outcome is worded

- **Main row:** both rows, always together, the second labelled "computed after". Neither is called better or right.
- **"No model beat (b)":** by the rule's own bar, a gain of at least 0.5 points with an interval above 0. If (c) passes it in any run under the other reading, the page says "under the other reading, (c) would have beaten (b)" in that run, in its first lines.
- **Calibration:** "not calibrated" is said to depend on the reading if the verdict differs in the main run; for the other runs the number that differ is given.
- **Gap map:** if any class changes, its page gives the counts and says that these flags depend on the reading. If none does, it says that.
- **"Nearly all in one fold"** is written only if that fold holds at least nine tenths of the difference in the summed error. No figure for that fold alone.
- **Mechanism:** if few municipalities lose more than half of their neighbours (under 5% in every fold), "holes in the graph" is not offered as the explanation.

**Control.** The same scoring code on the published predictions must give the published row at its printed decimals. If it does not, stop.

## Amendment 1 — 2026-12-30, after the results of all four runs were read

**What happened.** One of the 18 fits of the upper-bound run gave the study's own warning: "random-effect SD near 0, check it with a second search" (`src/fit_check.R`). In the published version of this run one fold had stopped early in the same way (`docs/checks/fit-audit/`). No other fit of the four runs gave a warning.

**Change.** The 18 folds of the upper-bound run are fitted again from the far start of point 1, and read by the same rule: where a prediction moves by more than 0.1 points, the fit with the lower REML is kept, and the page says so. The upper-bound row read before this, with that fit in it: error 3.74 points, gain 0.22 (−0.29 to 0.60), slope 0.92, calibrated.
The other two sensitivity runs keep one start each.

## Amendment 2 — 2026-12-30, after the same results were read

**What happened.** The study's gate for fits asks that every variance behind a published figure be confirmed by a second method. These figures are published on a check's page, so it applies.

**Change.** (1) The far start of point 1 is run for all four runs, so none keeps one start only. (2) Each of the 72 fits is then checked by the study's second program, `docs/checks/fit-audit/laplace.py`: the same criterion written apart from `mgcv`, searched by Nelder-Mead from the SDs found and from two other starts.
A fit is confirmed if no better answer is found by more than 0.1 units. One that is not is listed, and its better answer is used. The rows go to `docs/checks/fit-audit/fits.csv`.

## Amendment 3 — 2026-12-31, after a cold audit of the results

**What happened.** An audit reproduced every figure and confirmed the 72 fits. It asked for six corrections of wording. Its own figures for them were read before this was written, so none of what follows is a test.

**Change.** `audit.py` computes these again, with this check's code, and each is labelled "computed after, from a cold audit":

1. The 95% interval of the calibration slope in the four runs, and of the main run's difference in error between the two graphs. Departments are resampled with the study's draws (`src/compare.py`: 2,000, same seed).
2. Whether one fold holds more than all of the net difference in error, and whether the new graph is worse over the other 17 together. Only yes or no is written.
3. In how many folds the slopes of the model can be recovered from the held-out predictions, and in how many of them the slope spoken of above is lower with the new graph. A count only.
4. The edges among the 266 development municipalities in both graphs, before the 100 km limit, to compare with D-20 in `docs/data-decisions.md`.
5. How much of the loss of neighbours comes from the 4 departments set aside, and how much the held-out department adds.

**No figure for one fold is given on any page.** The slope figures under "Already seen" break that; they stay because committed text is not edited, and they should not be quoted. What they were used for, an explanation of why that fold moves most, is withdrawn.
