# Rule: do intervals that refit the recalibration map in every resample hold the truth?

Written on 2026-12-28, before any interval of this kind was made on the simulated data of this project or on the real cells.

**Designed after earlier results were seen**, so this is descriptive, computed after. Already known:
- `docs/checks/rates-coverage/`: the published intervals, which keep the map fixed, hold the truth about 70% to 80% of the time, and 42.8% in `heavy` for departments like them.
- The cautious interval there (departments left out one at a time, t with 8.6 degrees of freedom) held 97% to 99% for departments like them, and 83.9% in `heavy`.
- An independent reviewer's own, simpler simulation gave 97.7% to 98.7% for percentiles with the map refitted, for departments like them, and 88% to 95% for the departments at hand. It had no setting with extreme places. That is why this interval is tried.

## Estimand

The yearly rate of leaving of each group shown in `reports/probabilidades/cruce_1.csv` to `cruce_8.csv`, after the map, as in `../rates-coverage/RULE.md`. Two truths decide:
1. **These 18 departments:** the group's true rate in them, with the effects they were given.
2. **Departments like them:** the average of that rate over 4,000 new draws of place effects, same people and sizes.

"A typical place" is not a target: the map moves the rates away from it (known).

## The procedure

For each of the 200 published resamples of 18 departments (`src/part4_final.draw`):
1. **Fit** the model on the resample. A department drawn twice counts as two. The department spread is searched again; the municipality spread stays at its full-fit value (as in the corrected refits).
2. **Held-out predictions, made again inside the resample.** For each distinct department drawn, fit the model on the resample without **all** its copies, and predict its cells with place effects at 0.
   Leaving out one copy only would let its twin into the fit, and the predictions would not be held out. The spread is searched again in each of these fits too.
3. **Fit the map** logit rate = a + b × logit prediction (binomial, one a and one b) on these held-out predictions, all years, each department's cells counted as often as it was drawn.
4. **Rate:** the fit of step 1, mapped with the a and b of step 3, place effects at 0, averaged by the person-years of 2008–2017 of the 18 real departments (as published).

The point is the corrected rate with its own map. It does not change.

A resample leaves about 11.6 distinct departments, so its maps are fitted on predictions from about 10.6. This may move the refitted rates away from the point. The share of refits under the point is printed.

**Failures.** A resample with a fit or map that fails is dropped and counted. If more than 10 of the 200 fail, the dataset counts as a miss. Every warning is kept in the log and counted in the table.
The number of refits whose spread stops at an end of its search grid is counted too.

## Intervals (95%)

| Name | How | Role |
|---|---|---|
| **R1, map refitted, percentile** | 2.5 and 97.5 percentiles of the 200 rates | **main** |
| **R2, map refitted, spread** | rate × exp(± t17 × SD of the log refits × √(18/17)) | second candidate |
| Published procedure | the same 200 refits, map fixed, percentiles | comparison |
| Cautious interval | departments left out one at a time, map refitted, t with 8.6 degrees of freedom | comparison |
| **Planted** | R1 made half as wide, on the log scale | must be called too narrow |

## Settings, size, seeds

The same six as before, all deciding: `equal`, `low`, `high`, `heavy` (extreme places), `alike`, `closest`. They are defined in `../rates-coverage/RULE.md` and used unchanged.

- **1,000 new datasets per setting**, numbers 100,000 to 100,999 (not used before), whatever they show. The 4,000 draws for the second truth are the saved ones.
- If the time does not allow 1,000, the number is cut for all settings alike, before that setting is read, and said.
- All four intervals are made on the same datasets. A dataset is one draw in every Monte Carlo error.
- Order: simulation first; then the real cells, once.

## The shortcut

All the fits of a dataset reuse the full fit's linearisation. `prove.py` compares R1 with refits that are linearised again until they settle, in the resamples and in every held-out fit inside them:
6 new datasets (3 of `closest`, 3 of `heavy`, from 900,000 on), before any coverage is read, and the real cells after the simulation.
**It passes** if the median ratio of log widths is within 5% of 1 over the six together and on the real cells, and within 10% in each dataset. If not, no coverage is read until the reason is found; if it stays, the full refit is used on fewer datasets.

This is penalised quasi-likelihood (the method of mgcv's `bam`), not R itself. R refits of this kind (about 2,500 fits per dataset) are not made.

## How it will be read

**Can the simulation be believed?** In `equal`, all must hold: women against men with the model's own interval 93.5% to 96.5%; the planted interval called too narrow for both truths;
the published procedure within 4 points of the earlier check (81.2% and 75.9%).

**Coverage** is the average over the 250 groups of crossings 1 to 7, in each setting and for each truth. Crossing 8 is reported only as an average.
- **Stands:** its Monte Carlo interval is all at 93% or more. **Near:** it crosses 93%. **Too narrow:** all under 93%.
- **Good enough:** stands or near for both truths in all six settings, and at most 1 group in 10 held less than 90% of the time in any setting.
- Coverage above 97.5% is called **wider than it needs to be**: safe, not exact. It is never written as "95%".

**Which interval the pages should quote:**
1. If one or more of R1, R2 and the cautious interval are good enough: the one with the lowest median width in `closest`. If R1 and R2 are within 2% of each other, R1.
2. If none is good enough: the one that is good enough in the five settings without `heavy`, narrowest first, but only if it does no worse than the cautious interval in `heavy` for both truths (within 2 points).
   The proposal must then say how often it holds the truth when a few places are extreme.
3. If neither happens: no change is proposed, the cautious interval stays, and the README says "refitting the map in every resample did not fix the intervals", with the numbers.

**No published interval is replaced.** This is a check beside them. The owner and the coordinator decide what the pages say.

## Expected, so that it can be wrong

R1 should hold departments like them more than 95% of the time in five settings, because the refitted map is noisy, and less than 93% in `heavy`. For these 18 departments it should do a little worse in `alike` and `closest`, where groups depart from the model.

## Privacy

Real cells: only intervals of the groups already shown, crossings 1 to 7, and totals over groups. No map, rate or error of a single resample or of a fit without one department is written or printed.
