# Plan: what goes with emigration in Guatemala (2002 → 2018) — v4, approved by Hugo 2026-12-08 (decisions §9; cold-review values §12)

v2 applied a cold methods review (2 blockers, 7 majors, 1 minor; all addressed, listed in §10). v3 applies Hugo's
model stress test of 2026-12-08 (DAG, GP, GMM, BNN, VAE; §11).

## 0. Structure: four parts (Hugo, 2026-12-08)

| Part | Question | Level | Where in this plan |
|---|---|---|---|
| 1. Predict | Did 2002 conditions predict 2018 emigration by municipality? | 331 municipalities | §3, §5 |
| 2. What matters | Which themes go with emigration, beyond earlier emigration? A pre-registered DAG says what to adjust for; PCA builds the themes; the regression tests them | 331 municipalities | §4, §5 steps 0, 4, 7, 8 |
| 3. Types | Municipality types (GMM on theme indices); household types (latent class analysis) and look-alikes of households that sent emigrants, as counts | 331 municipalities; 3.3 million households | §6 |
| 4. Probability by traits | How likely is someone with given traits to leave within a year? | person-years, published by group | §6b |

Parts 1 and 2 share one dataset and one pre-registration; 3 and 4 each get a short design note before they start.

## 1. The question

**Which municipal conditions in 2002 went with more emigration in 2008–2018, beyond what earlier emigration
already predicts?** Phase 3 then describes **types of households and emigrants** where emigration is concentrated.

Wording rules (on every page and in every write-up):
- Association and prediction, never cause. "The model leans on X", never "X causes emigration".
- **Ecological level:** results are about municipalities: "municipalities with more X had a higher share of
  households with an emigrant". Never read as traits of the households or people who left.
- Never a score for a family or a person.

Users: a migration or development analyst choosing where to focus; the PhD committee. Kill criterion on record: no
named user for a 15-minute round by 2027-01-06 → portfolio-only.

## 2. What the 2002 → 2018 design does and does not solve

- It **does** give the right time order for prediction: 2002 conditions were measured before the 2008–2018
  departures.
- It **does not** remove feedback from earlier emigration. Emigration was already large in the 1990s; 2002 housing,
  schooling and appliances in high-emigration places already reflect remittances from 1992–2002. Any 2002 variable
  that tracks earlier emigration will look predictive.
- **Guard:** every model includes **earlier emigration** (the 1992–2002 rate) as an input, and each theme is reported
  by **what it adds beyond it** (the gain in fit and its partial association).
- **Limit, stated plainly:** the report gives the 1992–2002 rate only **by department** (Cuadro 16). A municipal rate
  needs the 2002 microdata (IPUMS sample, application pending; whether it carries the emigration question and
  municipality codes is **not verified**). Until then, earlier emigration is a department-level input, so it cannot
  separate municipalities in the same department, and anything that works at department level (border distance,
  language region, coffee prices) is mixed into it. If IPUMS has the municipal rate, it replaces the department rate.
  *Note of 2026-12-30:* the IPUMS sample does carry the question, for single municipalities or, under 20,000 people, groups of neighbours. It has not been used (`docs/data-card.md`).

## 3. Units, target and data (verified 2026-12-08 unless marked)

- **Unit:** 331 municipalities on 2002 boundaries. 2018 has 340; the 9 new ones are mapped back (§5 step 1).
- **Primary target:** among 2018 households, the share with at least one emigrant who left in **2008–2018** (the same
  10-year window as the 2002 question). Modelled as counts (households with / without) so small municipalities carry
  less weight.
- **Secondary target:** 2018 emigrants who left in 2008–2018 per 1,000 people counted in 2002 (a base not shaped by
  2018 emigration).
- **Known biases of the target:**
  - Households that left entirely are missing from both counts. This undercount is likely largest where emigration
    is highest, so it pulls associations toward zero. It is a stated threat, not a noise term.
  - Recall: recorded departures rise from about 6,000 (2002) to 27,182 (2016).
  - 12,368 departures have year 9999 (not declared). They come from the same 2018 roster as the target, so their
    share is **never an input to any prediction model** (it would leak the target back in). They are handled only by
    two bounding runs: all of them inside the window, none of them. Base of the share, if it is described: 9999
    departures ÷ all 2018 emigrant records of the municipality.
  - **Amendment 1 (2026-12-08, before any 2018 outcome was read):** the 2018 files show a second unknown. 27,212
    households answered that someone left since 2002 but listed nobody, and households report 301,069 emigrants
    against 242,203 listed with details (58,866 without year, sex or age). The upper bound therefore counts a
    household if it has a listed emigrant in the window, **or** answered yes and has a 9999 year or an emigrant
    without details. The lower bound (the primary target) counts declared years in the window only.
  - **Window note (same amendment):** "2008–2018" means calendar years 2008 to 2018 inclusive (the owner's decision;
    about 10.6 years up to the July–August 2018 count, against 10 years in 2002; corrected the same day from "10.9 years up to the November 2018 count", which had the census month wrong). A 2009–2018 version is kept as a
    sensitivity check.
- **Earlier emigration:** 2002 households with someone who left in 1992–2002 (Cuadro 16 × total households;
  department level). Definitions are compared in a short table: 2002 asked per household for the last 10 years; 2018
  lists each emigrant with a year.
- **Inputs:** 228 verified 2002 variables from 22 tables (counted in the data audit; first estimated at about 150), grouped into **pre-registered theme indices** (§4);
  distance to the Mexico border and to the capital from household-weighted centroids of 2018 dwellings, on 2002
  boundaries. **The centroids are a 2018 measurement** (stated on the page); settlement patterns move little in
  16 years, so the leak is small, but it is disclosed.

## 4. Theme indices (fixed before any result)

| Theme | From | Index |
|---|---|---|
| Services | water, sanitation, electricity, cooking fuel, rubbish (B2–B4, C2) | first principal component (PC1) |
| Housing | floor, wall, roof, rooms, crowding (B1, D2–D5) | PC1 |
| Education | literacy, schooling, attendance (A4, A5) | PC1 |
| Farm work | agriculture share of jobs, own-account and unpaid family work (A7–A9) | PC1 |
| Labour market | activity and unemployment (A6, A10, A11) | PC1 |
| Age and households | share 15–17 and 18–59, sex ratio, household size (A1; household size = D1 population in private dwellings ÷ C2 households, amendment 2) | PC1 |
| Urban | urban share (A1) | the share itself |
| Identity and language | Maya share, Mayan language share (A2) | the shares themselves (2 inputs) |
| Geography | border distance, capital distance | 2 inputs |
| Earlier emigration | 1992–2002 department rate | 1 input |

**Amendment 2 (2026-12-08, data audit, before any model):** household size comes from D1 and C2 (complete for all
331 municipalities) instead of A3 and C1: A3 has 74 doubtful cells and C1's municipal averages lost their decimal point
in the scan (`docs/data-decisions.md` D-06 to D-08).

Each PC1 is fitted **inside each training fold only** and its loadings are published. **Sign anchor:** PCA can
flip PC1 between folds, so each PC1 is turned to give its anchor variable a positive loading: Services = share with
piped water; Housing = share with a dirt floor (so higher = poorer housing); Education = literacy share; Farm work =
agriculture share of jobs; Labour market = activity rate; Age and households = mean household size. **Parts 3 and 4**
use one PCA fit on the 18 development departments (anchored the same way); a refit on all 331 happens only after
step 9 opens the test set. Single variables are shown
only as a secondary view, with false-discovery-rate control and a spatial block bootstrap for their intervals.

## 5. Method (all choices below fixed in the pre-registration commit)

0. **Causal diagram (DAG), drawn before any data is opened (Hugo, 2026-12-08).** Drawn by hand in dagitty from the
   literature and the census design, committed with the pre-registration, **never learned from the data** (with 331
   municipalities and about 10 themes, structure learning is unreliable and cannot separate equivalent diagrams).
   - **Timing in the diagram:** 2002 housing and services come before 2008–2018 emigration, so they cannot be
     shaped by it. They can be shaped by **earlier** (1992–2002) emigration through remittances, so the diagram
     carries "earlier emigration → 2002 housing / services → 2008–2018 emigration". For each theme the pre-registration
     states its role in each model: exposure, mediator of earlier emigration, or adjuster.
   - **One model per theme:** for each theme the DAG gives its adjustment set, and that theme's published coefficient
     comes from its own regression (the primary model form of step 4, with only that adjustment set), labelled
     **total** or **direct**. The all-themes model of step 4 is used for prediction (5c) and the gap map, never to
     read coefficients (the "Table 2 fallacy").
   - **Checks of the DAG:** only implications that **do not involve the 2018 outcome** are tested, on the development
     departments, so no check reads the outcome before validation. Test: partial correlation with a
     department-cluster bootstrap (2,000 resamples, fixed seed), alpha 0.05, Holm correction across checks. A check
     whose power is below 0.8 at a partial correlation of 0.3 (e.g. anything that uses the department-level earlier
     emigration rate, effective n = 18) is reported as **uninformative**, never as passed. A failed check changes the
     DAG only by a dated, disclosed amendment.
   - It stays ecological: it says what to adjust for between municipal conditions, not who leaves.
1. **Crosswalk = go/no-go gate.** Read the creation decree of each of the 9 new municipalities. Flag any created from
   more than one parent. Sensitivity run without the affected 2002 parents. If the crosswalk cannot be built
   cleanly, stop and report before anything else.
2. **Extract Cuadro 16** (department shares must add to 100.0) and Cuadro 17.
3. **Lock the test set first, then audit.** Test = 4 departments drawn at random **within strata** of 2002
   emigration rate and size (fixed seed), written to a file and not opened. Then the `data-audit` skill on the
   development departments only.
4. **Primary model form:** a binomial multilevel regression (logit link) on household counts, with the theme indices,
   earlier emigration and distance as inputs, a department random intercept and **a municipality-level random effect
   for overdispersion** (each municipality has thousands of households, so a plain binomial gives intervals far too
   narrow and the gap map would flag almost everything). Residual
   spatial check: if Moran's I on residuals has p < 0.05, a spatial random effect (BYM2, from municipal centroids'
   neighbours) is added. This is stated now, not decided later.
   **Amendment 3 (2026-12-08, before any outcome model; Hugo's decision):** each theme's own coefficient model
   (step 0) also includes the department mean of the theme and of each municipal variable in its adjustment set
   (Mundlak terms), so its coefficient is a within-department association that department factors cannot bias.
   Earlier emigration, a department value, gets none. Labels per theme, the causal diagram and all fixed values are
   in `docs/prereg-part2.md`. The prediction models and the comparison rule (steps 5 to 7) are unchanged.
5. **Prediction comparison (secondary), each defined as it runs in a fold:**
   - (a) national mean of the training departments, household-weighted;
   - (b) earlier emigration only: a logit fit from the 1992–2002 department rate (known for the held-out department,
     since it is a 2002 input);
   - (c) the primary model's fixed part (a held-out department's random intercept is 0);
   - (d) shallow gradient boosting on the same inputs (no department feature);
   - (e) a Gaussian process (GP) on the same inputs (replaces TabPFN, 2026-12-08): binomial likelihood (Laplace
     approximation) with a **white-noise term on the latent scale** (overdispersion), one length scale per input
     (ARD) with gamma priors fixed in the pre-registration, inputs standardised inside each fold, 10 restarts with
     fixed seeds. Earlier emigration is a department-level value, so it can act like a department feature: one GP
     run is also reported with earlier emigration only as a linear mean term. **The kernel measures distance only between 2002 inputs,
     never on the map:** a map kernel would predict a held-out department from its neighbours' 2018 values, which
     is map filling, not prediction from 2002, and would beat baselines that cannot see neighbours. A map version
     is allowed only with a matching neighbour baseline. Length scales have no sign, so their rule is separate:
     shown as a second reading of what matters only if an input's rank by 1 / length scale stays in the top 3 in at
     least 80% of the 18 folds.
6. **Validation:** leave one department out over the **18 development departments** (18 folds), with tuning nested
   inside each fold. Scores: mean absolute error in percentage points, municipality-weighted (primary) and
   household-weighted (secondary); errors also shown per department. **Calibration (all models):** per fold, the
   held-out observed logit share regressed on the predicted logit share; slope within 0.8–1.2 when pooled over folds,
   and 90% prediction intervals covering 80–97% of held-out municipalities. A model outside these limits is reported
   as miscalibrated beside its error.
7. **Comparison rule:** a model beats (b) only if the paired fold-wise improvement is at least **0.5 percentage
   points** and its 95% interval (cluster bootstrap over departments) excludes 0. Otherwise the result is written
   "no detectable improvement at this sample size, with the interval".
8. **Stability:** a theme is called stable only if its own model's (step 0) 95% interval excludes 0 **and** its sign
   holds in at least 80% of 200 subsamples that each drop 3 whole development departments (fixed seed).
9. **Open the 4 test departments once,** as a sanity check only (4 clusters cannot rank models); report the result.
10. **Gap map** ("more / less emigration than 2002 conditions predicted"): published only with intervals; only
    municipalities whose interval excludes 0 are flagged.

Code is written by the local model through coder briefs; tests and a hidden reference come first.

## 6. Phase 3 (after the municipal result): household and emigrant types, by clustering

- **Method:** latent class analysis on categorical 2018 answers (a Gaussian mixture is not used here: it assumes
  continuous measures, and on 0/1 answers it finds groups made by the coding); k-prototypes or HDBSCAN as a check.
  Clustering does not predict: each type's emigration rate is computed afterwards, with its base and interval.
- **Municipality types (2026-12-08):** a Gaussian mixture model (latent profile analysis, diagonal covariance with
  varying volumes) on the continuous 2002 theme indices, e.g. "rural, farm-based, far from the border". **Fitted on
  the development departments only;** the test municipalities are assigned to types only after step 9 opens them.
  Housing and Services are **included**: they describe 2002 conditions, which is what the types are about; because
  they partly reflect earlier emigration, each type also shows its earlier emigration rate beside its 2018 share.
  Each type's 2018 emigration share is computed afterwards, with its interval.
- **Number of types (pre-registered; both levels):** at millions of households BIC keeps adding types, so BIC alone
  is not the rule. k is searched from 2 to 8; the number is the smallest k where (a) the BIC gain from k to k+1 is
  less than 10% of the gain from 1 to 2, (b) over 200 bootstrap refits (fixed seeds), each refit assigns **all
  original units** and the median adjusted Rand index against the original grouping is at least 0.8, and (c) every
  type has at least 1,000 households (household level) or 15 municipalities (municipality level). **Fallback:** if
  no k passes, k = 2 is reported and labelled unstable. Latent class analysis: 20 random starts per k, fixed seeds.
- **Two sets of types, kept apart:** (a) households, from traits less shaped by remittances (head's schooling,
  ethnicity and language, area, household size and ages; housing and appliances only described, not clustered);
  (b) emigrants (sex, age at departure, year), e.g. minors who left, young men 15–29: these are **cross-tabulations,
  not a clustering**.
- **Look-alikes, as counts (Hugo, 2026-12-08):** household clusters are fitted on households of the development
  departments (test departments assigned after step 9); each cluster's share of
  households with an emigrant is computed afterwards. Clusters where that share is high are "types like the households
  that sent emigrants". The output is **how many households without an emigrant belong to those types, per
  municipality and group** (an exposure count with an interval), never a list of households or people.
- **Reconstruct households before departure:** emigrant households lost members, so in 2018 they look older and
  smaller than they were. Each emigrant's sex and age at departure is known, so the household is rebuilt with them
  added back (ages moved to the departure year) before clustering. A sensitivity run without the rebuild is reported.
- **People:** the 2018 file records only sex, age at departure, year and municipality for emigrants (they were not
  there to answer the rest), so "people like those who left" can only be groups such as "men 18–29 in rural
  municipalities of X", shown as counts.
- **"Vulnerable" defined before the run** (decision 4).
- **Ecological care:** these are 2018 household types; the reverse-causation and whole-household biases of §3 apply.
  Its own short design note is written and approved before phase 3 starts.
- **Guardrails:** a type is published only as an aggregate with at least 1,000 households nationally and at least 50
  per municipality shown (smaller cells suppressed); no household or person score is stored, exported or shown; raw
  2018 rows stay on the Mac and scripts print aggregates only; the page says the types describe groups and must not
  be used to screen people.

## 6b. Part 4: probability of leaving, by traits

- **Design: a discrete-time event model** (logistic regression on person-years). Every person who could have left in
  2008–2018 contributes one row per year at risk: emigrants until their departure year (event = 1 that year), people
  still there in 2018 for every year (event = 0). This handles age and time correctly: a 20-year-old in 2018 was 10
  in 2008.
- **Risk set (pre-registered):** ages 10–59 at risk; each person enters at the later of 2008 and the year they turn
  10, and leaves the risk set at 60. Emigrants with year 9999: the two bounding runs of §3 (excluded; or included
  with a year drawn from their municipality's declared-year distribution, 20 multiple imputations, fixed seeds).
  **Stated as proxies on the page:** household traits, area and municipality are 2018 values applied back to
  2008–2018; people who moved in from elsewhere in Guatemala are counted where they lived in 2018. If the emigrant
  was the household head, the head's traits are taken after the rebuild of §6.
- **Size: collapsed to cells, never person-year rows.** About 10 million people over 11 years is on the order of 100
  million person-years. Every model is fitted on **covariate-pattern cells** (sex × 5-year age band × year ×
  household traits × municipality) with counts of person-years and events, so the binomial fit equals the full
  logistic fit, and the work stays in aggregates. The same cells feed all three models (LightGBM and the MLP with
  counts as weights). If the multilevel fit does not finish in a timing run on development data (limit set in the
  pre-registration), municipality enters only through its 2002 themes plus a department random intercept; decided
  before any held-out score is read.
- **Traits available:** for emigrants the census has only sex, age at departure, year and household; so the model
  uses sex, age, year, the household's traits least shaped by remittances (head's schooling, ethnicity and language,
  area, rebuilt size and ages, §6) and the municipality's 2002 context (themes from part 2). Housing and appliances
  are left out (remittances buy them).
- **Bake-off of three models on equal terms (Hugo, 2026-12-08),** same inputs, same cells, same held-out
  departments (leave one out over the same 18 development departments; the 4 locked departments opened once after,
  as in step 9):
  - logistic regression (multilevel);
  - gradient boosting (LightGBM; not random forest, already shown in Customer Behavior Lab);
  - a neural network for tables: an MLP trained as a **deep ensemble of 5 seeds** (seeds fixed in the
    pre-registration); the spread across the 5 shows training variation only, not a confidence interval. A Bayesian
    neural network was rejected (§11).
  - **Winner:** lowest held-out log loss per person-year. A more complex model beats a simpler one only if the
    paired difference, with a 95% department-cluster bootstrap interval (2,000 resamples), excludes 0 **and** is at
    least 1% of the simpler model's log loss; otherwise the simpler one wins (order: logistic regression, LightGBM,
    MLP ensemble).
  - **Calibration:** calibration slope 0.9–1.1 and intercept within ±0.1 on the logit scale, on pooled held-out
    cells; Brier score and a reliability curve with deciles of predicted risk shown. A model outside the limits is
    recalibrated (logistic recalibration) on an **inner validation split** of the training departments, never on the
    data it was fitted on; if still outside, it is disqualified.
  - **Intervals:** one method for all three models: the department-cluster bootstrap on the cells.
  - Whatever wins, the logistic regression's coefficients are published as **associations adjusted for the other
    listed traits**, never as "how much each trait matters" (the Table 2 fallacy applies here too); the winner gives
    the **probabilities**.
- **Output:** probability tables for **groups of traits** with intervals, e.g. "men 18–29, rural, Mayan-speaking
  household, head without schooling, in a high-emigration municipality: X% per year". Never a probability for a named
  person or household.
- **Wording rule for part 4:** "people with these traits in 2008–2018 left at about X% a year"; never a prediction
  for a person, never "these traits make people leave".
- **Guardrails:** models score cells **in memory only**; only aggregates are written to disk. The published
  crossings are a fixed list in the pre-registration (no ad-hoc tables). A published cell needs at least 1,000
  person-years and at least 10 events; complementary suppression stops a hidden cell being recovered by subtracting
  published tables (part 3 look-alike tables included). The page says the probabilities describe groups and must not
  be used to screen people.
- **Bias stated on the page:** households that left entirely are missing, so probabilities for those profiles are
  underestimates.

## 7. Outputs

An app chapter or case study: the map of 2018 emigration, earlier emigration beside it, what each theme adds beyond
earlier emigration (with intervals), the gap map with intervals, the ecological-level sentence, and the limits.

## 8. Stress test (pre-mortem)

| Risk | Guard |
|---|---|
| Earlier emigration only at department level | stated limit (§2); municipal rate if IPUMS has it |
| Ecological fallacy, sensitive with identity variables | wording rule on every page; phase 3 has its own design |
| Crosswalk errors, multi-parent municipalities | go/no-go gate; decrees; sensitivity without affected parents |
| Whole-household emigration missing | stated threat; population-based secondary target |
| Recall and 9999 | 10-year window; bounding runs; 9999 share never a prediction input (it leaks the target) |
| Collinear poverty variables | theme indices; selection judged at theme level |
| Spatial clustering | department random intercept; pre-stated spatial trigger; block bootstrap |
| Low power at n≈331 | minimum meaningful gain fixed (0.5 pp); null written with its interval |
| Test set too small to rank | stratified draw; used as a sanity check only; ranking from nested CV |
| Four weeks to the kill date | municipal level first; phase 3 only after the first result |
| Coefficients read as effects they are not | pre-registered DAG; each coefficient labelled total or direct |
| Too many models, a lucky winner | every model and its role fixed before results; ceiling: 5 in part 1 (+1 GP variant); in part 3, 2 main clusterings (household latent classes, municipality GMM) and 1 check (k-prototypes or HDBSCAN), emigrant types as cross-tabs; 3 in part 4 |
| Part 4 too large to fit | collapsed covariate-pattern cells; timing run decides the multilevel form before scoring |
| Small cells recovered by subtraction | fixed list of crossings; ≥1,000 person-years and ≥10 events; complementary suppression |

## 9. Decisions (all settled by Hugo, 2026-12-08)

1. **Unit first:** municipality.
2. **Window:** 2008–2018 (matches 2002's question).
3. **Part 1 challenger:** a Gaussian process on 2002 inputs replaces TabPFN (§5 (e)).
4. **"Vulnerable" in phase 3:** pushed to leave.
5. **Test set:** a stratified lock of 4 departments as a sanity check; ranking from nested CV on the 18 others.
6. **Part 4 models:** a three-model bake-off (logistic regression, gradient boosting, an ensemble of 5 MLPs), winner
   by held-out log loss and calibration; simpler model wins within the margin.

## 10. What the cold review changed (v1 → v2)

| Finding | Change |
|---|---|
| 2002 data does not remove reverse causation (blocker) | §2 rewritten; earlier emigration in every model; gains reported beyond it; limit stated |
| Baselines and folds contradicted each other (blocker) | 18 folds; each baseline defined as it runs in a fold; no department feature |
| 4 random test departments cannot rank models | stratified draw; sanity check only; ranking from nested CV |
| Selection rule could not support a null | paired gains, 0.5 pp minimum, cluster bootstrap, nested tuning, weights fixed, test locked before the audit |
| "Network" variable overclaimed | renamed "earlier emigration"; department-level limit stated |
| Target bias tracks the inputs | whole-household threat; 9999 bounding; population-based secondary target; definitions compared |
| Ecological inference not named | wording rule; pre-mortem row |
| 150 correlations, spatial inference | theme indices; FDR and block bootstrap for single variables; pre-stated spatial trigger |
| Crosswalk single-parent assumption | decrees, multi-parent flag, sensitivity, go/no-go gate, centroid rule |
| Simpler, stronger primary model | binomial multilevel model as primary; others as secondary predictive comparisons; gap map with intervals |

## 11. Model stress test (Hugo, 2026-12-08; reasoning only, nothing run)

| Candidate | Verdict | Why |
|---|---|---|
| DAG | **added** (§5 step 0) | fixes the "Table 2 fallacy" in part 2; hand-drawn and committed, its implications tested |
| Gaussian process | **added**, replaces TabPFN (§5 (e)) | instant at n = 331; ARD length scales and built-in intervals; no unvetted weights download. Trap: a map kernel would leak neighbours' 2018 values, so the kernel uses 2002 inputs only |
| Gaussian mixture | **added for municipality types** (§6) | right for continuous theme indices; wrong for 0/1 household answers, where latent class analysis stays |
| Bayesian neural network | **rejected**; MLP becomes an ensemble of 5 seeds (§6b) | at tens of millions of person-years weight uncertainty is near zero and is not our main uncertainty (whole-household bias, recall, 9999); exact Bayesian fitting is too slow and the fast approximation gives intervals that are too narrow; no better explanation than odds ratios |
| Variational autoencoder | **rejected** | its hidden coordinates cannot be described in census terms, change between seeds and can collapse; a generator trained on raw rows can memorise rare households, against the privacy guardrail |

Checks that settle the open doubts, all pre-registered with pass/fail: the DAG's testable implications; the stability
of GP length scales across folds; bootstrap agreement of the types (adjusted Rand index ≥ 0.8).

## 12. What the cold review of v3 changed (v3 → v4, 2026-12-08)

| # | Finding | Change |
|---|---|---|
| 1 | Blocker: the 9999 share comes from the 2018 roster, so it leaks the target into prediction | removed from every model; bounding runs only; centroids disclosed as 2018 (§3, §5) |
| 2 | Blocker: part 4 multilevel fit impossible at ~100 million person-years | covariate-pattern cells for all three models; timing run decides the multilevel form (§6b) |
| 3 | DAG "descendant" rule contradicted the themes (2002 comes before 2008–2018) | timing fixed; roles per theme; GMM includes Housing and Services, with the earlier rate shown beside (§5 step 0, §6) |
| 4 | Unclear which model gives each coefficient; "selected" undefined; GP has no sign | one model per theme; step 8 redefined; separate rank rule for GP length scales (§5) |
| 5 | PC1 sign flips between folds; unclear which PCA fit feeds parts 3–4 | anchor variable per theme; one development-department fit (§4) |
| 6 | Type-count rule could pass at k = 1, 1% of BIC ill-posed, no fallback | k = 2–8, relative BIC gain, ARI on all original units, fixed covariance, fallback (§6) |
| 7 | GMM on all 331 opens the locked test set | types fitted on development departments; test assigned after step 9 (§6) |
| 8 | Plain binomial is overdispersed: intervals too narrow | municipality random effect; GP white-noise term; interval coverage check (§5) |
| 9 | DAG checks had no test, alpha or power rule; some read the outcome | outcome-free checks only; bootstrap partial correlation, Holm, "uninformative" label (§5 step 0) |
| 10 | Part 4 odds ratios repeated the Table 2 fallacy; no person-level wording rule | "associations adjusted for the other traits"; part 4 wording rule (§6b) |
| 11 | Risk set and timing wrong in places | ages 10–59, entry rule, 9999 bounding and imputation, 2018 traits stated as proxies, head after rebuild (§6b) |
| 12 | Winner rule had unfixed values | margin, calibration limits, inner split, folds, one interval method fixed (§6b) |
| 13 | Person-year scores, cell threshold and subtraction attacks | in-memory scoring; fixed crossings; ≥1,000 person-years and ≥10 events; complementary suppression (§6b) |
| 14 | GP spec and part 1 calibration missing | priors, restarts, scaling in folds, linear-mean variant; calibration slope and coverage rule (§5) |
| 15 | Ceiling miscounted; header claimed approval while review pending | ceiling recounted (§8); header updated |

Values set by Claude in this round, **accepted by Hugo (2026-12-08)**: ages at risk 10–59; type search k = 2–8 and the
10% BIC rule; 15 municipalities per type; 200 bootstrap refits; GP top-3 rank rule; part 1 calibration limits
(slope 0.8–1.2, coverage 80–97%); part 4 margin of 1% of log loss and calibration limits (slope 0.9–1.1, intercept
±0.1); published cells ≥1,000 person-years and ≥10 events.
