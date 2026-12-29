# Rule: does Part 2's urban share hang on one department? (2026-12-26, before any of these fits)

Asked after `README.md` found that Part 4's urban share does. Descriptive, computed after Part 2's results.

**Already known:** the published fits; the range of the 18 leave-one-out estimates of the urban share, -0.33 to -0.19
(`docs/checks/cluster-intervals/part2_departments.csv`); its interval with departments left out, -0.54 to -0.04.
Not known: which department gives the end of the range, and any interval or Holm value without it.

**Fits:** Part 2's own models (`src/glmm.R`, gam REML) on the 266 municipalities, without each of the 18 departments in turn.
Inputs keep their published scale. The full fit must give the published estimates (within 0.000001).

**Read, for the four conditions that passed Part 2's rule:** the shifts by rank, the share of the jackknife variance that the first
one carries, and in how many of the 18 fits the condition excludes 0 and passes Holm over the 12 coefficients with the model's own
interval (normal). For the urban share also: the random-slope interval (t, departments minus 1 degrees of freedom) and the fits
with a spatial term, on both graphs, without the department that moves it most, and whether that is the department of Part 4.

**"Firmest" changes** if, without one department, the urban share no longer passes Holm with the model's own interval, or no longer
excludes 0 with a spatial term. If it holds in all 18, the pages say so. Departments are not named.
