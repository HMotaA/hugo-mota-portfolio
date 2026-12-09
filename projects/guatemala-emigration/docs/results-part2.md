# Part 2 results: one model per theme (development departments only)

Pre-registered in `docs/prereg-part2.md` (§3, amendments 1 and 2) before any outcome model ran. Source table:
`reports/part2_models.csv` (`src/part2.py`, `src/glmm.R`). Outcome: share of households with an emigrant who left in
2008–2018 (2018 census), 266 development municipalities in 18 departments; base rate 3.83%. The locked test
departments were not used.

**How to read a row.** Each estimate is the change in the log-odds of a household having an emigrant per 1 standard
deviation (SD) of the input, within the same department (department random intercept and department means held fixed),
holding the theme's measured parents fixed. Odds ratio = exp(estimate). "Stable" = the 95% interval excludes 0 **and**
the sign holds in at least 80% of 200 refits that each leave out 3 departments.

## Stable results (5 of 16 rows; 4 distinct, the 5th is a repeat in the direct model)

| Theme | Label (pre-registered) | 1 SD = | Estimate (95% interval) | Odds ratio | Sign kept |
|---|---|---|---|---|---|
| Distance to the Mexican border | total effect, within departments | 58.8 km | −0.52 (−0.94 to −0.10) | 0.60 | 100% |
| Urban share | total effect, within departments | 26.7 points | −0.29 (−0.43 to −0.15) | 0.75 | 100% |
| Earlier emigration 1992–2002 | adjusted association, between 18 departments | 3.37 points | +0.72 (+0.32 to +1.12) | 2.05 | 100% |
| Education index | adjusted association, within departments | 1 SD of the index | +0.23 (+0.05 to +0.40) | 1.25 | 100% |

In words, within the same department, a municipality 59 km farther from the Mexican border has about 40% lower odds of
a household with a recent emigrant, and one with a 27-point higher urban share about 25% lower odds. Departments with
more emigration in 1992–2002 had more in 2008–2018 (a between-department association across only 18 departments).
More educated municipalities had higher odds, but with income unmeasured this is an association, not an effect.

## Not stable

| Theme | Label | Estimate (95% interval) | Sign kept | Why not stable |
|---|---|---|---|---|
| Distance to the capital | total effect | +0.04 (−0.33 to +0.40) | 70% | interval spans 0 |
| Maya self-identification | total effect | −0.11 (−0.46 to +0.25) | 84% | interval spans 0 |
| Maya language | total effect | +0.23 (−0.13 to +0.58) | 85% | interval spans 0 |
| Age structure | adjusted association | +0.18 (−0.02 to +0.38) | 100% | interval touches 0 |
| Farm work | adjusted association | +0.14 (−0.01 to +0.28) | 99% | interval touches 0 |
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
- **Not done yet:** the spatial check of amendment 2 (Moran's I on the municipality effects) and the prediction
  comparison (a)–(e). Until the spatial check is run, intervals assume no spatial correlation beyond departments.
