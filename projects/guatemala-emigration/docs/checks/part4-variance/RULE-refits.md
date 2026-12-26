# Rule for the corrected refit intervals (written 2026-12-26, before any refit ran)

**Already known:** the corrected rates (at most 1.3% from the published ones by sex and age) and that all 286 lie inside their published intervals. This is descriptive, computed after.

- **Question:** do the published 95% intervals of the Part 4 rates change once the department effect is back?
- **Resamples:** the same 200 draws of 18 departments as the published ones (`src/part4_final.py`, `draw(b, 18)`), with a department drawn twice entering as two departments.
- **Fit:** `final.R`, with the two standard deviations held at the values of the corrected full fit (0.60 department, 0.80 municipality). They are not searched again in each resample: a search takes minutes, and 200
  would take most of a day. The corrected map (−0.797, 0.840) is held fixed too, as the published intervals did with theirs.
- **Interval:** 2.5 and 97.5 percentiles of the 200 group means (`src/part4_tables.py`), for crossings 1 to 8, only in groups the published tables show.
- **Reported:** per crossing, the ratio of the new width to the published width (lowest, median, highest), and how many published rates lie outside the new interval. By sex and age, every new interval.
- **Reading, fixed now:** an interval "changed" when either end moves by more than 10% of the published rate. The published tables stay as they are unless a crossing has changed intervals; then the results say which.
- **Sensitivity:** the first 40 resamples are run again with the department standard deviation at 0.36 and at 0.66, the lowest and highest found when each department was left out. Reported as the largest change in the
  width of the sex and age intervals, computed on the same 40.
- **Failures:** a resample that fails is run once more as it is; if it fails again it is left out and counted.
