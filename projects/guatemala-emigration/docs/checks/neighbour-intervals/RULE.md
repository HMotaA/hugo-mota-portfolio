# Rule: is there an interval that keeps the 5% also when neighbours are alike?

Written and committed on 2026-12-30, before any simulation or fit of this check was run. The commit is local, not pushed.
**Exploratory, computed after:** every published result was known. Association, never cause.

## Already known when this was written

- `../holm-spread/README.md`: with every average association at zero and Holm at 5% over the 12 conditions, the published intervals report something in
  35.0% of hard datasets with no spread between departments. The recommended intervals (`../interval-coverage`) give 1.1% to 3.5% plain and 5.5% to
  7.4% hard, over spreads from 0 to 0.35.
- `../interval-coverage/README.md`: in the hard setting at 0.17, the recommended intervals reject too often alone for the border distance (11.1%), the
  distance to the capital (10.9%) and earlier emigration (8.6%). For the border distance, CR2 gave 6.4% and the wild cluster bootstrap 7.0%.
- So two of the four methods below (CR2, and the recommended one) are not blind choices.

## The candidates

All use the 12 conditions, each in its own theme's model. "Between df" is 18 departments, less one, less the theme's columns that have one value per
department: from 10 to 15.

| Name | What it is | Why it could work |
|---|---|---|
| A. `spatial_slope` | Random slope for the condition, plus department intercept, independent municipality effects **and** effects alike between neighbours (intrinsic autoregression on the 5-nearest-neighbour graph). For earlier emigration, no slope. Model-based error; t with Satterthwaite df, never above the between df | It estimates how alike neighbours are, instead of assuming that they are not |
| B. `spatial_jackknife` | The same model without the slope; delete-one-department jackknife, variances held at their full-data values; t on 17 | The jackknife needs no model of the slopes; the spatial term takes away what departments share |
| C. `cr2` | The published fit, CR2 error by department, Satterthwaite df | It held best for the border distance before; no spatial model needed |
| D. `between_df` | The recommended intervals, t on the between df in place of 17 | The cheapest change; the department means use up degrees of freedom |

- **A and B are fitted on a linearised model:** working values and weights from the published fit of the same theme, then exact REML for the variances.
  One full Laplace fit with a spatial term takes too long to repeat thousands of times.
- **Not tried, and why:** the wild cluster bootstrap (7.0% for the border distance before, and no spatial part); slopes alike between
  departments (no interval repairs it, `../interval-coverage`).
- **A and B use the same neighbour graph that the hard setting draws from.** That favours them, so a third setting, "other", draws another kind.

## The datasets

The simulator of `../holm-spread/study.py` (its README says how it was checked), with fresh seeds:
`SeedSequence([20261230, 50, setting, spread x 1000, chunk])`.

- **False findings:** plain and hard, spreads 0, 0.05, 0.10, 0.17, 0.25, 0.35: 12 cells, every average association zero.
- **Other neighbours:** hard, but municipality effects with a correlation of exp(-distance / 50 km), scaled to the same SD of 0.76 within
  departments; spreads 0 and 0.17. 2 cells.
- **Power:** spread 0.17, plain and hard. One condition real at a time, at its published size per SD: urban share -0.293, border distance -0.517,
  earlier emigration +0.717. Only that condition is tested.
- **Size:** 2,000 datasets per cell, in rounds over all cells. At a true 5% the 95% Monte Carlo error is then 1.0 point. No new round starts after 20:00
  local time. Under 1,000 per cell (1.4 points) no method can be said to pass.
- Fits that do not converge are kept and counted.

## Before anything is judged

1. **Reproduction:** the program of this check, on the seeds of `../holm-spread`, must give the published intervals' 35.0% (hard, no spread) and the
   recommended ones' six hard rates (7.2, 6.8, 7.4, 7.3, 6.3, 5.5) back, each within 0.1 points, 3,000 datasets per cell.
   With the fresh seeds, the same 24 rates must agree within 3 combined standard errors.
2. **Real data:** the program's published and recommended estimates and errors are within 0.01 of the study's. Its CR2 is within 0.01 of the known ones.
   With no spatial term, the linearised random slope is within 0.03 of the full fit, estimates and errors.
3. **mgcv,** a second program, fits model A on the real data for the urban share and the border distance. The estimates, errors and SDs are shown side by side.

**Planted methods that must fail** the rule below: (a) B with 1/18 in place of 17/18; (b) the published intervals. If one passes, no verdict is given.

## The pass rule

N is the number of datasets in a cell. A method passes only if all four hold:

1. **False findings, each cell:** in all 12 cells, the share of datasets with any finding after Holm is at most 5% + 1.96 x sqrt(0.05 x 0.95 / N). With
   2,000 that is 6.0%. A method whose true rate is exactly 5% everywhere would fail this by bad luck in at most about 1 of 4 tries.
2. **False findings, together:** the average over the 6 plain cells, and over the 6 hard cells, is at most 5% + 1.96 x sqrt(0.05 x 0.95 / 6N).
3. **Coverage of the single 95% intervals:** in every cell, the average over the 12 conditions is at least 94%, and no condition is under
   93% - 1.96 x sqrt(0.93 x 0.07 / N). In the power cells, the interval of the real condition is held to the same floor.
4. **Power:** the share of datasets in which the real condition passes Holm's first step (p at most 0.05 / 12), averaged over the three, is at most 10
   points under the recommended intervals on the same datasets, in each of the two settings.

**The other neighbours** are not part of the rule: a method that passes but goes over the limit of line 1 there is called "passes only if neighbours are alike in the
way it assumes", and is not recommended.

- **If several pass,** the one with the most power (line 4, average of both settings) is named.
- **If one passes,** it is applied to the real 12 conditions, exploratory, computed after. The page says what would change in the reading. No published number changes.
- **If none passes,** the page says so in its first line, and what each failed on. That means: none of these four, not that no method can. The recommended
  intervals stay, with their known excess in the hard setting. The real data are then not analysed with any of the four beyond the checks above.
- No new method and no new limit is added after the results are read, unless by a dated amendment that says so.

## What will be reported whatever comes out

All cells and all methods with Wilson 95% intervals; single tests by condition; power; checks 1 to 3; the planted methods; fits that failed; what was not
done. Nothing about any single department is computed for show or written.

# Amendment, 2026-12-30, about 19:55: a fault in the program, found after the first tables were read

**Written after the results were read.** The step that makes the working values did not reach its answer in a few simulated datasets (13 of 32,000, at 0.05 off or more,
counting a power dataset once), and the program did not flag it. Methods A, B, C and the planted 1/18 then gave absurd estimates there. No other method uses that step, and the fits of the real data are not affected.

- **Change:** the step now tries a second start if the first fails, and a failure is counted as a fit that did not converge.
- **Only the parts that hold such a dataset are run again,** with the same seeds. The page gives the verdicts before and after. No method, limit or setting changes.
- **Also disclosed:** the tables were first printed with 39 of the 40 rounds (1,950 datasets per cell); the last round was already running. The rule's 2,000 are used.

**Correction to this amendment, the same evening:** the final count is 15 datasets, not 13, in 15 of the 640 parts: every dataset in which the step's estimate was off by more than 0.005. All 15 parts were run again.

**Correction, 2026-12-31:** the heading of this amendment says "about 19:55". The commit that holds it is from 19:49 on 2026-12-30, before the parts were run again.
