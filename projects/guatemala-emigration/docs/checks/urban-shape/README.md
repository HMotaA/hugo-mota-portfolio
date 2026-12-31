# Is the urban association a line, does education depend on networks, and do four verdicts survive a bootstrap?

**Exploratory, computed after the published results (2026-12-26).** Rule committed before any real fit: `RULE.md`, b9d5166;
amendment 1, 26762aa (250 replications, after the Mac restarted); simulations, 5c95a04. The commits were local when this was written; they
have been in the public `main` since 2026-12-29. Development departments only: 266 municipalities, 18 departments. Associations between municipalities, never
causes, and never statements about a person or a household.

## Verdicts

| Question | Verdict |
|---|---|
| **A1.** Is the urban association a straight line? | **No bend detectable.** This does not show a straight line: only a large bend could have been seen. |
| **A2.** Do rural places near large towns have more emigration? | **Not detectable, and it depends on what counts as a town.** The Mexican pattern is neither supported nor ruled out. |
| **B.** Does education's association change with earlier emigration, or bend? | **Neither is detectable.** Both estimates have the sign the literature would predict, in a weak test. |
| **C.** Do the four verdicts survive a bootstrap for few clusters? | **Two of four keep it:** the urban share and earlier emigration. Earlier emigration depends on the version. Education and the border distance do not. |

## A and B: the five new tests

Log-odds of a household with an emigrant who left in 2008–2018. Intervals leave out one department at a time (t with 17
degrees of freedom; 16 for the rural tests, because one department has no rural municipality).

| Test | What the number is | Estimate (95% interval) | p | Holm | Detectable alone | Detectable under Holm |
|---|---|---|---|---|---|---|
| A1 urban curve | the middle minus the straight line between the ends | +0.29 (−0.04 to +0.61) | 0.08 | 0.40 | 0.42 | 0.55 |
| A2 towns of 50,000 or more | per doubling of the distance | −0.27 (−0.77 to +0.23) | 0.26 | 0.79 | 0.63 | 0.81 |
| A2 towns of 20,000 or more | per doubling of the distance | +0.01 (−0.38 to +0.39) | 0.96 | 0.96 | 0.44 | 0.57 |
| B1 education × earlier emigration | change in the education slope per 3.37 points of the earlier rate | −0.14 (−0.40 to +0.12) | 0.27 | 0.79 | 0.57 | 0.73 |
| B2 education curve | the middle minus the straight line between the ends | +0.32 (−0.07 to +0.71) | 0.10 | 0.41 | 0.67 | 0.85 |

"Detectable" is the smallest true effect the design finds about 4 times in 5, by simulation, at p < 0.05 or at Holm's first
step. Planted afresh, those effects were found in 68% to 81% of simulations; B1 is the lowest (72% and 68%), so its
figures are slightly optimistic.

- **A1.** The fitted curve (`curves.csv`) is nearly flat from 10% to 35% urban and falls after that. To be seen, a
  bend had to be about half of the whole fall that the published line implies between 10% and 83% urban (0.42 against 0.80).
- **A2.** There are 187 rural municipalities (less than 50% urban, no large town inside) and 12 towns of 50,000; 176 and 40
  with the alternative.
- **B1.** The education slope is +0.32 at the lower quartile of earlier emigration and +0.16 at the upper quartile; both
  intervals include 0 (`education_slopes.csv`). The test rests on 18 department values, worth about 6 of equal weight.
- **B2** is not a fresh question: an earlier residual check had already hinted at this bend.
- **No sign changes** when one department is left out, except with the 20,000 definition.

**A neighbour-smoothed term changes two readings about 0.** With it, B1 is −0.12 (−0.23 to −0.01) and B2 is +0.24
(+0.06 to +0.41). The other three keep intervals that include 0. These are ordinary intervals that assume one slope for
every department. In the simulations without that term, intervals of that kind gave false alarms for education in 39%
of cases at a nominal 5%. They do not change the verdict, and they are a reason to test again with municipal data on earlier emigration.

## C: the bootstrap

Wild cluster bootstrap on the scores of the linearised model, null imposed, clusters = departments, all 131,072 sign
patterns. The main version is the study's mixed model; the plain pooled logit is the case the method was published for.

| Association | Published | Bootstrap interval | p, main | Holm over 4 | p, pooled logit (its estimate) | Keeps its verdict? |
|---|---|---|---|---|---|---|
| Urban share | −0.29 | −0.54 to −0.01 | 0.045 | 0.13 | < 0.001 (−0.45) | **Yes, barely** |
| Earlier emigration | +0.72 | +0.13 to +1.57 | 0.018 | 0.07 | 0.14 (+0.54) | **Main version yes; depends on the version** |
| Education | +0.23 | −0.10 to +0.50 | 0.15 | 0.22 | 0.91 (+0.02) | **No** |
| Distance to the Mexican border | −0.52 | −1.33 to +0.12 | 0.11 | 0.22 | 0.98 (+0.01) | **No** |

- Untransformed scores give the same verdicts. This is the same split as the published check that leaves departments out.
- **None survives Holm over the four.**
- **"No" is weak evidence of no association:** with true slopes of the published size, the main version finds the border
  distance in 40% of simulations and education in 22% (urban share 68%, earlier emigration 78%).
- **What it covers:** few clusters, and departments that differ in noise. **What it does not cover:** the paper is
  about logistic models without random effects. The step to a mixed model is ours, with both variance terms held at their
  fitted values. It also does not cover spatial links across department borders, the choice of variables, or an uneven undercount.
- The pooled logit gives each municipality the weight of its households, so its estimates answer a different question.
- It was written from knowledge of the method, without the paper or the authors' code to compare with.

## Can the tests fail?

250 simulated outcomes per case, on the real inputs (`detectable.csv`, `bootstrap_size.csv`, `plants.json`).

- **True null:** false alarms in 3% to 9% of cases for the five tests, and 4% to 7% for the main bootstrap, at a nominal
  5%. The ordinary intervals of the mixed model gave 9% to 39% when slopes differ by department.
- **Planted effects** came back at their size, through the fast engine and through R for one curve and one interaction.
- **Two paths agree:** the fast bootstrap equals refitting every sample; a separate engine gives every estimate,
  standard error and p-value of the five tests to within 0.0003 (`recompute.py`).

## Model checks

- **Reproduction:** the published urban coefficient came back exactly; the four linearised models equal the published
  estimates to 14 decimals.
- **Overdispersion:** large (233 to 283 without a municipality effect, where 1 is none). The municipality effect, SD
  0.80 to 0.86, takes it up; with it the figure is 2.3 to 3.1, but few degrees of freedom remain, so that figure says little.
- **Map:** municipality effects still cluster in all five models (Moran's I 0.16 to 0.22, p at most 0.002), as in the
  published ones.
- **Warnings:** none in 112 R runs (`r_stderr.log`, checked by `fit_warnings.py`; a planted warning was caught). Temporary
  folder names were shortened in that log. All checked fits converged.

Tolerances on this page were printed by the scripts, not saved in a table.

## Limits

- The distance is a straight line between centres, not travel time, and a town is counted by its municipality.
- The sizes that can be detected rest on simulated slopes that differ by department as published; for A2 that spread is
  borrowed from the urban share.
- Earlier emigration is a department rate, not a municipality's own network. Emigrants' own schooling is not used, so B says nothing about who left.
- The published limits stay: households that left whole are missing, and the 2002 report has no income.

Files: `results.csv`, `curves.csv` (the curves as numbers), `education_slopes.csv`, `bootstrap.csv`. None holds a
municipality's own value.
