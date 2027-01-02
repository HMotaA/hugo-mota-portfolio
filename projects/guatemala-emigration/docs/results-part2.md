# Part 2 results: one model per theme (development departments only)

Pre-registered in `docs/prereg-part2.md` (§3, amendments 1 and 2) before any outcome model ran. Source table:
`reports/part2_models.csv` (`src/part2.py`, `src/glmm.R`). Outcome: share of households with an emigrant who left in
2008–2018 (2018 census), 266 development municipalities in 18 departments; base rate 3.83%. The locked test
departments were not used. **One outcome number had been seen before the rule:** the correlation of 0.52 between departments' earlier
emigration and this outcome, computed during the data audit (`docs/prereg-part2.md`, Disclosure). It bears on the row for earlier emigration.

**How to read a row.** Each estimate is the change in the log-odds of a household having an emigrant per 1 standard
deviation (SD) of the input, within the same department (department random intercept and department means held fixed),
holding the theme's measured parents fixed. Odds ratio = exp(estimate). "Stable" = the 95% interval excludes 0 **and**
the sign holds in at least 80% of 200 refits that each leave out 3 departments.

## Answer

- **Four 2002 conditions passed the pre-registered rule.** Emigration was lower where the urban share was higher and where the
  Mexican border was farther. It was higher where earlier emigration and education were higher.
- **The urban share is the firmest, and still only suggestive.** It is the only one that passes a Holm adjustment with the published
  intervals and also holds with a spatial term on both graphs.
- **Part of it rests on one of the 18 departments** (computed after, 2026-12-26). Without it, the estimate is −0.19, not −0.29, and it no longer passes Holm
  (p = 0.13), though its interval still excludes 0. So "firmest" means the one that passes the most checks, not one that holds everywhere.
- **None of the four passes a Holm adjustment when each department is left out in turn** (computed after).
- **What the urban interval assumes** (checked on 2026-12-28, exploratory): no gap between town and country in reporting emigrants. If 20 points
  more urban meant 1% fewer recorded, the interval to quote would include 0; two rough outside sources suggest 3% to 8% ("After a hostile review", below).
- **These are associations between places.** Income was not measured, and households that left entirely are not counted.

## Stable results (5 of 16 rows; 4 distinct, the 5th is a repeat in the direct model)

"Total effect" is the pre-registered label. Read it as "total under the study's diagram", which the data neither supports nor contradicts (below).

| Theme | Label (pre-registered) | 1 SD = | Estimate (95% interval) | Odds ratio | Sign kept |
|---|---|---|---|---|---|
| Distance to the Mexican border | total effect, within departments | 58.8 km | −0.52 (−0.94 to −0.10) | 0.60 | 100% |
| Urban share | total effect, within departments | 26.7 points | −0.29 (−0.43 to −0.15) | 0.75 | 100% |
| Earlier emigration 1992–2002 | adjusted association, between 18 departments | 3.37 points | +0.72 (+0.32 to +1.11) | 2.05 | 100% |
| Education index | adjusted association, within departments | 1 SD of the index | +0.23 (+0.05 to +0.40) | 1.25 | 100% |

In words, within the same department, a municipality 16 km farther from the Mexican border has about 13% lower odds of
a household with a recent emigrant (the table's row is per 58.8 km, the spread over all 18 departments; 15.9 km is the spread
within a department), and one with a 20-point higher urban share, also the spread within a department, about 20%
lower odds (the table's row is per 26.7 points). Departments with
more emigration in 1992–2002 had more in 2008–2018 (a between-department association across only 18 departments).
More educated municipalities had higher odds, but with income unmeasured this is an association, not an effect.
**How firm each one is** (see "Multiple comparisons", "If a slope may differ by department" and the spatial sections
below): the urban share is the firmest, and still only suggestive. It holds under the spatial checks, but once its slope may
differ by department it does not survive a Holm adjustment, and neither does any other condition. The border distance and education do not survive a Holm adjustment across the 12 coefficients,
and the border distance and earlier emigration lose their signal once a spatial term is added.

**What "urban" measures** (added 2026-12-30; no result changes). A small rural municipality can show a high urban share, because every municipal seat
counts as urban, and outside the seats electric light and piped water are part of INE's definition, so the link with services runs partly against
the diagram's arrow from urban share to services; the effect of this is untested ([definition](data-card.md#the-inputs-2002)).

**What "total effect" rests on.** The label comes from a causal diagram, and the diagram was checked before any outcome
model ran (`reports/dag_checks.csv`). Of 21 implied independences, 4 failed after a Holm adjustment, 16 could not be
judged with so few departments and 1 passed; two arrows were then added from income, which the 2002 report does not
measure (`docs/prereg-part2.md`, Amendment 1). In the second round all 13 were uninformative; before Holm, 3 of them failed (border distance with education, distance
to the capital with services, and Mayan language with urban share). So the data neither
supports nor contradicts the final diagram, and "total effect" is only as good as that diagram.

**Two independences were left out of that list** (found and computed after, 2026-12-30, `docs/checks/diagram-independences/`): services with
labour, and housing with labour. Both are uninformative. With them there are 23 tests in the first round and 15 in the second; 9 and 4 fail before
Holm, one more in each round than was published, and the failures after Holm stay at 4 and 0. No estimate changes.

**The rule contradicts itself on one model** (found by a blind replication, 2026-12-26). The pre-registration asks for the department
mean of every municipal variable a model adjusts for, and then says the earlier-emigration model "gets none". The code
includes the means of the variables it adjusts for. Without them the estimate is +0.65 (+0.28 to +1.01) instead of +0.72
(+0.32 to +1.11); it stays "stable" and no verdict changes (`docs/checks/replication/README.md`).

**Reading error** (M4, `docs/results-error-budget.md`, rule 5d6375d), for each of the four findings above: Reading
error: 0 of 200 draws changed a model input, and the claim held in 200 of 200. Not covered: table 16, the department
totals, single misreads (the column totals rule them out) and readings not on record. Table 16 is the only input of
the earlier-emigration finding, so for that row the line tests nothing.

**Fit warning found later** (2026-12-19, M4; `docs/results-error-budget.md`, Fit warnings): 4 of the 200
department-subset refits behind "Sign kept" (subsets 23, 191, 193 and 197, counted from 0) log "NaNs produced" in
mgcv's deviance residuals. Refitted one per process, every estimate, standard error and variance term of all 200 fits
is finite (`reports/budget/subset_check.json`), and the M4 draw-0 refit reproduces every "Sign kept" share to 6
decimals. No number in this table changes. The 2026-12-09 audit had rerun only 20 of the 200 with stderr kept.

## Not stable

| Theme | Label | Estimate (95% interval) | Sign kept | Why not stable |
|---|---|---|---|---|
| Distance to the capital | total effect | +0.04 (−0.33 to +0.40) | 70% | interval spans 0 |
| Maya self-identification | total effect | −0.11 (−0.46 to +0.25) | 84% | interval spans 0 |
| Maya language | total effect | +0.23 (−0.13 to +0.58) | 85% | interval spans 0 |
| Age and households | adjusted association | +0.18 (−0.02 to +0.38) | 100% | interval includes 0 |
| Farm work | adjusted association | +0.14 (−0.01 to +0.28) | 99% | interval includes 0 |
| Services | adjusted association | +0.18 (−0.03 to +0.38) | 96% | interval spans 0 |
| Labour | total effect | −0.01 (−0.14 to +0.12) | 62% | no signal |
| Housing | adjusted association | −0.02 (−0.24 to +0.19) | 65% | no signal |

"Not stable" is not "no effect": the department clustering leaves little power (see `reports/dag_checks.csv`).

## Checks on this table

- **Exact reproduction:** the committed code's output is byte-identical to an independent reference run.
- **Direct models equal the total ones** (Geography and Identity with earlier emigration added). Expected: earlier
  emigration has one value per department (checked: 1 distinct value in each of 18), so the department means and the
  department random intercept already absorb it; it cannot move a within-department estimate.
- **Engines:** the main fits use `gam` (REML); the 200 refits use `bam` (fREML), which on the real Services model differed
  from `gam` by at most 0.0004 in the 5 coefficients compared.
- **The prediction comparison (a)–(e)** is in `docs/results-prediction.md`.

## Multiple comparisons (descriptive, computed after; ds-audit F4a)

The pre-registration graded each row by its own interval and sign stability, with no adjustment across rows. The DAG
checks used Holm. Applied afterwards to the 12 distinct coefficients (each from its own theme's model; normal
p-values from the estimate and its standard error):

| Coefficient | p | Holm | Benjamini–Hochberg |
|---|---|---|---|
| Urban share | 0.00004 | 0.0005 | 0.0005 |
| Earlier emigration 1992–2002 | 0.0004 | 0.005 | 0.003 |
| Education | 0.011 | 0.11 | 0.046 |
| Distance to the Mexican border | 0.016 | 0.14 | 0.047 |
| Every other coefficient | ≥ 0.07 | ≥ 0.59 | ≥ 0.15 |

Under Holm (family-wise error), only urban share and earlier emigration remain. These p values come from the published intervals. If associations differ by
department, or neighbours are alike, this procedure reports a finding in 22% to 46% of simulations where the average association is zero
([check](checks/holm-spread/README.md)). Under Benjamini–Hochberg (false
discovery rate, the usual choice for exploratory work), all 4 "stable" rows remain, with education and the border at
the edge. The pre-registered labels stand, because rules come before results; this table is shown beside them so a
reader can weigh the four findings.

## If a slope may differ by department (descriptive, computed after; 2026-12-26)

The published intervals assume that a condition goes with emigration in the same way in every department. An examiner's
review pointed out that they are too narrow if it does not. Two checks
(`docs/checks/cluster-intervals/part2_departments.py`; the method was committed before it ran on all 12 coefficients, when
an earlier run had already shown three of them):
- **Leaving out one department at a time** (18 refits of the published models; jackknife intervals, t with 17 degrees of
  freedom).
- **A random slope:** the same model, where the condition's slope may differ by department. Earlier emigration has one
  value per department, so this does not apply to it.

| Coefficient | Published | Leaving out departments | p | Holm | Random slope |
|---|---|---|---|---|---|
| Urban share | −0.29 (−0.43 to −0.15) | −0.29 (−0.54 to −0.04) | 0.025 | 0.30 | −0.22 (−0.41 to −0.03) |
| Earlier emigration 1992–2002 | +0.72 (+0.32 to +1.11) | +0.72 (+0.02 to +1.41) | 0.044 | 0.49 | |
| Education | +0.23 (+0.05 to +0.40) | +0.23 (−0.07 to +0.52) | 0.13 | 1.00 | +0.32 (−0.01 to +0.65) |
| Distance to the Mexican border | −0.52 (−0.94 to −0.10) | −0.52 (−1.19 to +0.16) | 0.13 | 1.00 | −0.53 (−0.98 to −0.08) |

- **No sign changes** for these four when any one department is left out. Among the other eight, letting the slope vary by department turns the sign of the
  Mayan-language share, from +0.23 to −0.51 (−1.23 to +0.20), so even its direction is not settled.
  That interval uses t with 17 degrees of freedom. Labour changes sign too, −0.01 to +0.06, with no signal in either.
- **The urban share and earlier emigration keep intervals that exclude 0; education does in neither check, and the border
  distance only with a random slope, an interval later withdrawn for it (below).** None of the 12 survives a Holm adjustment.
- **Earlier emigration is at the edge:** its interval excludes 0 with 17 degrees of freedom. With 12, counting the
  model's other department-level terms, its lower end reaches 0.00 and p = 0.0504.
- **Which interval to believe for the urban share** (5,000 simulated datasets per case on the real municipalities,
  `docs/checks/interval-coverage/`; plan committed before the run). The published interval holds only if the slope is the same in
  every department, and the data suggest it is not (estimated standard deviation 0.24). With a standard deviation of 0.15 it
  contained the truth 90% of the time, and with 0.3, 78%, not 95%. Leaving out departments gave 93% to 94%. The best by the plan's
  rule is the random slope with a t distribution on 17 degrees of freedom: −0.22 (−0.42 to −0.01), p = 0.039, which does not survive
  a Holm adjustment. That it excludes 0 is not firm: with 135 planted misreads the interval includes 0 in 50 of 600 sets, while the finding by the pre-registered
  rule changed in 0 of 600 ([check](checks/misread-stress/README.md)). For earlier emigration, the interval that leaves out departments is somewhat too wide. A referee asked for harder cases:
  with neighbours that resemble each other, heavy-tailed slopes and slopes that vary for the other terms too, the recommended interval
  still contained the truth 94% to 95% of the time, and the published one 81% to 86%.
- **For the other conditions** (second addendum of the same check): the random slope stands for education. For the border distance it covers only 90% in the hard cases, so the interval to quote is the CR2 one,
  −0.52 (−1.21 to +0.18), which includes 0. So only the urban share and earlier emigration keep intervals that exclude 0.
- **What no interval repairs:** if neighbouring departments have alike associations, coverage for the urban share falls to 86% or 71%. And a condition we do not measure could make the whole urban association if it were
  about twice as strong as the strongest one we do measure inside departments, the urban share itself (0.44 against 0.22 log-odds per standard deviation within departments, at a correlation of 0.5).
- **What "none survives Holm" is worth:** little evidence of no association. In 38% of simulated datasets the procedure misses every one of the published associations when they are real.
- **How to read it:** the four associations are suggestive, and the urban share is the firmest of them. The pre-registered
  labels stand, because rules come before results.

### Does the urban share hang on one department? (descriptive, computed after; 2026-12-26)

**Partly, yes.** Asked after Part 4's urban share turned out to rest on one department. It is the same department here
(`docs/checks/part4-jackknife/`, `RULE-part2.md`, committed before these fits; the condensed public history
cannot show that, [why](../CHANGELOG.md#2026-12-27-about-this-days-history)). The pages do not name it, but the public data and code are enough to
work it out.

| Without the department that moves each one most | All 18 | Without it | Holm without it | Passes Holm, of 18 fits | Excludes 0, of 18 fits |
|---|---|---|---|---|---|
| Urban share | −0.29 (−0.43 to −0.15) | −0.19 (−0.34 to −0.04) | 0.13 | 17 | 18 |
| Earlier emigration 1992–2002 | +0.72 (+0.32 to +1.11) | +0.92 (+0.50 to +1.34) | 0.0002 | 18 | 18 |
| Education | +0.23 (+0.05 to +0.40) | +0.30 (+0.11 to +0.49) | 0.02 | 2 | 17 |
| Distance to the Mexican border | −0.52 (−0.94 to −0.10) | −0.32 (−0.75 to +0.10) | 0.72 | 1 | 17 |

These are the model's own intervals, each from 18 fits that leave out one department.

- **In words:** without that department, a place 20 points more urban has about 13% lower odds (3% to 23%), not 20%.
- **That department carries 72% of the jackknife variance,** so it is also why the interval that leaves departments out is wide.
- **What still holds without it:** the spatial term on both graphs, −0.18 (−0.31 to −0.04) and −0.18 (−0.32 to −0.04), and the random slope,
  −0.19 (−0.35 to −0.02). But that last interval excludes 0 in only 8 of the 18 fits, so it is at the edge whichever department leaves.
- **What this does to "firmest":** the urban share is still the only one that passes Holm and holds with a spatial term. On Holm alone,
  earlier emigration is steadier: it passes without any one department, but it loses its signal with a spatial term.
- **Allowing for alike neighbours, no condition passes Holm** (added 2026-12-31, exploratory, computed after, [check](checks/neighbour-intervals/README.md)). The urban share still excludes 0 with all three kinds tried, narrowly;
  earlier emigration and the border distance include it; education and the distance to the capital each exclude it with one kind only. These intervals hold only in part when neighbours are alike in ways they do not assume. The intervals to quote stay the ones above.

**A bias that could explain the urban share.** Households that left entirely are missing from both the emigrant households and the base of the share. The study plan
says this pulls associations toward zero, which is not certain: if whole households left more often from urban places,
emigration from urban places would look lower than it was. At the base rate of 3.83%, missing 0.8 more households in every 100 in a place 20 points
more urban would be enough to explain the 20% lower odds. Put another way, a place 20 points more urban would have to record 20% fewer of
its emigrant households than the other. Two rough extrapolations, from Mexico and from a Guatemalan survey, give 3%
to 8%. That would not explain the whole association, but 2.5% to 3% is enough for the interval that leaves departments out to include no
association (`docs/checks/undercount/README.md`), and 1% for the one with a random slope, the one to quote (2026-12-28). We found no source that says where whole
households left from.

## Three more questions, asked after the results (exploratory, 2026-12-26)

Each has a rule committed before its results. None gives a new finding.

**Does it hold for emigrants per 1,000 people?** The plan promised this target and it was never run (`docs/checks/people-target/`). No sign
changes, and the four associations move by 17% or less. But with departments left out, the intervals of the urban share, −0.24 (−0.50 to
+0.01), and of earlier emigration, +0.64 (−0.07 to +1.34), now reach 0. The urban share weakens because more urban places had fewer people per household.
Its interval sits at the edge: it includes 0 per person, and excludes 0 per household or with a negative binomial model. With a spatial term it holds on both graphs, as in the main analysis.

**Is the urban pattern a straight line?** No bend is detectable, and neither is a link with the distance to large towns among rural
municipalities (`docs/checks/urban-shape/`). Only large departures could have been seen: a bend about half as large as the whole fall. Education's
association shows no detectable change with earlier emigration. In a bootstrap made for few departments, the urban share (p = 0.045) and earlier emigration
(p = 0.018) keep intervals that exclude 0; education and the border distance do not. For earlier emigration this depends on the version: with a plain pooled logit, p = 0.14. None survives Holm over the four.

**How uneven would the undercount have to be?** (`docs/checks/bias-analysis/`)

| Finding | A gap in recording that removes the estimate | A gap that brings the published interval to no association |
|---|---|---|
| Urban share | 20 points more urban records 19% fewer (20% by simple arithmetic) | 10% fewer |
| Earlier emigration | about 10% recorded in low departments, 100% in high ones | 3.4 points higher records 36% more |
| Education | 1 SD higher records 24% more | 5% more |
| Distance to the border | about 100% recorded near, 15% far | 16 km farther records 2% fewer |
| Women against men (Part 4) | women recorded 77% less often | 69% less often |

- **Most fragile:** the border distance, then education: the published interval includes no association in 62% and 51% of the draws.
- **Most solid, in direction only** (changed 2026-12-26)**:** the gap between men and women, in none. If women are recorded 30% less often, an assumption, its odds ratio is 0.33 instead of 0.23.
  The nearest evidence read then was Mexican: its 2000 census recorded 70% of the men and 34% of the women found in the US census (Ibarraran and Lubotsky 2005, PDF page 12). As uneven a loss here would give 0.47 (0.35 to 0.64), computed after.
  **Superseded on 2026-12-26:** one US survey, if right, means a loss more uneven than that for everyone (women recorded at 0.39 times the men's rate, against 0.49 in Mexico), and about as uneven for non-citizens with no spouse there (0.51). Among people whom households listed as having left and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model (2008–2018), 0.29 in the published rates (2008–2017). One US survey points to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse there (groups chosen after the figures were read). But in 2018 people living there without a spouse, partner, parent or child give about 0.25, close to the census (exploratory, one survey year; living so may itself select men). Border arrests, returns from Mexico and a remittance survey, each taken whole, do not clearly: 0.28 to 0.31. Returns from the United States point the other way, to a wider gap: 0.10. If the US survey is right, the gap is narrower than ours; if not, it may be near ours, or wider. Which source is right, we cannot tell: the survey counts people living there, arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that left whole explain the difference. (`docs/checks/external-validation/`, `docs/checks/whole-households/`)
- **With departments left out,** a gap of 2.5% to 3% is enough for the urban share (corrected on 2026-12-28: this said 2%, which leaves the upper end just below 0).
- **The likeliest direction** is that all five are somewhat overstated. That comes from the assumptions, not from data on who is missing.

## After a hostile review (exploratory, computed after; 2026-12-28)

A reviewer tried to break the study. The rule was committed before the numbers were computed again (the condensed public history cannot show that,
[why](../CHANGELOG.md#2026-12-27-about-this-days-history)), but the reviewer's own numbers were already known. Code,
tables and what was declined: `docs/checks/committee/`.

**A small uneven undercount removes the certainty, not the sign.** Refits with the counts corrected, per 1 SD of urban share:

| 20 points more urban records | Published kind of interval | Departments left out | Random slope, t with 17 degrees of freedom (the one to quote) |
|---|---|---|---|
| the same | −0.29 (−0.43 to −0.15) | −0.29 (−0.54 to −0.04) | −0.22 (−0.42 to −0.01) |
| 2% fewer | −0.27 (−0.41 to −0.13) | −0.27 (−0.52 to −0.01) | −0.19 (−0.39 to +0.01) |
| 3% fewer | −0.25 (−0.39 to −0.11) | −0.25 (−0.50 to 0.00) | −0.18 (−0.38 to +0.03) |
| 8% fewer | −0.18 (−0.32 to −0.04) | −0.18 (−0.44 to +0.07) | −0.11 (−0.31 to +0.10) |

- **Where each interval reaches 0:** at 11%, 3% and 1% fewer. The table corrects only the gap. The check above also assumes that many departures go undated everywhere. It gives 10% and 2.5% for the first two (`docs/checks/committee/tipping.csv`). At 8% the published kind does not pass Holm either (p = 0.12).
- **The direction is not known.** If rural families left whole more often, the true association is stronger.

**None of the within-department rows is adjusted for a municipality's own past.** Earlier emigration is known here only by department (the public 2002 sample has smaller areas, not used: `docs/data-card.md`; added 2026-12-30): leaving it out moves the
urban share and education by less than 0.001. With each municipality's 2002–2007 record held fixed (same 2018 census, so another question, not a better estimate; departments
left out):

| Condition | As published | With the municipality's own record | Holm |
|---|---|---|---|
| Urban share | −0.29 (−0.54 to −0.04) | −0.18 (−0.25 to −0.10) | 0.0004 |
| Distance to the Mexican border | −0.52 (−1.19 to +0.16) | −0.26 (−0.45 to −0.08) | 0.02 |
| Education | +0.23 (−0.07 to +0.52) | −0.09 (−0.15 to −0.02) | 0.02 |

**Holding with a spatial term is weak support.** Inside departments the urban share is patchy (Moran's I 0.09) and the border distance smooth (0.45). In simulations with
**no** urban association and an unmeasured condition that makes the whole −0.29, the urban share still "held" on the Delaunay graph whenever it had passed without the term, in 390 of 390 and 400 of 400
datasets when that condition had the patchiness of the urban share, and in 369 of 397 (93%) when it had the smoothness of the border distance. The term shrank the estimate only in the smooth case, from −0.29 to −0.18.
An independent recalculation (2026-12-29) built a third condition, as smooth as the second, and there it held in 147 of 248 (59%): the share depends on how the missing condition is built (`docs/checks/committee/`).
Such a condition would have to be strong: 0.42 to 0.70 log-odds per SD inside departments.

**Losing there means less for the border distance than for earlier emigration.** With the published association made true, and among the datasets where it passed without the term, the border
distance lost its signal on that graph in 37%, and earlier emigration in 4%. So for earlier emigration the loss is a real warning.

**Urban is a bundle.** With farm work held fixed too, the estimate is −0.23 (−0.38 to −0.08), and with departments left out −0.23 (−0.56 to +0.10); with the age index, −0.21 (−0.37 to −0.05) and
−0.21 (−0.57 to +0.15). In the study's diagram both come after the urban share, so they are paths it may work through, not confounders.
With all the other conditions at once, those two among them, the estimate with a random slope, the interval to quote, is −0.28 (−0.53 to −0.03). The published kind of interval gives −0.38 (−0.57 to −0.19),
and departments left out −0.38 (−0.78 to +0.03), which includes 0 (added 2026-12-31; `docs/checks/committee/conditions.csv`). **Maya identity does not explain it:** with both
Maya variables the estimate with a random slope, the interval to quote, is −0.20 (−0.41 to 0.00), which just includes 0. The published kind of interval gives −0.28 (−0.42 to −0.14).

## Residual checks (diagnostic, computed after; `docs/rule-residuals.md`, B-018)

Each model's municipality random effect (the part of each municipality's outcome the model does not explain) was
checked (`reports/residuos/`):
- **Curvature:** none after Holm across the 16 model-input pairs. Before adjustment, education (p = 0.004),
  housing (p = 0.005) and the urban share (p = 0.04) bend downward at their high end (Holm 0.07, 0.08 and 0.60). Their linear form is not rejected, but
  is the first place to look if a later model adds curves. The mean residual in each tenth of each input is in `reports/residuos/deciles.csv` (described, not tested).
- **Map:** the residuals of every one of the 12 models cluster on the map (Moran's I 0.19 to 0.22, p = 0.001 each),
  so the spatial pattern found for the all-inputs model affects every claim, not just one. The spatial sensitivity
  below is the response.
- R printed no warnings in any of the 12 fits (`reports/residuos/r_stderr.log`, checked by `fit_warnings.py`).

## Spatial check and sensitivity (2026-12-09)

**The pre-registered trigger fired.** Moran's I on the municipality random effects of the primary (all-inputs) model
is 0.18 (expected under no correlation −0.004; permutation p = 0.001, 999 permutations, 728 neighbour links after
dropping links over 100 km; `reports/espacial/moran.json`, `src/spatial.py`, B-011). Neighbouring municipalities stay alike after the department effect. Per amendment 2, the
primary model gets a spatial term (`s(muni, bs = "mrf")` on that graph, plus the iid effect).

**The rule names the primary model, not the per-theme models.** As a disclosed sensitivity analysis (computed after,
not pre-registered), each per-theme model was refitted once with the same spatial term
(`reports/espacial/sensibilidad_espacial.csv`, `src/spatial.py` and `src/spatial.R`, B-011; the tested code
reproduces the first prototype exactly; no stability refits: each fit takes about 2 minutes).

| Theme | Without spatial term (pre-registered) | With spatial term (sensitivity) |
|---|---|---|
| Urban share | −0.29 (−0.43 to −0.15) | −0.28 (−0.40 to −0.15) |
| Education | +0.23 (+0.05 to +0.40) | +0.20 (+0.03 to +0.36) |
| Distance to the Mexican border | −0.52 (−0.94 to −0.10) | −0.19 (−0.77 to +0.40) |
| Earlier emigration 1992–2002 | +0.72 (+0.32 to +1.11) | +0.33 (−0.10 to +0.76) |
| Distance to the capital | +0.04 (−0.33 to +0.40) | +0.56 (+0.01 to +1.12) |

**Reading.** The spatial term uses 202 to 222 effective degrees of freedom out of 266 municipalities: it can absorb
almost any pattern that varies smoothly over the map. Inputs that are themselves smooth over the map (distances, a
department-level rate) then compete with it, and their estimates move (spatial confounding; Hodges and Reich 2010,
*The American Statistician* 64(4)). Neither version is "the truth": without the term, the intervals ignore spatial
correlation; with it, geography is partly absorbed by a term that has no meaning of its own.

**Decision (confirmed by the owner, 2026-12-09):** the pre-registered models stay primary (rules before results);
the spatial models are kept and reported beside them as a reference; the claims are graded by robustness.
- **Robust to both specifications:** urban share (association, within departments) and education (association). With
  the pre-registered k = 5 graph (below), only urban share holds; education's interval reaches 0.
- **Not robust:** distance to the Mexican border and earlier emigration are reported as "stable in the pre-registered
  model, not robust to a spatial term". Distance to the capital's positive estimate appears only with the spatial term
  and is not claimed.

### The pre-registered graph sensitivity: k = 5 nearest neighbours (2026-12-09)

`prereg-part2.md` §5 names a k = 5 nearest-neighbour graph as the sensitivity check for the Delaunay graph. It was
missed until the first `ds-audit` (`docs/ds-audit-parts1-3.md`, E1) and run on 2026-12-09, after the results above
were known; the graph is fixed by the pre-registration, so no choice was made after seeing results. It was run for the theme models only, not for prediction model (c); the rule does not say which it meant (said since 2026-12-31).
- **The graph:** each development municipality's 5 nearest centres by great-circle distance, joined as a union:
  833 edges, 832 after the same 100 km cap, connected, at least 4 neighbours each (`data/derived/vecinos_knn5_dev.csv`,
  `src/knn_graph.py`, B-016).
- **Moran's I:** 0.14 (p = 0.001, 999 permutations; `reports/espacial_knn5/moran.json`): the trigger fires on this
  graph too.
- **Per-theme refits** (`reports/espacial_knn5/sensibilidad_espacial.csv`; R printed no warnings, checked by
  `fit_warnings.py`):

| Theme | Without spatial term | Delaunay spatial term | k = 5 spatial term |
|---|---|---|---|
| Urban share | −0.29 (−0.43 to −0.15) | −0.28 (−0.40 to −0.15) | −0.27 (−0.40 to −0.14) |
| Education | +0.23 (+0.05 to +0.40) | +0.20 (+0.03 to +0.36) | +0.14 (−0.02 to +0.31) |
| Distance to the Mexican border | −0.52 (−0.94 to −0.10) | −0.19 (−0.77 to +0.40) | −0.18 (−0.78 to +0.41) |
| Earlier emigration 1992–2002 | +0.72 (+0.32 to +1.11) | +0.33 (−0.10 to +0.76) | +0.20 (−0.21 to +0.61) |
| Distance to the capital | +0.04 (−0.33 to +0.40) | +0.56 (+0.01 to +1.12) | +0.63 (+0.10 to +1.16) |

The spatial term uses 217 to 251 effective degrees of freedom of 266 on this graph (202 to 222 on Delaunay).
The model carries both an independent and a neighbour-smoothed municipality term (a BYM-type model, not the BYM2
form). How the variation splits between the two is weakly identified, so the spatial term's share is not read.

**What changed.** Education's interval now includes 0, so it is no longer robust to both specifications. With the
graph sensitivity, **urban share is the only estimate that holds in all three fits.** The other readings are
unchanged. The stability refits (200 department subsets) were not run for either spatial version: each fit takes
about 100 s of processor time, so 2,000 fits per graph would take about 55 processor-hours. **Open:** spatial
stability refits. (Run on 2026-12-15: see the next section.)

### Stability refits of the spatial sensitivity (sensitivity, computed after, 2026-12-15)

The rule was committed before any refit (`docs/rule-spatial-stability.md`). Each of the 10 per-theme spatial models
was refitted on the same 200 subsets as Part 2's stability check (each drops 3 whole development departments), on both
graphs: 4,000 fits, **none failed**. R printed no warnings in any of them (`fit_warnings.py` on the kept stderr; a
warning planted through the same capture path was caught). A Part 2 finding **held** on a graph if the full spatial
fit's 95% interval excludes 0 and at least 80% of the refits keep its sign; otherwise it **changed**
(`reports/espacial_estabilidad/`, B-053; the summary was recomputed by a second path, a SQL query over the 4,000
fits, and agrees).

| Part 2 finding | Delaunay: estimate (95% interval), sign kept | Reading | k = 5: estimate (95% interval), sign kept | Reading |
|---|---|---|---|---|
| Urban share | −0.28 (−0.40 to −0.15), 100% | held | −0.27 (−0.40 to −0.14), 100% | held |
| Education | +0.20 (+0.03 to +0.36), 100% | held | +0.14 (−0.02 to +0.31), 99.5% | changed |
| Distance to the Mexican border | −0.19 (−0.77 to +0.40), 91.5% | changed | −0.18 (−0.78 to +0.41), 93.5% | changed |
| Earlier emigration 1992–2002 | +0.33 (−0.10 to +0.76), 96% | changed | +0.20 (−0.21 to +0.61), 90.5% | changed |

**Corrected by a second replication (2026-12-26):** for earlier emigration on Delaunay the share is 97.5%, not 96%; the published count came from fits that stopped early. The reading does not change.

**What it means.** No Part 2 finding falls below the 80% sign rule in the refits: each keeps its sign in at least
90.5% of the department subsets on both graphs (so up to 9.5% of refits do flip, e.g. 19 of 200 refits for earlier
emigration on the k = 5 graph). Every "changed" comes from the full spatial fit's interval reaching 0, which the
section above already reported. So the reading stands as it was: **urban share is the only finding that holds in all
three fits and in the refits on both graphs**; education holds on the Delaunay graph only.

**Not a Part 2 finding.** Distance to the capital is not stable in Part 2: +0.04 (−0.33 to +0.40), but with a spatial
term it is: +0.56 (+0.01 to +1.12) on Delaunay and +0.63 (+0.10 to +1.16) on k = 5, sign kept in 100% of refits on
both. It is not read as a finding. Distance to the capital is itself a smooth spatial pattern, so the spatial term
competes with it in every fit (spatial confounding), and the 200 refits all share that confounding: a 100% sign share
cannot rule it out. Also, the neighbour-smoothed term's split with the independent term is weakly identified (above),
the lower bounds are +0.01 (Delaunay) and +0.10 (k = 5), and no adjustment for the 24 terms checked here (12 per graph)
was made. The other 7 terms are stable on neither graph.

**Limits.**
- The spatial term uses 83 to 224 effective degrees of freedom across the refits (each refit has fewer municipalities
  than the full fit's 266).
- The refits use `gam` (REML), the same engine as the full spatial fit; Part 2's non-spatial refits used `bam` (fREML),
  so the spatial and non-spatial sign shares come from different engines.
- Dropping 3 departments can break the graph (checked after the cold audit, computed after): on k = 5 it splits into 2
  or 3 pieces in 74 of the 200 refits, 30 of them with one municipality left without neighbours; on Delaunay it splits
  in 6, none isolated. No reading changes when only connected refits are counted (each Part 2 finding keeps its sign
  in at least 91% of them). Earlier emigration is the weak spot: its sign holds in 79.7% of the 74 split k = 5 refits
  and in 4 of the 6 split Delaunay refits (published fits, before the correction above).
- Cost: one refit measured 135 s on one thread (`docs/rule-spatial-stability.md`), more than the 100 s estimated above.

## The three promised sensitivity runs (2026-12-26)

The plan promised three runs that nobody had made (`docs/plans/FINAL-REVIEW.md` F18). Their rule was committed and pushed
first (`docs/rule-sensitivity.md`, 937ce94): development departments only, same code, seeds and settings.
- **Without split municipalities:** leaves out the 7 development municipalities whose land was later split (259 remain).
- **2009–2018:** counts departures from 2009, not 2008.
- **Upper bound:** also counts households that reported an emigrant with no declared year, or more emigrants than they listed. The published target is the lower bound.

The control run on the published data gave back the published tables. Then, coefficients with 95% intervals:

| Finding | Published | Without split municipalities | 2009–2018 | Upper bound |
|---|---|---|---|---|
| Distance to the Mexican border | −0.52 (−0.94 to −0.10) | −0.49 (−0.93 to −0.05) | −0.53 (−0.95 to −0.11) | −0.36 (−0.71 to −0.02) |
| Urban share | −0.29 (−0.43 to −0.15) | −0.31 (−0.45 to −0.17) | −0.30 (−0.44 to −0.16) | −0.27 (−0.39 to −0.15) |
| Earlier emigration 1992–2002 | +0.72 (+0.32 to +1.11) | +0.73 (+0.32 to +1.14) | +0.71 (+0.31 to +1.12) | +0.60 (+0.29 to +0.90) |
| Education | +0.23 (+0.05 to +0.40) | +0.24 (+0.06 to +0.42) | +0.22 (+0.05 to +0.40) | +0.17 (+0.02 to +0.31) |

**All four Part 2 findings held in the three runs:** no sign flips, every interval stays clear of 0, and no estimate moves
by more than half its size. Held means they survive these changes of data. The limits above stay: only the urban share
also holds under a spatial term on both graphs.

Of the other 12 rows, 3 changed (*), all in the upper-bound run, where the interval stops including 0:

| Row | Published | Without split municipalities | 2009–2018 | Upper bound |
|---|---|---|---|---|
| Mayan language | +0.23 (−0.13 to +0.58) | +0.22 (−0.13 to +0.58) | +0.24 (−0.11 to +0.60) | +0.29 (+0.00 to +0.59)* |
| Age and households | +0.18 (−0.02 to +0.38) | +0.18 (−0.02 to +0.38) | +0.18 (−0.02 to +0.38) | +0.18 (+0.02 to +0.34)* |

Mayan language counts twice, because its direct model gives +0.29 (+0.00 to +0.59) too. These are reported as changed, not as new findings:
the other runs do not show them, their lower ends sit just above 0, and nothing here is adjusted for 48 rows. All rows
are in `reports/sensibilidad/modelos_tema.csv`.

**Limits.** The three runs share most of their data with the published one, so they are not independent evidence.
"NaNs produced" appears in 14 of the 804 R calls: 4 in the control, the same number as in the published refits; 5 without
the split municipalities; 5 in 2009–2018. All 14 are department-subset refits, which feed only the sign shares
(`docs/checks/sensibilidad/warnings.txt`).

## Promised and not run (2026-12-25)

The study plan promised three more outputs that were not made (`docs/plans/FINAL-REVIEW.md` F18). The review plan left them not run and
said so; all three were made a day later:
- **The secondary target,** emigrants who left in 2008–2018 per 1,000 people counted in 2002, was run on 2026-12-26 ("Three more questions", above).
- **Each theme's own prediction gain beyond earlier emigration** (`docs/checks/theme-gains/`): no theme adds a detectable gain to the department's rate. The largest is age and
  households, +0.45 points (−0.45 to +1.17). Gains under about 0.7 to 1.2 points could be missed.
- **The loadings of the theme indices** (same folder). No sign changes between folds. Two names mislead: 96% of the labour index is how many people work or look for work, not
  unemployment, and the age index weighs the share of adults aged 18 to 59 (42%) more than household size (38%).

The plan also promised a short comparison of how each census defines emigration. In short: 2002 asked each household
about members who left in the last 10 years, and is known here by department; 2018 asked about members who left
since 2002 and have not returned, lists most of them with the year they left, and is known by municipality. The two rates are not on the same scale.

**Still not done** (found on 2026-12-31, in a second reading of the plan):
- **The separate view of single variables.** The plan allowed it only as a secondary view, with control of the false-discovery rate and a spatial block bootstrap. It was never made, so the variables inside a theme index are not read one by one.
  Six of the 12 conditions above are single variables too: urban share, the two distances, earlier emigration and the two Mayan shares. They were tested as conditions of their own, with Holm's method and the department refits, not with those two tools.
- **The theme indices fitted again on all 331 municipalities** after the test departments were opened. Parts 3 and 4 keep the fit on the 266 development municipalities.
