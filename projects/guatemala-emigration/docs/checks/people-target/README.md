# Part 2 on emigrants per 1,000 people (descriptive, computed after, 2026-12-26)

The study plan promised a second target that was never run: emigrants who left in 2008–2018 per 1,000 people counted in
2002. This check asks whether Part 2's 12 coefficients keep their sign and rough size on it. The rule (`RULE.md`) was
committed first (d8cd687), with a dated amendment (51f508d) after a restart lost the first run, whose results nobody had
seen. The commits are local, not pushed. An examiner had already fitted the urban share on this target: −0.24 (−0.39 to
−0.10), so that row is a repeat.

**In short.** No sign flips, and 11 of the 12 move by less than half; the exception, distance to the capital, is near zero
on both targets. But the urban share and earlier emigration lose the intervals that excluded 0 when departments are left
out. By the rule, those two findings **changed**. Border distance and education held, with intervals that include 0 on
both targets. None of the 12 survives a Holm adjustment, as before.

## Result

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
| Labour | −0.01 (−0.17 to +0.15) | −0.01 (−0.17 to +0.14) | 0.85 | 1.00 | held |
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
  the households of 2018 is what shifts them. The data here do not say why (growth since 2002 and household size both
  differ between places).

## Checks

- **Base:** the 266 municipal populations sum exactly to the printed total of each of the 18 departments, in Cuadro A1
  and in Cuadro 3; the 22 printed departments sum to the national 11,237,196.
- **The pipeline can fail** (`plant.csv`): in simulated counts, planted effects came back for all 12, a planted 0 stayed
  at 0, intervals covered the truth in 94.6% and 95.0% of cases, and leaving the offset out was caught.
- **Faster engine for the refits** (`engine.json`): `bam` and `gam` differ by at most 0.00002 on 20 simulated data sets. On
  the 18 real refits the largest gap is larger, 0.0018, above the 0.001 set for the simulated ones. So the two intervals
  that changed were rebuilt with `gam` alone (`gam_jackknife.txt`): −0.497 to +0.009 and −0.066 to +1.343, the same
  reading. The other ten were not rebuilt.
- **Second path:** a linear mixed model of the log rate in statsmodels gives the same signs, within 0.03 of every
  coefficient.
- **Overdispersion** (`diagnostics.csv`): without the municipality effect the counts vary 201 to 276 times more than a
  Poisson allows, so the effect is needed. With it, about 3 remains, not 1: the model does not absorb all of it.
- **Residuals:** new data simulated from each model cover 89% to 91% of municipalities in the 90% band, but 56% to 60% in
  the 50% band. The municipality effects are not quite normal (skew −0.3 to −0.5; Shapiro p below 0.03 in all 10; at most
  3 beyond 3 SD). The predictive check has p below 0.05 in 2 of 10 models (age, housing).
- **Proportional to people:** the extra slope of log(people) is −0.07 to 0.00, within 1.1 standard errors of 0.
- **Map:** the municipality effects still cluster (Moran's I 0.20 to 0.23, p = 0.001), as on the published target. No
  spatial version was fitted, so robustness to a spatial term is unknown for this target.
- **Warnings:** one of the 31 R calls printed "NaNs produced" in mgcv's deviance residuals, in a department refit. The
  study's own refits gave the same message. A second run of the 18 refits gave it once again; every estimate and error
  is finite, and the jackknife errors come back within 0.000001 (`warning_check.txt`).

## Limits

- Household size and the undercount of households that left entirely affect both targets; agreement cannot rule them out.
- Both targets come from the same households and departments, so this is not independent evidence.
- The 2002 base ignores births, deaths and moves inside Guatemala up to 2018. Only emigrants with a declared year count.
- The jackknife rests on 18 departments, the 4 test departments are not used, and nothing here replaces a published number.
- These are associations between municipalities. They are not causes and say nothing about people or households.

Files: `people_target.py`, `people.R`, `people_target.csv` (all intervals), `diagnostics.csv`, `warning_check.py`,
`gam_jackknife.py`, and R's messages in `r_stderr_*.log`. No municipal count, rate, residual or fitted value was written to a file.
