# Rule: Part 2 on the plan's secondary target, emigrants per 1,000 people (2026-12-26)

Committed locally, not pushed, before any coefficient below was computed. The result will be labelled **descriptive,
computed after**: every Part 2 result was already known.

**Question.** Do Part 2's 12 coefficients keep their sign and rough size when the outcome is the number of emigrants who
left in 2008–2018 per 1,000 people counted in 2002 (`docs/plan-emigration-drivers.md` §3, "Secondary target"), instead of
the share of 2018 households with an emigrant?

**Already seen.** An examiner had already fitted the urban share on this target: −0.24 (−0.39 to −0.10). For that row
this is a repeat, not a check made blind. While this rule was written, only totals were read: 266 municipalities,
150,278 emigrants, 9,682,895 people in 2002, no municipality with a count of 0. No other coefficient on this target was
seen by the author of this rule.

## Data

- Development departments only: 266 municipalities, 18 departments. The 4 test departments are not used.
- Count: `emigrantes_2008_2018` in `data/derived/dataset_dev.csv`.
- Base: `a1__poblacion_total` in the same file (2002 census, Cuadro A1). It must sum to the printed total of each of the
  18 departments in Cuadro A1 and in Cuadro 3, and the printed departments must sum to the printed national total.

## Model

- One Poisson multilevel model per theme, log link, offset log(people in 2002): R `mgcv::gam`, `method = "REML"`.
- The same terms, department means and z-scored inputs as `src/part2.py`; the same random intercept per department and
  random effect per municipality as `src/glmm.R`. The municipality effect absorbs overdispersion (Poisson-lognormal).
- Each coefficient is the change in the log rate per 1 SD. The published one is a change in log odds. At a base rate of
  3.83% the two scales differ by about 4%, so they are set side by side without conversion.
- Intervals: delete-one-department jackknife, 18 refits, inputs scaled once, SE = sqrt(17/18 · Σ(b_g − b)²), t with 17
  degrees of freedom; Holm over the 12. This is the method of `docs/checks/cluster-intervals/`. The model's own Wald
  intervals are shown beside them and decide nothing.

## Can the pipeline fail? (before the real counts)

Counts are simulated on the real inputs and 2002 population: rate 15.5 per 1,000, department SD 0.4, municipality SD
0.5, 20 simulations per run. All must hold, or the real step refuses to run:
1. Planted effects (+0.3; for a theme's second variable −0.3; other terms 0.1) come back: for each of the 12, the mean
   is within 3.5 Monte Carlo standard errors of the truth. The same for a planted 0.
2. The Wald intervals cover the truth in 90% to 99% of the simulations, pooled over the 12, for each of the two.
3. With the offset left out on purpose, the planted urban effect must **not** come back (3.5 standard errors or more
   away). If it did, the check could not see a wrong base.

A trial with 4 simulations, made to time and debug the code before this rule was committed, passed these bars. The
committed run uses 20, with separate draws for each model and for the planted 0.

## Checks of the real fits (aggregates only)

Per model: convergence; Pearson dispersion without and with the municipality effect; a predictive check (2,000 simulated
data sets with new municipality effects: Kolmogorov–Smirnov p, share inside the 50% and 90% bands); shape of the
municipality effects; Moran's I (999 permutations, the study's graph with links over 100 km dropped); and the slope of
log(people in 2002) when it is also a term (0 = counts grow in proportion to people) with the coefficient that leaves.
R's stderr is kept (`src/rlog.py`) and every warning is explained. A second path: a linear mixed model of the log rate in
statsmodels. These describe the fits; none changes the reading rule, and a bad one is reported as a limit.

## How it is read

Each of the 12 is compared with its published estimate and with its jackknife interval on the household target
(`docs/checks/cluster-intervals/part2_departments.csv`), on unrounded values. A coefficient **changed** if any holds:
1. **sign:** its sign flips;
2. **size:** it moves by more than half its published size;
3. **interval:** its jackknife interval starts or stops including 0.

Otherwise it **held**. A changed row whose two jackknife intervals both include 0 is marked "no signal in either".
**The finding changed** means that one of the four published findings (urban share, earlier emigration, education,
distance to the Mexican border) changed. If a Wald interval of one of the four starts to include 0, that is said too.

**To explain a difference, not to choose a target:** the same models are fitted once to emigrants per 2018 household and
to households with an emigrant per person of 2002, showing whether the count or the base moves a coefficient. No other
specification is tried. Whatever comes out is reported, and nothing here replaces a published number.

**Limits known now.** Household size and the undercount of households that left entirely affect both targets. The 2002
base ignores growth and moves inside Guatemala after 2002. Municipal associations: never causes, never about people.

Methods: `people_target.py`, `people.R`. No municipal count, rate, residual or fitted value is written to any file.

## Amendment 1, 2026-12-26, before any result on the real counts was seen

**What happened.** The Mac restarted at 09:14 and erased the working folder. The committed simulation check had already
run and **passed once** (20 simulations; planted effects and planted 0 came back, coverage 0.946 and 0.950, missing
offset caught). The fits to the real counts were under way or finished; their output was never opened and is lost.

**Change: the engine of the refits, to finish in time.** The simulations, the 18 leave-one-department-out refits, the two
explanatory runs and the refit with log(people) as a term use `mgcv::bam` with `fREML`, the engine of the study's own
200 refits (`src/part2.py`). The 10 full fits stay on `gam` with `REML`. A timing test on made-up data had shown the two
engines within 0.00002 of each other.

**New check, before the simulation check:** both engines on 20 simulated data sets (2 per theme model). Every one of the
12 coefficients must agree within 0.001, or the real step refuses to run.

**Unchanged:** data, models, 20 simulations, 18 refits, bars, seeds and the reading rule. The simulation check runs again.

## Addendum 2, 2026-12-26 (second part of the day), committed before any fit below was run

**Why.** The first part left five things open. All its results are known, and so are the household target's results on the
same views. One thing below is partly known: emigrants per 2018 household gave −0.29 for the urban share. So this is
descriptive, computed after, and nothing here changes the first reading or a published number.

Same data, terms, inputs and departments. Every fit uses `gam` with `REML`; at most 4 R processes at once.

**Control, before anything else** (`addendum.py control`): this code, run on the household target, must give back the
published urban share (estimate and error within 0.0001) with the spatial term on both graphs and with the random slope;
and a planted −0.3 must come back (within 3.5 standard errors over 20 simulated data sets) from negative binomial counts,
with one slope and with slopes that differ (SD 0.24). If not, the other steps refuse to run.

1. **Spatial term.** Each theme model with the term of `src/spatial.R` on the Delaunay and 5-nearest-neighbour graphs.
   Wald intervals, compared with the household target's spatial fits on the same graph. The 200 department-subset refits
   are not run for this target.
2. **Random slope by department, t with 17 degrees of freedom,** the interval `docs/checks/interval-coverage` recommends,
   for the 11 conditions that vary inside departments. Earlier emigration keeps its jackknife. Holm over the 12.
   Compared with `recommended_intervals.csv`. **This becomes the main interval of this check,** as it is for the
   household target; the first reading stays on the page.
3. **All 12 leave-one-department-out intervals with `gam`,** compared as before.
4. **The base.** Emigrants per 2002 person, per 2002 household and per 2018 household, and per 2002 person with
   log(population 2018 / population 2002) as a term (`data/crosswalk/growth_check.csv`, development rows). For the urban
   share, also with the random slope. Then, with department intercepts and the same terms, the urban share's association
   with each piece of the change of base: 2018 households per 2002 person = growth of households ÷ people per household in
   2002. Growth happened after 2002 and emigration lowers it, so holding it fixed explains a difference; it is not a
   better estimate.
5. **Dispersion.** Negative binomial models without the municipality effect, with both kinds of interval. Also the two
   numbers behind the "about 3": the sum of squared Pearson residuals and the degrees of freedom left.

**Reading.** Parts 1 to 3 use the three conditions of "How it is read" (sign, size, interval), against the household
target on the same view. For part 5, an estimate that differs from the Poisson one by more than half, a flipped sign or a
different interval status is named. The claims that matter are the urban share and earlier emigration.
