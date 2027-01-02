# The theme indices, and what each theme adds to the prediction

**Descriptive, computed after.** Every published result was already known. Rule: [RULE.md](RULE.md), commit 82603c4, made before any gain below was
computed; it was local when this was written and has been in the public `main` since 2026-12-29. 266 development municipalities in 18 departments; the 4 test departments were not used. These are the last two outputs
that the plan (sections 4 and 5) promised and the study had not made.

## Answer

- **No theme adds a detectable gain to the department's earlier emigration (b).** The largest is Age and households, +0.45 points (−0.45 to +1.17). All
  nine together add +0.29 (−0.44 to +0.87). This is not proof that they add nothing: the test finds a gain reliably only from 0.68 to 1.20 points, depending on the theme.
- **With all themes in, dropping any one costs nothing detectable.** They overlap, so one may stand in for another.
- **Where a municipality's own 2002-2007 departures are the base, three themes do add:** identity and language (+0.63), age and households (+0.61) and education
  (+0.56). They overlap too, so this does not show three separate signals, and that base comes from the 2018 census.
- **The indices are steady** (no loading changes sign in 18 folds), but two names mislead: Labour market and Age and households.

## 1. What the indices measure

Loadings of the first component on the 266 municipalities; the range is over the 18 folds. Weight is the squared loading; the weights of an index add to 100%.

| Index | Variable | Loading | Weight | Range in the folds |
|---|---|---|---|---|
| Services | piped water (anchor) | +0.28 | 8% | +0.26 to +0.30 |
| Services | flush toilet on a drain | +0.46 | 21% | +0.46 to +0.47 |
| Services | no toilet | −0.36 | 13% | −0.38 to −0.34 |
| Services | electric light | +0.40 | 16% | +0.40 to +0.41 |
| Services | cooks with firewood | −0.46 | 21% | −0.47 to −0.45 |
| Services | rubbish collected | +0.45 | 20% | +0.44 to +0.46 |
| Housing | dirt floor (anchor) | +0.46 | 21% | +0.46 to +0.47 |
| Housing | block, concrete or brick walls | −0.53 | 28% | −0.54 to −0.52 |
| Housing | adobe walls | +0.41 | 17% | +0.40 to +0.44 |
| Housing | metal-sheet roof | −0.24 | 6% | −0.30 to −0.17 |
| Housing | concrete roof | −0.31 | 10% | −0.34 to −0.27 |
| Housing | household owns the home | +0.43 | 18% | +0.42 to +0.44 |
| Education | literate (anchor) | +0.56 | 31% | +0.55 to +0.56 |
| Education | no schooling | −0.56 | 31% | −0.56 to −0.56 |
| Education | secondary or higher | +0.52 | 27% | +0.51 to +0.52 |
| Education | attends school | +0.33 | 11% | +0.32 to +0.36 |
| Farm work | jobs in farming (anchor) | +0.62 | 39% | +0.61 to +0.63 |
| Farm work | skilled farmers | +0.56 | 31% | +0.54 to +0.57 |
| Farm work | own-account workers | +0.33 | 11% | +0.29 to +0.36 |
| Farm work | unpaid family workers | +0.45 | 20% | +0.43 to +0.46 |
| Labour market | activity rate (anchor) | +0.70 | 49% | +0.69 to +0.71 |
| Labour market | women's activity rate | +0.68 | 46% | +0.66 to +0.70 |
| Labour market | unemployment | −0.21 | 4% | −0.29 to −0.03 |
| Age and households | aged 15 to 17 | +0.38 | 15% | +0.30 to +0.45 |
| Age and households | aged 18 to 59 | −0.65 | 42% | −0.68 to −0.63 |
| Age and households | men per woman | −0.23 | 6% | −0.30 to −0.16 |
| Age and households | people per household (anchor) | +0.62 | 38% | +0.60 to +0.64 |

| Index | Variance explained (range in the folds) | In plain words |
|---|---|---|
| Services | 57% (55 to 59) | Homes joined to networks: drains, rubbish collection, electricity, and not cooking with firewood. Piped water, the anchor, counts least. |
| Housing | 55% (53 to 58) | Poorer building materials, and also owning the home. Higher = few block walls, more dirt floors and adobe, more owners. It holds no measure of crowding. |
| Education | 75% (74 to 76) | Literacy and schooling reached by everyone aged 7 and over. The cleanest index. |
| Farm work | 50% (48 to 52) | Farming jobs, above all skilled farmers and unpaid family work. |
| Labour market | 62% (60 to 63) | How many people work or look for work, and nearly half of it is women's activity. Unemployment is almost absent. |
| Age and households | 49% (46 to 51) | Fewer adults aged 18 to 59, and larger households. Higher = young, large households. |

- **Stability:** no loading changes sign. The indices built in the folds correlate at 0.99 or more with the index on all 266. The loading that moves most
  is unemployment (−0.29 to −0.03).
- **Labour market misleads.** 96% of its weight sits on two variables that overlap, since women are part of the total. Unemployment has 4%. It
  measures activity, not lack of work.
- **Age and households is not household size alone.** The share aged 18 to 59 weighs more (42%) than household size (38%). It explains 49% of its variables' variance.
- **Services:** the anchor only sets the sign. Piped water has 8% of the weight, so the index is not a measure of access to water.

### Descriptions that do not fit

| Where | Says | Loadings |
|---|---|---|
| `site/src/findings/words.ts`, `Age` | "household size" | 38% of the weight; the share of adults weighs more (corrected since) |
| `docs/results-part2.md`, "Not stable" table | "Age structure" | leaves out household size, 38% (corrected since) |
| `docs/results-part3-municipios.md`, profile table and text | "higher = larger households"; "smaller households", "larger households" | right in direction, but it leaves out the larger part, fewer adults |
| `docs/results-part3-municipios.md`, profile table | "higher = poorer: dirt floors" | direction right; block walls weigh more (28% against 21%), and owning the home has 18% |
| `docs/prereg-part2.md`, edge 29 | "lack of work pushes people out" | the index holds activity; unemployment has 4% |
| `docs/plan-emigration-drivers.md` section 4, Housing | "rooms, crowding" | neither is in the index; home ownership is, and is not named |
| `docs/plan-emigration-drivers.md` section 4, Labour market | "activity and unemployment (A6, A10, A11)" | built from A4, A6 and A7; almost only activity |

The descriptions of Services ("higher = better"), Education and Farm work fit, and so do the site's "poor housing" and "labour-market activity".

## 2. What each theme adds to (b)

Error in points of mean absolute error; (b) alone misses by 3.45, slope 1.16, coverage 89%. "Holm" is the adjusted p over the table's 10 comparisons.
"Smallest detectable" is the gain the 0.5-point rule finds 4 times in 5, before Holm. The last column is the gain without the two departments that add most to it (not in the rule, computed after).

| Theme added | Error | Gain (95% interval) | Holm | Smallest detectable | Slope, coverage | Without two departments |
|---|---|---|---|---|---|---|
| Services | 3.28 | +0.16 (−0.35 to +0.59) | 1.00 | 0.74 | 0.99, 88% | −0.11 |
| Housing | 3.27 | +0.18 (−0.42 to +0.63) | 1.00 | 0.90 | 1.07, 88% | −0.09 |
| Education | 3.20 | +0.25 (−0.38 to +0.81) | 1.00 | 0.86 | 0.90, 90% | −0.12 |
| Farm work | 3.10 | +0.35 (−0.23 to +0.83) | 1.00 | 0.80 | 1.02, 88% | +0.01 |
| Labour market | 3.25 | +0.20 (−0.27 to +0.67) | 1.00 | 0.74 | 0.89, 90% | −0.14 |
| Age and households | 3.00 | +0.45 (−0.45 to +1.17) | 1.00 | 1.20 | 0.94, 90% | −0.06 |
| Urban | 3.18 | +0.27 (−0.21 to +0.70) | 1.00 | 0.74 | 0.94, 90% | −0.03 |
| Identity and language | 3.24 | +0.20 (−0.52 to +0.78) | 1.00 | 1.02 | 0.82, 91% | −0.23 |
| Geography | 3.52 | −0.07 (−0.46 to +0.29) | 1.00 | 0.68 | 0.96, 88% | −0.26 |
| All together | 3.16 | +0.29 (−0.44 to +0.87) | 1.00 | 1.03 | 0.81, 90% | −0.08 |

Every model here is calibrated by the study's limits. Without its two most helpful departments, no theme gains more than 0.01 points. Taking out
the best two always lowers a gain, but here nothing is left: the positive estimates rest on few places. By household-weighted error, a secondary score, all but geography miss by less than (b) (`scores.csv`).

## 3. What is lost when one theme is dropped

All nine themes and (b) miss by 3.16 points (slope 0.81, coverage 90%). A positive figure means the dropped theme was helping. Holm over 10 comparisons.

| Theme dropped | Error without it | Lost by dropping it (95% interval) | Holm | Smallest detectable | Slope, coverage |
|---|---|---|---|---|---|
| Services | 3.33 | +0.17 (−0.04 to +0.38) | 1.00 | 0.59 | 0.79, 88% |
| Housing | 3.10 | −0.06 (−0.24 to +0.07) | 1.00 | 0.57 | 0.80, 90% |
| Education | 3.13 | −0.03 (−0.08 to +0.02) | 1.00 | 0.52 | 0.79, 91% |
| Farm work | 3.27 | +0.10 (−0.10 to +0.37) | 1.00 | 0.61 | 0.79, 90% |
| Labour market | 3.15 | −0.01 (−0.14 to +0.10) | 1.00 | 0.55 | 0.82, 90% |
| Age and households | 3.19 | +0.03 (−0.08 to +0.13) | 1.00 | 0.55 | 0.82, 91% |
| Urban | 3.15 | −0.01 (−0.06 to +0.05) | 1.00 | 0.52 | 0.82, 90% |
| Identity and language | 3.09 | −0.07 (−0.14 to −0.00) | 0.31 | 0.53 | 0.85, 90% |
| Geography | 3.11 | −0.05 (−0.09 to −0.02) | 0.01 | 0.52 | 0.85, 90% |
| Earlier emigration | 3.29 | +0.13 (−0.17 to +0.36) | 1.00 | 0.62 | 0.79, 89% |

- **By the rule, geography and identity make the simple model slightly worse:** their intervals are below 0. The amounts, 0.05 and 0.07 points, have no practical
  size, and only geography's survives Holm.
- **Dropping is a weak test.** With an invented effect of 0.5 per SD, dropping the theme was noticed in 0% to 40% of runs, depending on the theme.
- Without Services, Housing, Education, Farm work or Earlier emigration, the slope falls just under the 0.8 limit.

## 4. The same with a municipality's own history as the base

The base (h) is the share of households whose every dated departure was in 2002-2007, taken from `data/derived/dataset_dev.csv`. Alone it misses by 2.52 points
(slope 0.87, coverage 91%). It is **not** the history of `docs/checks/municipal-history/` (2.04 points), whose table is outside the repository: that one also
counts households with departures in both periods. Holm over 11 comparisons.

| Theme added | Error | Gain (95% interval) | Holm | Smallest detectable | Slope, coverage | Without two departments |
|---|---|---|---|---|---|---|
| Services | 2.24 | +0.28 (−0.02 to +0.57) | 0.48 | 0.65 | 1.01, 90% | +0.08 |
| Housing | 2.20 | +0.32 (−0.02 to +0.62) | 0.48 | 0.65 | 1.03, 88% | +0.10 |
| **Education** | **1.96** | **+0.56 (+0.22 to +0.98)** | 0.01 | 0.70 | 1.07, 89% | +0.29 |
| Farm work | 2.30 | +0.22 (−0.21 to +0.60) | 0.70 | 0.70 | 1.03, 90% | −0.03 |
| Labour market | 2.43 | +0.09 (−0.27 to +0.44) | 0.70 | 0.65 | 1.02, 89% | −0.11 |
| **Age and households** | **1.91** | **+0.61 (+0.15 to +1.12)** | 0.03 | 0.75 | 1.09, 89% | +0.30 |
| Urban | 2.30 | +0.22 (−0.08 to +0.53) | 0.70 | 0.65 | 0.99, 89% | +0.03 |
| **Identity and language** | **1.90** | **+0.63 (+0.22 to +0.97)** | 0.03 | 0.67 | 0.99, 89% | +0.40 |
| Geography | 2.24 | +0.28 (−0.13 to +0.69) | 0.70 | 0.68 | 0.93, 90% | +0.05 |
| Earlier emigration | 2.67 | −0.15 (−0.31 to +0.02) | 0.49 | 0.56 | 0.87, 86% | −0.19 |
| **All together** | **1.76** | **+0.76 (+0.38 to +1.10)** | 0.01 | 0.67 | 1.06, 88% | +0.56 |

- **Bold passes:** at least 0.5 points, interval above 0, Holm below 0.05. Of these gains, over all 31 comparisons of this page, only education and all together
  stay under 0.05 (0.03 both); age is 0.08 and identity 0.11. So does dropping geography (section 3), 0.03, which lowers the error by 0.05 points, from 3.16 to 3.11 (corrected 2026-12-31: it was left out here).
- **The three gains are less concentrated,** 0.29 to 0.40 points without their two best departments, but under the 0.5 bar there.
- **It is a benchmark, not a forecast:** the history was reported in 2018, in the same answers as the outcome. Part of the gain may repair what this narrower
  history leaves out. With the full history, an earlier check
  found that all conditions together take a simple model from 2.04 to 1.46 points, 0.58 against the 0.76 here.

## Could it be false?

| Proof | Result |
|---|---|
| The published (b) comes back | yes: 266 predictions within 2e-16, error 3.447077 |
| A held-out department's outcome does not reach its own prediction | yes |
| Planted theme (invented outcome, 1.0 per SD), added to (b) | found in 90% to 100% of 20 runs for each theme; pass mark 80% |
| Planted at 0.5 per SD, no pass mark | found in 40% (Age) to 95% |
| Theme with no planted effect | passes in 0% of runs |
| Themes shuffled among municipalities, 100 times, added to both bases | pass in 0%; mean gain −0.03 to −0.01 |
| R with its own fold loop, `prcomp` and `glm` | all 33 errors equal to two decimals |

Tolerances on this page were printed by the scripts, not saved in a table.

## Limits

- Linear terms only, in one simple form. A theme that works through bends or combinations could be missed.
- 18 unequal departments: the intervals are approximate and may be narrow (`docs/results-prediction.md`, D5).
- The themes are correlated, so no gain belongs to one theme alone. Places, not people; prediction, not cause.
- The rule was committed locally and not pushed before the results, as the project asks for its tests.
- The per-department check (`robust.py`) was added after the gains were seen. It decides nothing.

## Files

`loadings.py`, `gains.py`, `robust.py`, `recompute.R`. Tables: `loadings.csv`, `explained.csv`, `gains.csv` (with p over all 31), `scores.csv`, `plant.csv`,
`shuffle.csv`, `robust.csv`. No municipality's or department's value is in any of them.
