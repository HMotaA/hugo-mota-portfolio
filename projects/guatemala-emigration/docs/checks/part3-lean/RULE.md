# Rule: how firm is each headline sentence of Part 3?

Written and committed on 2026-12-28, before any script of this folder existed or ran. The commit is local, so its date rests on this repository's history.
**Everything here is exploratory, computed after:** the published results had been read. The 18 development departments only. The 4 set-aside departments and every sealed file stay closed.
Association between groups or places, never cause.

## 1. What is already settled, and is cited, not repeated

- **Type 3's share with each department left out, types refitted:** 5.9% to 8.3%, types the same (ARI 0.980 to 1.000) (`docs/checks/part3_households/leave_one_department_out.txt`).
- **Its interval with departments as the unit:** 4.1% to 10.7%; ratio to all 18 departments 1.89 (1.51 to 2.22); above its own department's share in 18 of 18 (`department_bootstrap.txt`).
- **Without the add-back:** 3.95%, and type 2 is highest at 4.71% (`without_add_back.txt`), with the main run's types kept.
- **The two types of municipality:** the ratio with departments resampled, 2.11 (0.91 to 3.61), and 2.28 (0.98 to 3.74) for the better split (`reports/tipos_municipios/razon.csv`, `docs/checks/fit-audit/`).
- **The search:** more starts change the municipal split and not the three household types (`docs/checks/fit-audit/`).
- **In Part 4 the size association reverses without the add-back,** also with departments left out (`docs/checks/part4-jackknife/`).

So part of this is not blind: S2, S10, S11 and S12 below have known answers in part. Read just before writing this rule: `bienes.csv`, in which type 3 is **not** lowest on two goods (stove, temazcal).
**Not known:** the rule for the number of types with a department left out, anything about the municipal types with a department left out, types of households refitted without the add-back, any interval with departments
as the unit for the emigrant tables, the label, the look-alikes, the goods or the schooling.

## 2. The three questions

- **A. Leaving out.** The whole calculation is repeated without each of the 18 departments: inputs standardised again, types fitted again and matched to the full types. A passes if the sentence's condition (section 4) is true in all 18.
- **B. Departments as the unit.** Delete-one-department jackknife of the same 18 refits, t with 17 degrees of freedom, on the log for ratios. B passes if the 95% interval excludes the value that would make the sentence false.
  Beside it, a percentile bootstrap of whole departments (2,000 draws, types kept); it decides only where section 4 says so.
- **C. The add-back.** The same condition when emigrants are not put back into their 2008 household, twice: with the main run's types kept, and with the types fitted again on those counts. C passes only if the condition is true in both and,
  where B applies, B's interval excludes the same value in both. Not applicable to municipal types and to tables of listed emigrants, which never use the 2008 household.

## 3. Verdicts

| Word | Condition |
|---|---|
| **holds** | the full data show it, and A, B and C pass where they apply |
| **fragile** | the full data show it, and at least one of A, B, C fails; the README says which |
| **does not hold** | the published number does not come back, or the full data do not show it, or A and B both fail |
| **not tested** | with the reason |

- **Leans on one department:** A fails in exactly one of the 18, or one department carries at least half of the jackknife variance. The README says that it leans, never on which.
- **As worded:** a second mark for the sentence as printed. *Fair* if it holds, or if the page says the weakness beside it. *Too strong* otherwise, with an exact rewording.
- 18 deletions are 18 chances: a single failure can be chance. It lowers "holds" to "fragile"; it never proves the opposite.
- A sentence that says "we cannot tell" or "no stable type" is judged by whether that stays true.

## 4. The sentences and their conditions

**Municipalities** (README finding 3; `docs/results-part3-municipios.md`)

| | Sentence | Condition for A | B excludes |
|---|---|---|---|
| S1 | No number of types passes the rule | the rule of `gmm_types.choose_k` returns "not stable", with the study's search and with the longer one | not applicable |
| S2 | One type had 2.1 times the other's share | the more Maya type has the higher share (ratio over 1), published search | ratio 1 |
| S3 | The data cannot rule out no gap | the bootstrap interval of the 17 departments left includes 1, both searches | none: both intervals of the full data must include 1 |
| S4 | The better split is less stable, and its ratio is 2.28 | median agreement of its 200 refits under 0.8, and ratio over 1, longer search | ratio 1, for the second half |
| S5 | Earlier emigration is about the same in both types | difference under 1 point either way, published search | the interval must lie inside −1 to 1 |
| S6 | With both mixtures at their best, the diagonal and full-covariance splits do not agree | ARI under 0.8 | not applicable |
| S7 | "More than predicted" is mostly in the western highlands (12 of 15) | the three departments of the page keep over half of the "more" flags, flags kept as published | not applicable |

**Households** (README finding 4; `docs/results-part3-households.md`)

| | Sentence | Condition for A | B excludes |
|---|---|---|---|
| S8 | Three stable household types | the plan's rule picks 3 and calls it stable, and the types agree with the full ones (ARI at least 0.8) | none: over 200 resamples of departments, median ARI at least 0.8 |
| S9 | Type 3 had an emigrant about twice as often (as all; as the others) | both ratios at least 1.5 | both ratios 1 |
| S10 | Type 3 is the type with the highest share | above types 1 and 2 | ratio 1 to the next type |
| S11 | Without the add-back the gap goes (3.95% against 3.83%) | ratio to all between 0.8 and 1.25 | none: the interval must include 1. C: types fitted again give the same reading |
| S12 | Without the add-back, type 2 is highest (4.71%) | above types 1 and 3 | ratio 1 to the next type. C: as S11 |
| S13 | Part of the gap is size alone | type 3 against the others: the ratio of emigrants per person of 2008 is under the ratio per household | the ratio of the two ratios 1 |
| S14 | Within every department type 3 is above the department's share | true in all departments; C counts how many | not applicable |
| S15 | Type 3 is more rural (59% against 39%) and in municipalities with a lower 2002 Education index (−0.18 against 0.87) | both signs | both differences 0 |
| S16 | Type 3 has the fewest goods and the most remittances: floor, firewood, fridge, internet, remittances | each as printed, against both other types | each difference 0, to the nearer type |
| S17 | Type 3's most-schooled adult has secondary or more least often (27% against 50% and 44%) | below both | difference 0, to the nearer type |
| S18 | 449,116 look-alikes (447,111 to 453,602) | per 100 households, within a tenth of the full value | not a sign: the README gives the department interval. *Too strong* if it is over twice as wide and the page does not say so |
| S19 | 90% of type 3's households had no emigrant (upper-bound test) | within 3 points of the full value | the interval must lie inside 5 points |

**Emigrants** (`docs/results-part3-households.md`, section 2)

| | Sentence | Condition for A | B excludes |
|---|---|---|---|
| S20 | Men 18–29 are the largest group, in both periods | largest cell in both | ratio 1 to the next cell, both periods |
| S21 | Departures of 2013–2018 outnumber 2008–2012 by 2.75 (2.29 per year) | per-year ratio over 1.5 | per-year ratio 1 |
| S22 | The rise is steepest among minors | under 18 over 18 or more, ratio of ratios over 1, and the two under-15 cells are the two highest of ten | ratio of ratios 1 |
| S23 | More left from rural areas (91,797 against 58,481) | rural above urban | ratio 1 |

**Not tested, fixed now.** "The 65 test municipalities point the same way" (needs the closed departments). The remittance shares of municipalities and the number of flags (counts of places, no claim beyond them). The refit of the
gap map's model for each deletion (3 minutes a fit, 153 fits): S7 keeps the published flags, a weaker test. The agglomerative check (a method, not a finding).

## 5. Fits

- **Municipal types.** *Published search:* `gmm_types.fit_gmm`, 20 starts, its seeds, 200 refits of 5 starts for the stability test. *Longer search:* `gmm_types.search_gmm`, 300 starts, half k-means and half random rows, every variance at least 0.001; 200 refits of
  50 starts. A number of types without a sound fit cannot be judged and does not pass.
- **Household types.** `lca.fit` with 20 random starts and the long stop rule (`lca.LONG_STOP`), k = 1 to 4, and further only if 3 does not pass. Stability by the plan's 200 multinomial refits, 5 starts each.
- **Matching before any comparison:** Hungarian method on the units both fits share, weighted by households for the household types. For two municipal types, "the more Maya type" (mean Maya share, a 2002 input) is the definition; where it and the Hungarian match differ, that is counted and said.
- **Proof first:** the published numbers of each sentence must come back at their printed decimals. If one does not, that sentence stops there and it is said.

## 6. Can the check fail?

Made-up departments, run through the same functions: (1) type 3's excess sits in one department only: must come out as leaning on one department and not as "holds"; (2) the same excess in every department: must come out as "holds";
(3) types numbered in another order in each refit: matching must give the same answer. If any of the three fails, no verdict is given.

## 7. What is kept where

Counts by department stay in `~/gtm-work/part3-lean/`, outside the repository. Here: this rule, scripts, and rounded tables with the smallest and largest value over the 18 deletions. No deletion is listed by department, number or size of the department.

## Amendment 1 (2026-12-28, after the results and after an independent review; recorded late)

- **S6 was counted twice.** Section 5 did not say how many starts the full-covariance fits get. The first count used 300; the second search showed that 4 of the 19 fits had stopped short, so they were fitted again with 2,000 starts.
  S6 went from "holds" to "fragile". The change made the verdict stricter. It should have been written here before the second count; until now only the README said it.
- **Added, computed after:** `inside.py` counts in how many departments a comparison between types is true, and gives S5's interval with the types kept. It changes no verdict.
- **Section 7 is narrower:** for most household and emigrant rows the tables give words, not the smallest and largest value over the deletions.

## Amendment 2 (2026-12-28, after the results)

- **No mark per finding.** Section 3 asked the README to say, finding by finding, that it leans on one department. The README now says once that some findings change noticeably when one department is left out, and not which, to protect places.
  The tables carry the verdict only. No verdict changes. "Holds" is about the reading; the size of every such finding is only suggestive.
