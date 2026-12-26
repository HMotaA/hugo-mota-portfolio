# Rule: is the urban association a line, does education depend on networks, and do four verdicts survive a bootstrap?

**Status.** Written 2026-12-26, before any fit of these models with the real outcome, and committed locally, not pushed.
**Exploratory, computed after the published Part 2 results.** The author knew every published result, including the
residual check that hinted at a downward bend of education (p = 0.004 before correction), so B2 is not a fresh question.
Development departments only (18 departments, 266 municipalities). Associations, never causes.

**Seen before this commit:** the inputs (urban shares, town sizes, distances), and trial runs of these scripts on
simulated outcomes. The real 2018 counts were in the loaded file and were overwritten before use; nothing of them was
printed or fitted.

## Common to the new tests

- **Model:** the study's own (`src/glmm.R`: binomial, logit, department and municipality random effects, REML), with the
  published theme's terms and department means, plus the new column and its own department mean. Inputs are scaled once,
  over the 266 municipalities.
- **Interval and p-value:** leave out one department at a time; t with 17 degrees of freedom (16 for the rural tests:
  one department has no rural municipality).
- **Holm over five tests:** A1, A2 with each of its two town definitions, B1, B2.
- **First step of the run:** the published urban coefficient must come back within 0.000001, or the run stops.

## Question A: the urban association

**A1, curve.** The urban model (urban share, earlier emigration, both distances) plus the non-linear column of a
restricted cubic spline of the urban share. Knots at the 10th, 50th and 90th percentiles of the 266 shares: 10.2%,
33.3% and 82.6%. **Reported number:** the departure from a line, meaning the log-odds halfway between the outer knots
(46.4% urban) minus the average of the log-odds at the outer knots. Above 0, the middle has more emigration than a line.

**A2, rural places near towns.**
- **Rural municipality:** less than 50% of its 2002 population is urban, and it holds no large town itself.
- **Large town:** a municipality with at least **50,000** urban residents in 2002 (12 towns). **Alternative, fixed
  now:** at least **20,000** (40 towns).
- **Distance:** straight line between the municipalities' centres in `geo_2002.csv`, in km, entered as log base 2.
- **Model:** the urban model on the rural municipalities only (187; 176 with the alternative), department means taken
  over them. **Reported number:** the change in log-odds per doubling of the distance. Below 0, nearer places have more
  emigration, as Hamilton and Villarreal (2011) found in Mexico.
- Towns in the 4 locked departments count as towns (0 of the 12; 2 of the 40), from their 2002 population and position.
  No outcome of those departments is read.

## Question B: education

**B1, networks.** The education model plus education × the department's 1992–2002 rate. **Reported number:** the change
in the education slope per 1 SD (3.37 points) of that rate. McKenzie and Rapoport (2010) would predict a value below 0.
**This is a weak test, stated in advance:** the rate has 18 values, and after the other terms the column's variation is
worth about 6 departments of equal weight, one of which holds 22% of it. The department rate is also not a municipal network,
and it is known to go with much else that differs between departments. So B1 can suggest, never settle.

**B2, bend.** The education model plus a spline column for the education index, built as in A1.

## Question C: a bootstrap for few clusters

For the urban share, earlier emigration, education and the border distance: the wild cluster bootstrap on the scores of
the linearised model, null imposed, Rademacher signs, clusters = departments, t from the usual cluster-robust standard
error (CV1). With 18 departments all 2^17 distinct sign patterns are used, so there is no random draw.
- **Main version (S on the mixed model):** the study's model, linearised at its restricted fit (working response,
  working weights, both variance terms held at their REML values), scores transformed by leave-one-department-out
  restricted fits. This extends the method to random effects; **the paper does not cover it.**
- **Beside it:** the untransformed scores (C), and both versions on a plain pooled logit without random effects, which is
  the case the paper covers. The pooled logit weighs municipalities by their households, so it estimates something else.
- **Verdict:** an association keeps its published verdict (95% interval excludes 0) if the main version gives p < 0.05.
  Holm over the four is shown beside it. If the versions disagree, the answer is "depends on the version".
- Implemented from the author's knowledge of MacKinnon, Nielsen and Webb (2025), without the paper or their
  code at hand. The interval inverts the same test in the model linearised at the full fit.

## Before the real run: can each test fail, and what can it detect?

`plants.py`, simulated outcomes on the real inputs, 500 replications each: published slope of the theme, published
variances, slopes that vary by department with the published SD, base rate 3.83%, and municipality effects that
cluster on the map (35% of their variance smooth over neighbours, which gives a Moran's I near 0.2). For A2 no slope SD is
published; the urban share's is borrowed, per 1 SD of log distance. This is an assumption.
- **True null:** the share of false alarms. A test above 10% at the 5% level is reported as unreliable.
- **Smallest detectable effect:** the effect found in 80% of replications, alone (p < 0.05) and at Holm's first step
  (p < 0.01); then planted and simulated afresh to confirm. The simulations use a fast engine, checked against R.
- **Bootstrap:** its false alarms with a zero slope, and how often it finds a slope of the published size.

## How each outcome is read

| Outcome | Words used |
|---|---|
| Holm p < 0.05 | "found", with its direction |
| p < 0.05 alone, Holm p at or above 0.05 | "a hint that does not survive correction" |
| p at or above 0.05 | "not detectable", with the interval and the smallest detectable effect. **Never "a straight line", "no interaction" or "no difference"** |

- A2 supports the Mexican pattern only if it is found, below 0, with the main definition and has the same sign with the
  alternative.
- **Model checks, for every new model:** dispersion with and without the municipality effect; Moran's I of the municipality
  effects (999 permutations); one refit with a neighbour-smoothed term. If that refit's 95% interval changes the reading
  about 0, the README says so. Every R warning is kept in `r_stderr.log` and explained.
- Published output: `results.csv`, `curves.csv`, `education_slopes.csv`, `bootstrap.csv`, `detectable.csv`,
  `bootstrap_size.csv`, `plants.json`. No municipality's count, rate, residual or fitted value.
- Any change after this commit is an amendment at the end of this file.

## Amendment 1, 2026-12-26, before any fit with the real outcome

- **250 replications, not 500.** The Mac restarted during the first full run of `plants.py` and nothing of it was seen or kept;
  the time left does not allow 500. A false-alarm rate of 5% is then known to about ±3 points and a power of 80% to
  about ±5 points (95%).
- At most 3 processes, not 4.
- **Disclosed:** the rule's commit (b9d5166) also holds the output of a 40-replication trial of `plants.py`
  (`detectable.csv`, `bootstrap_size.csv`, `plants.json`), seen before the rule was committed. The full run replaces it.
