# Model (c) and the two readings of its graph rule

**Exploratory, computed after, 2026-12-30.** `RULE.md` was written after the main row was known, and says so. Its three amendments came after the other results were read; the third follows a cold audit of 2026-12-31, whose figures are in `audit.json` and `audit_intervals.csv`. No published number or verdict changes.

## Answer

- **No model beats the baseline (b) in either reading.** The gain of (c) stays under the 0.5-point bar in all four runs.
- **Whether (c) is calibrated depends on the reading.** As published it is not, in any of the four runs. With the other reading it is, in all four. The four runs share most of their data, so this is close to one result, and the slope is loosely known (main run 0.87, 95% interval about 0.25 to 1.28, departments resampled, computed after, from a cold audit). In the other three runs it is 0.81 to 0.94, with intervals from 0.23 to 1.32 (`audit_intervals.csv`; added 2026-12-31).
- **On the gap map, 6 of the 266 development municipalities change class** at the 90% level, and 2 at 95%.

**The two readings.** The pre-registration says that the graph of neighbours is "rebuilt over the training municipalities" in each fold (Amendment 3, item 6), and not how.

- **Edges dropped (published):** the graph of all 331 municipalities, without the edges that touch one outside the training set.
- **Triangulated again:** a new Delaunay graph of the training municipalities only.

Both leave out edges over 100 km. The rule's words allow both. Neither is called better here: the second was tried after the first one's result was known.
D-20, written before any prediction, counts 739 edges among the 266 development municipalities. That is the graph with edges dropped; a new triangulation has 784 (both before the 100 km limit; computed after, from a cold audit). The study's record therefore points to the published reading, though the rule does not say it.

## Results

| Run | Graph | Error, points | Household error | Gain over (b), 95% interval | Slope | Coverage | Calibrated |
|---|---|---|---|---|---|---|---|
| Main | **edges dropped (published)** | 3.46 | 2.53 | −0.01 (−0.80 to 0.57) | 0.70 | 88.3% | no |
| Main | triangulated again (computed after) | 3.24 | 2.16 | 0.20 (−0.13 to 0.52) | 0.87 | 87.6% | yes |
| Without split municipalities | **edges dropped (published)** | 3.34 | 2.34 | 0.09 (−0.47 to 0.53) | 0.76 | 88.8% | no |
| Without split municipalities | triangulated again (computed after) | 3.31 | 2.17 | 0.12 (−0.19 to 0.46) | 0.81 | 87.6% | yes |
| 2009 to 2018 | **edges dropped (published)** | 3.26 | 2.38 | 0.03 (−0.72 to 0.59) | 0.71 | 88.3% | no |
| 2009 to 2018 | triangulated again (computed after) | 3.06 | 2.03 | 0.23 (−0.10 to 0.53) | 0.88 | 88.0% | yes |
| Upper bound | **edges dropped (published)** | 3.88 | 2.84 | 0.08 (−0.72 to 0.70)* | 0.77 | 88.3% | no |
| Upper bound | triangulated again (computed after) | 3.72 | 2.49 | 0.24 (−0.24 to 0.60) | 0.94 | 87.6% | yes |

\* Corrected on 2026-12-26 to 0.10 (−0.68 to 0.70), `docs/checks/fit-audit/`. Calibrated means a slope of 0.8 to 1.2 and coverage of 80% to 97%. The slope without the split municipalities, 0.81, is just inside.
The four runs share most of their data, so four "yes" are not four independent answers. `scores.csv` has every row.
The two rows of the main run can't be told apart. Error, published minus new: 0.22 points, 95% interval −0.19 to 0.86 (computed after, from a cold audit).

**One fold holds more than all of the main run's gain in error;** over the other 17 together the new graph is slightly worse (computed after, from a cold audit).

**Gap map** (`gap_map.csv`), development municipalities only:

| Level | Published: more / less / neither | Triangulated again: more / less / neither | Change class |
|---|---|---|---|
| 90% | 15 / 16 / 235 | 15 / 18 / 233 | 6 |
| 95% | 10 / 13 / 243 | 9 / 14 / 243 | 2 |

None goes from "more" to "less" or back.

## Why the readings differ

**Not because dropping edges leaves municipalities alone.** In every fold 18% to 27% of the training municipalities lose a neighbour, but none loses all (`folds.csv`, in order of size, without codes). About 2% keep fewer than half of theirs. The predictions do not change more where more of them lose a neighbour (rank correlation −0.22 over 18 folds, described, not tested).
Most of this loss is common to all folds: it comes from the 4 departments set aside. They alone cost 19.5% of the 266 municipalities a neighbour, and the held-out department adds 2% to 8% (computed after, from a cold audit).

One slope of the model is lower with the graph triangulated again in all 12 folds where it can be recovered from the predictions (computed after, from a cold audit). The map term and the slopes explain part of the same pattern, so a small change of graph may move weight from one to the other. The change is therefore not special to the fold that holds the difference, and why that fold moves most is not shown here.

## Method and checks

- **Fits:** 72, the study's `src/glmm_pred.R` (`mgcv` `gam`, REML) in 18 folds of 4 runs, with the new graph. Scores, bootstrap and flags by `src/compare.py` and `src/gap_map.py`.
- **Control:** the same scoring gives the published row of (c) from the published predictions, and (b)'s published error in every run.
- **A far second start** for all 72: 71 reach the same answer (largest move 0.002 points). One, in the upper-bound run, had stopped early with a department SD near 0 and a warning; the far start is better and is used. Its row was 0.22 (−0.29 to 0.60) before.
- **A second program** (`docs/checks/fit-audit/laplace.py`, Nelder-Mead) finds no better answer in any of the 72; the largest gap is 0.000002 units. The rows are in `docs/checks/fit-audit/fits.csv` as `FG-...`.

## Not run

- **The 4 test departments stay closed.** Their predictions, their scores and their part of the gap map are not known under the other reading.
- The detectable gain, the reading-error draws and the later checks that use (c) were not run again. The seed check does not use (c).
- Part 2's map models have no folds. Their 200 refits without some departments drop edges, as their own rule says (`docs/rule-spatial-stability.md`).

## Run it

`graph_fits.py first`, `second` and `tables`, then `confirm.py` and `audit.py`; the commands are in their first lines. About 8 hours of processor time. The municipal predictions stay outside the repository.
