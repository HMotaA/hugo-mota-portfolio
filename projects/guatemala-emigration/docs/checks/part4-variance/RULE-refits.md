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

## Amendment 1, 2026-12-26, after the refits with the spreads held

**What was seen first:** all 200 refits, and the sensitivity. No published rate lies outside its new interval, but the widths depend on the department SD that was held fixed: 0.53 to 0.72 times as wide at 0.36, and
1.09 to 1.16 times at 0.66. So holding it at 0.60 leaves out a real part of the uncertainty, and those intervals are too sure of themselves.

- **Change:** the department SD is searched again in each of the same 200 resamples (`search.R`): the fREML score is read at three values on the log scale, a parabola gives the next centre, and this repeats until the
  centre moves by less than 0.1, or 4 rounds, between 0.05 and 2. The municipality SD stays at 0.80: it rests on about 250 units, not 18.
- **Same reading and same tables** as above. These intervals replace the held ones as the corrected ones, whatever they show; the held ones stay in `intervalos_fijo.csv`.
- **Control, before any refit:** on the full data the search must give a department SD within 0.03 of 0.60 and a score within 0.2 of 2,301,124.58.
