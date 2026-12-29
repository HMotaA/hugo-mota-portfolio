# Rule: a second program for the intervals that leave out each department (2026-12-26, before any fit of this check)

Descriptive, computed after Part 4's results. It checks a published correction (`docs/checks/part4-variance/README.md`)
and extends its stricter intervals to the side runs (`docs/checks/part4-robustness/`). No data, term or reading rule changes.

## What is already known

- **The numbers to check have been read:** `coeficientes.csv` and `pendientes.csv` of the correction, and the side runs'
  coefficients with the model's own intervals. With those, four municipal conditions pass Holm (earlier emigration,
  education, farm work, urban share); with each department left out, none does (smallest Holm p 0.16).
- **This is not blind, and agreement is expected.** The same program already fitted the 18 leave-one-out fits for
  `docs/checks/fit-audit/`, to judge the search: the published worst one is 0.22 units short, and no coefficient of it
  moves by more than 0.0021. Nobody had made intervals from those fits. Here they are fitted again from other starts.
- The second program gave the same full fit: SDs 0.591 and 0.818.
- Not known: any leave-one-out fit of a side run, any slope beyond the four published.

## Program and data

- **Program:** `docs/checks/fit-audit/part4.py`, class `Part4`, unchanged: exact Laplace restricted likelihood (REML)
  from every cell, Newton steps for the coefficients, Nelder-Mead over the log SDs. No mgcv.
- **Data:** the cells of `docs/checks/part4-robustness/cells.py` (main, `sin`, `sens`, `ext`, `b_00` to `b_04`), 18
  development departments only. No sealed file is read. The 12 inputs keep the scale of the main run in every fit.
- **Starts, two per fit** (department, municipality, slope): (0.2, 0.4, 0.1) and (1.2, 1.2, 0.6). They agree when both
  SDs are within 1% and the criterion within 0.01. An SD under 0.05 is compared by the criterion only. If they do not
  agree, a third start (0.6, 0.8, 0.3) is added, the best is kept and the fit is listed.
- **A fit fails** if the gradient at its answer leaves a Newton step over 0.00001. A failed fit is reported, never dropped.

## Proof first

The full main fit must give a department SD of 0.591 and a municipality SD of 0.818 (each within 0.002) and an urban
coefficient of -0.339 (within 0.001). Otherwise nothing else is fitted.

## The four parts

1. **Main run:** 18 leave-one-out fits. For each of the 41 terms, jackknife error = sqrt(17/18 x sum of squared
   distances from the full estimate), as the correction does; interval with t, 17 degrees of freedom; Holm over the 12 inputs.
2. **Slopes that may differ by department:** women, education, farm work, urban share, then the other eight inputs. All
   on the full main cells, one at a time, a slope independent of the department intercept, model error with t(17), as `pendientes.csv`.
   Holm over the 12 inputs is added. Earlier emigration takes one value per department, so its slope cannot be told
   from a department effect; it is fitted, reported and not read.
3. **Side runs:** the same jackknife for `sin` (without the add-back), `sens` (without unlisted households), `ext`
   (adult schooling) and the bounding run. The bounding run uses its first 5 imputations: jackknife variance averaged over
   the 5, plus 1.2 times the variance between them (Rubin), t(17). The full fits are also set beside the published ones.
4. **Influence** (main run): for each of the four conditions, the 18 shifts (left-out estimate minus full estimate) by
   size, as a ratio of odds ratios; the share of the jackknife variance that the largest one and the largest three carry; and in how many
   of the 18 fits the condition still passes Holm with the model's own interval (normal p-values).
   Departments are given by rank, not by name or code: the published pages name departments for the recalibration
   map, not for these conditions.

## What counts as different

- **A printed digit:** an odds ratio or an end of its interval that prints differently at the precision used in
  `docs/results-part4.md` section 4 or the correction's README (2 decimals; 1 decimal for terms printed so), or a Holm value that
  prints differently (2 decimals; 3 for the values printed so).
- **A verdict:** an interval that includes 1 in one program and not in the other, or a Holm value on the other side of 0.05.
- **Agreement of the programs:** every coefficient within 0.05 of its jackknife error and every jackknife error within 5%.
- For the side runs there is no earlier jackknife. The comparison is with their published intervals (the model's own):
  which exclude 1 and which pass Holm, and whether each verdict is the main run's.
- Everything that differs is listed, however small. What is not finished is named.
