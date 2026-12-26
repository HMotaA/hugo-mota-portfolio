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
