# Part 2 on emigrants per 1,000 people (descriptive, computed after, 2026-12-26)

The study plan promised a second target that was never run: emigrants who left in 2008–2018 per 1,000 people counted in
2002. This check asks whether Part 2's 12 coefficients keep their sign and rough size on it. The rule (`RULE.md`) was
committed first (d8cd687), with a dated amendment (51f508d) after a restart lost the first run, whose results nobody had
seen. The commits were local when this was written; they have been in the public `main` since 2026-12-29. An examiner had already fitted the urban share on this target: −0.24 (−0.39 to
−0.10), so that row is a repeat.

**In short** (first part, then a follow-up the same day; `RULE.md`, addendum 2, commit 6507988).
- **No sign flips among the four published findings on any view, and none moves by more than a fifth on this target's main
  fits.** But with the intervals that allow for differences between departments, two methods for the urban share and one for
  earlier emigration (corrected 2026-12-31: this said both for both), these two lose the intervals that excluded 0. By the rule, those two **changed**. Border distance and education held. Nothing
  survives a Holm adjustment.
- **Why the urban share is weaker here: household size.** More urban places had fewer people per household in 2002, so
  dividing by people makes their rate look higher than dividing by households. Growth after 2002 plays almost no part.
- **Under a spatial term the urban share holds on both graphs,** as on the household target.
- **The change of the urban share is not firm either:** per household, or with a negative binomial model, its interval
  excludes 0 again. It sits at the edge, and the choice of base or model decides the side.

## Result: leaving out one department at a time

266 municipalities in 18 departments; 150,278 emigrants; 9,682,895 people in 2002. Change per 1 SD: log odds for the
published target, log rate for the new one. Intervals leave out one department at a time (t, 17 degrees of freedom).

| Coefficient | Published target: share of households | New target: emigrants per 1,000 people | p | Holm | Reading |
|---|---|---|---|---|---|
| Urban share | −0.29 (−0.54 to −0.04) | −0.24 (−0.50 to +0.01) | 0.057 | 0.69 | **changed** (interval) |
| Earlier emigration 1992–2002 | +0.72 (+0.02 to +1.41) | +0.64 (−0.07 to +1.34) | 0.073 | 0.80 | **changed** (interval) |
| Education | +0.23 (−0.07 to +0.52) | +0.23 (−0.07 to +0.54) | 0.12 | 1.00 | held |
| Distance to the Mexican border | −0.52 (−1.19 to +0.16) | −0.53 (−1.19 to +0.14) | 0.11 | 1.00 | held |
| Distance to the capital | +0.04 (−0.41 to +0.48) | +0.01 (−0.46 to +0.47) | 0.98 | 1.00 | changed (size), no signal in either |
| Maya self-identification | −0.11 (−0.58 to +0.37) | −0.09 (−0.46 to +0.29) | 0.64 | 1.00 | held |
| Maya language | +0.23 (−0.60 to +1.05) | +0.12 (−0.60 to +0.85) | 0.72 | 1.00 | held |
| Age structure | +0.18 (−0.08 to +0.44) | +0.12 (−0.14 to +0.37) | 0.34 | 1.00 | held |
| Farm work | +0.14 (−0.10 to +0.37) | +0.15 (−0.09 to +0.39) | 0.20 | 1.00 | held |
| Labour | −0.01 (−0.17 to +0.15) | −0.01 (−0.17 to +0.14) | 0.84 | 1.00 | held |
| Housing | −0.02 (−0.29 to +0.24) | −0.02 (−0.31 to +0.28) | 0.91 | 1.00 | held |
| Services | +0.18 (−0.18 to +0.53) | +0.17 (−0.18 to +0.53) | 0.32 | 1.00 | held |

- **The two changes are small moves across a line.** The urban share moves by 17% of its size and earlier emigration by
  11%; both intervals only just excluded 0 before. "Held" on education and the border does not make them firmer.
- **The model's own intervals tell a kinder story.** Like the published ones, they assume one slope for every
  department. On the new target they still exclude 0 for the four findings: urban share −0.38 to −0.10, earlier
  emigration +0.24 to +1.03, education +0.06 to +0.41, border −0.94 to −0.11. Farm work's now just does too (+0.00 to
  +0.30, against −0.01 to +0.28). By the rule, these decide nothing.
- **Maya language** is the nearest to the size limit: it moves by 45%, with no signal on either target.
- **Leaving out any one department** flips no sign among the four findings.
- **What moves the coefficients is the base, not the count.** Emigrants per 2018 household give −0.29 for the urban share
  and +0.71 for earlier emigration, almost the published values. Households with an emigrant per person of 2002 give
  −0.23 and +0.61. So counting emigrants instead of households matters little; dividing by the people of 2002 instead of
  the households of 2018 is what shifts them. This first part does not say why; the follow-up below points to household size
  for the urban share and to growth in the number of households since 2002 for earlier emigration.

## Checks of the first part

- **Base:** the 266 municipal populations sum exactly to the printed total of each of the 18 departments, in Cuadro A1
  and in Cuadro 3; the 22 printed departments sum to the national 11,237,196.
- **The pipeline can fail** (`plant.csv`): in simulated counts, planted effects came back for all 12, a planted 0 stayed
  at 0, intervals covered the truth in 94.6% and 95.0% of cases, and leaving the offset out was caught.
- **Faster engine for the refits** (`engine.json`): `bam` and `gam` differ by at most 0.00002 on 20 simulated data sets. On
  the 18 real refits the largest gap is larger, 0.0018, above the 0.001 set for the simulated ones. So the two intervals
  that changed were rebuilt with `gam` alone (`gam_jackknife.txt`): −0.497 to +0.009 and −0.066 to +1.343, the same
  reading. All 12 were then rebuilt with `gam` (`addendum_jackknife.csv`): no bound moves by more than 0.0005 and every
  reading is the same.
- **Second path:** a linear mixed model of the log rate in statsmodels gives the same signs, within 0.03 of every
  coefficient.
- **Overdispersion** (`diagnostics.csv`): without the municipality effect the counts vary 201 to 276 times more than a
  Poisson allows, so the effect is needed. With it, about 3 remains, not 1. That is a ratio of two small
  numbers, not a large misfit ("Dispersion" below).
- **Residuals:** new data simulated from each model cover 89% to 91% of municipalities in the 90% band, but 56% to 60% in
  the 50% band. The municipality effects are not quite normal (skew −0.3 to −0.5; Shapiro p below 0.03 in all 10; at most
  3 beyond 3 SD). The predictive check has p below 0.05 in 2 of 10 models (age, housing).
- **Proportional to people:** the extra slope of log(people) is −0.07 to 0.00, within 1.1 standard errors of 0.
- **Map:** the municipality effects still cluster (Moran's I 0.20 to 0.23, p = 0.001), as on the published target. The
  spatial fits are below.
- **Warnings:** one of the 31 R calls printed "NaNs produced" in mgcv's deviance residuals, in a department refit. The
  study's own refits gave the same message. A second run of the 18 refits gave it once again; every estimate and error
  is finite, and the jackknife errors come back within 0.000001 (`warning_check.txt`).

## Follow-up

First, a control (`addendum_control.json`): the new code gives back the household target's published urban share with a
spatial term and with a random slope, and a planted effect comes back from negative binomial counts.

### A slope that may differ by department (the main interval of this check)

Random slope, t with 17 degrees of freedom, as `docs/checks/interval-coverage` recommends; earlier emigration keeps its
leave-one-out interval. Holm over the 12 (`addendum_slope.csv`).

| Coefficient | Share of households | Emigrants per 1,000 people | p | Holm | Reading |
|---|---|---|---|---|---|
| Urban share | −0.22 (−0.42 to −0.01) | −0.18 (−0.38 to +0.02) | 0.077 | 0.80 | **changed** (interval) |
| Earlier emigration 1992–2002 | +0.72 (+0.02 to +1.41) | +0.64 (−0.07 to +1.34) | 0.073 | 0.80 | **changed** (interval) |
| Education | +0.32 (−0.04 to +0.67) | +0.31 (−0.04 to +0.67) | 0.077 | 0.80 | held |
| Distance to the Mexican border | −0.53 (−1.01 to −0.05) | −0.53 (−0.98 to −0.08) | 0.024 | 0.29 | held |

**Dated note, 2026-12-28:** the random slope was later withdrawn for the border distance (`docs/checks/interval-coverage`). The interval to quote on the household target is the CR2 one, −0.52 (−1.21 to +0.18), which includes 0.
CR2 was not computed on this target, so "held" in that row says only that the two random-slope intervals agree.

The other eight include 0 on both targets. Seven held; distance to the capital changed in size, with no signal in either.

### With a spatial term

Model intervals, as published for the household target (`addendum_spatial.csv`).

| Coefficient | Delaunay: households | Delaunay: people | 5 nearest: households | 5 nearest: people |
|---|---|---|---|---|
| Urban share | −0.28 (−0.40 to −0.15) | −0.24 (−0.37 to −0.12) | −0.27 (−0.40 to −0.14) | −0.24 (−0.37 to −0.11) |
| Education | +0.20 (+0.03 to +0.36) | +0.19 (+0.03 to +0.35) | +0.14 (−0.02 to +0.31) | +0.14 (−0.02 to +0.31) |
| Distance to the Mexican border | −0.19 (−0.77 to +0.40) | −0.22 (−0.80 to +0.36) | −0.18 (−0.78 to +0.41) | −0.21 (−0.80 to +0.37) |
| Earlier emigration 1992–2002 | +0.33 (−0.10 to +0.76) | +0.28 (−0.13 to +0.70) | +0.20 (−0.21 to +0.61) | +0.16 (−0.23 to +0.56) |

**Same verdicts as the household target:** among the four findings, only the urban share excludes 0 on both graphs. Distance to the capital does too; it is again above 0 (+0.56 and +0.61) and again not claimed (corrected 2026-12-31: this said that it turns positive, but without the graph it is +0.01). Five other rows across
the two graphs change sign or size, with no signal in either. These intervals assume one slope for every department, and the 200 department-subset refits were not run here.

### Why the base matters

Urban share, emigrants divided by each base (`addendum_base.csv`):

| Emigrants per | One slope | Slope by department, t with 17 |
|---|---|---|
| person in 2002 | −0.24 (−0.38 to −0.10) | −0.18 (−0.38 to +0.02) |
| person in 2002, holding population growth fixed | −0.25 (−0.39 to −0.11) | −0.18 (−0.39 to +0.02) |
| household in 2002 | −0.29 (−0.43 to −0.15) | −0.22 (−0.42 to −0.02) |
| household in 2018 | −0.29 (−0.43 to −0.15) | −0.22 (−0.42 to −0.03) |

**In plain words:** what moves the urban share is counting people or households, not the year. Within departments, a place 1
SD more urban had about 4.5% fewer people per household in 2002 (−0.046 in logs, standard error 0.006). Its
households grew no faster to 2018 (+0.001, standard error 0.010), nor did its population (−0.005, standard error 0.010). That 0.046 is the whole gap
between −0.24 and −0.29 (`addendum_base_pieces.csv`). Neither base is the right one: one describes emigration per person,
the other per household. Growth came after 2002 and emigration lowers it, so holding it fixed explains, and does not
improve, the estimate.

Earlier emigration is different: household size barely matters (+0.65 per household of 2002). It is +0.71 per household of
2018, so growth of households after 2002 accounts for most of its shift.

### Dispersion

The "about 3" is about 12 of squared Pearson residuals, over all 266 municipalities, divided by the 4 degrees of freedom
that the municipality effects leave. It says that little is left to judge, not that the counts scatter widely.

Negative binomial models replace the municipality effect with their own dispersion, which comes out at 0.90 to 1.01
(`addendum_nb.csv`). Against the Poisson models:
- **Urban share:** −0.30 (−0.52 to −0.07) leaving out departments, and −0.25 (−0.42 to −0.08) with a slope by
  department. Both exclude 0; the Poisson ones did not. Holm 0.16 and 0.08.
- **Earlier emigration:** +0.56 (−0.11 to +1.23). Same reading.
- **Border distance:** −0.48 (−1.06 to +0.10) and −0.52 (−0.96 to −0.08). Same readings.
- **Education** is sensitive to the model: +0.08 (−0.20 to +0.36) leaving out departments, a third of the Poisson
  estimate, and +0.20 (−0.10 to +0.50) with a slope by department.
- **Farm work** with a slope by department excludes 0, +0.18 (+0.02 to +0.33), Holm 0.28, which the Poisson model does
  not show. Not a finding.
- Other rows without a signal change size, and distance to the capital and labour also sign; all include 0 in both models.

The negative binomial model was the check, not the chosen model: that its urban interval excludes 0 does not undo the
reading above. It shows how close to the edge the reading is.

R printed no warnings in the follow-up's 487 calls.

The counts of warnings and calls on this page were printed by the scripts, not saved in a table.

## Limits


- Household size and the undercount of households that left entirely affect both targets; agreement cannot rule them out.
- Both targets come from the same households and departments, so this is not independent evidence.
- The 2002 base ignores births, deaths and moves inside Guatemala up to 2018. Only emigrants with a declared year count.
- The jackknife rests on 18 departments, the 4 test departments are not used, and nothing here replaces a published number.
- These are associations between municipalities. They are not causes and say nothing about people or households.

Files: `people_target.py`, `people.R`, `people_target.csv` (all intervals), `diagnostics.csv`, `warning_check.py`,
`gam_jackknife.py`, `addendum.py`, `addendum.R`, `addendum_*.csv`, and R's messages in `r_stderr_*.log`. No municipal count, rate, residual or fitted value was written to a file.

To repeat, from the project folder; everything it reads is in the repository. `.venv/bin/python docs/checks/people-target/people_target.py STEP`, with STEP `base`, `engine`, `plant`,
`real`, in that order; then `warning_check.py`, `gam_jackknife.py` and `addendum.py STEP [processes]`, with STEP `control` first, then `slope`, `jackknife`, `spatial`, `base`, `nb`.
They write over the tables here, so `git diff` shows what did not come back.
