# Pre-registration, part 2: causal diagram and fixed values (committed 2026-12-08, before any outcome model)

**Status: binding.** Committed before any outcome model was fitted; it changes only by dated amendments appended at
the end (the `pre-registration` skill). Hugo decided the identification question on 2026-12-08 (§6); the edges and the
values in §5 are set on Claude's recommendation under Hugo's standing instruction of the same day ("don't wait for my
approval, only if you find a major issue"). v2 of the draft applied a cold review (3 blockers, 5 major, 5 minor; §7).
The comparison rules and thresholds stay those of plan §5 (committed in `93920e0`, amendments in the plan).

**Disclosure (plan §5 step 0 says "drawn before any data is opened"):** this diagram was drawn after the data audit,
which read the 2002 inputs, the 2018 geography and one outcome number: the correlation of 0.52 between the 1992–2002
rate and the 2018 target over the **18 development departments only** (no test department). No other outcome figure
was seen. The diagram's edges come from timing, sources and assumptions, not from the data.

## 1. Nodes

| Node | What it is |
|---|---|
| Geography | border and capital distance (2018 centres, D-16) |
| Identity | Maya share, Mayan-language share (2002); stands for a community composition that predates 1992 |
| Urban | urban share (2002) |
| Earlier | 1992–2002 emigration rate, **department level** (plan §3): the department's aggregate of its municipalities |
| Age, Education, Farm, Labour, Housing, Services | the 2002 theme indices (PC1, plan §4) |
| Y | 2008–2018 emigration (2018 census) |
| Income (latent) | household income, not measured by either census |
| Dept (latent) | department factors: drought, violence, labour demand abroad |

## 2. Edges (42; 24 rest on assumption, counting "timing + assumption")

Timing: every 2002 node comes before Y, and Earlier comes before the 2002 measurements it can shape. Sources checked
2026-12-08, all of which support **associations**, not single edges:
- Massey, D. S. (1990). Social structure, household strategies, and the cumulative causation of migration.
  *Population Index* 56(1): 3–26.
- Fussell, E. and Massey, D. S. (2004). The limits to cumulative causation: international migration from Mexican
  urban areas. *Demography* 41(1): 151–171 (Mexico; applied here by analogy).
- Adams, R. H. and Cuecuecha, A. (2010). Remittances, household expenditure and investment in Guatemala. *World
  Development* 38(11): 1626–1641.
- Selee, A., Argueta, L. and Hurtado Paz y Paz, J. J. (2022). *Migration from Huehuetenango in Guatemala's Western
  Highlands: Policy and Development Responses.* Migration Policy Institute and Asociación Pop No'j.
- Duke University, climate migration policy brief on Guatemala (2023), and IFPRI work on drought and rural emigration in
  Guatemala (supports the Dept node).

| # | From | To | Reason |
|---|---|---|---|
| 1 | Geography | Identity | assumption: Maya and Mayan-language shares are highest in the western and northern highlands |
| 2 | Geography | Urban | assumption: distance to the capital shapes urbanisation |
| 3 | Geography | Earlier | assumption: border and capital distance shape 1992-2002 emigration routes |
| 4 | Geography | Farm | assumption: terrain and distance shape the farm share of jobs |
| 5 | Geography | Y | assumption: route length to the border |
| 6 | Identity | Education | assumption: schooling gaps by language and ethnicity |
| 7 | Identity | Farm | assumption |
| 8 | Identity | Earlier | assumption: Identity stands for a stable community composition that predates 1992 |
| 9 | Identity | Y | literature (association): Indigenous highland areas send many migrants (MPI 2022, Huehuetenango) |
| 10 | Urban | Services | design: piped water and electricity are mostly urban networks |
| 11 | Urban | Housing | assumption |
| 12 | Urban | Education | assumption: school supply |
| 13 | Urban | Farm | design: rural areas hold farm work |
| 14 | Urban | Labour | assumption |
| 15 | Urban | Y | literature (association): rural areas send more (Duke brief 2023); networks weaker in cities (Fussell & Massey 2004, Mexico) |
| 16 | Earlier | Housing | timing + literature: remittance households spend more on housing (Adams & Cuecuecha 2010) |
| 17 | Earlier | Services | timing + assumption: remittances pay for connections |
| 18 | Earlier | Age | timing + design: those who left are missing from the 2002 age and household structure |
| 19 | Earlier | Y | literature: migrant networks lower later costs (Massey 1990, cumulative causation) |
| 20 | Earlier | Education | timing + literature: and on education (Adams & Cuecuecha 2010) |
| 21 | Identity | Housing | assumption: unequal public and private investment by community |
| 22 | Identity | Services | assumption: unequal public investment by community |
| 23 | Urban | Age | assumption: urban households are smaller |
| 24 | Education | Labour | assumption |
| 25 | Education | Y | assumption |
| 26 | Farm | Labour | design: unpaid family work and activity rates overlap |
| 27 | Farm | Housing | assumption: farm income and house materials |
| 28 | Farm | Y | literature (association): limited land and farm income (MPI 2022) |
| 29 | Labour | Y | assumption: lack of work pushes people out |
| 30 | Age | Y | design: more people of working age, more who can leave |
| 31 | Housing | Y | literature (association): chronic poverty (MPI 2022); direction unclear (means to pay vs need) |
| 32 | Services | Y | assumption |
| 33 | Earlier | Urban | timing + assumption: emigration from rural areas lowers the rural share |
| 34 | Earlier | Farm | timing + assumption: remittances and absence reduce farm work |
| 35 | Earlier | Labour | timing + assumption: remittances and absence change activity |
| 36 | Identity | Age | assumption: fertility and household size differ by community |
| 37 | Income | Housing | latent: household income (not measured) |
| 38 | Income | Services | latent |
| 39 | Income | Education | latent |
| 40 | Income | Y | latent |
| 41 | Dept | Earlier | latent: department factors (drought, violence, labour demand abroad) |
| 42 | Dept | Y | latent |

dagitty syntax (paste into dagitty.net):

```
dag {
  Y [outcome]
  Income [latent]
  Dept [latent]
  Geography -> Identity
  Geography -> Urban
  Geography -> Earlier
  Geography -> Farm
  Geography -> Y
  Identity -> Education
  Identity -> Farm
  Identity -> Earlier
  Identity -> Y
  Urban -> Services
  Urban -> Housing
  Urban -> Education
  Urban -> Farm
  Urban -> Labour
  Urban -> Y
  Earlier -> Housing
  Earlier -> Services
  Earlier -> Age
  Earlier -> Y
  Earlier -> Education
  Identity -> Housing
  Identity -> Services
  Urban -> Age
  Education -> Labour
  Education -> Y
  Farm -> Labour
  Farm -> Housing
  Farm -> Y
  Labour -> Y
  Age -> Y
  Housing -> Y
  Services -> Y
  Earlier -> Urban
  Earlier -> Farm
  Earlier -> Labour
  Identity -> Age
  Income -> Housing
  Income -> Services
  Income -> Education
  Income -> Y
  Dept -> Earlier
  Dept -> Y
}
```

## 3. One model per theme (plan §5 step 0)

Each theme gets its own binomial multilevel model (plan §5 step 4: logit link, household counts, department random
intercept, municipality random effect for overdispersion) with only its adjustment set: its measured parents.
**Earlier is in every model** (plan §2 guard): it is a parent of 8 themes, and for Geography and Identity, where it is
a descendant, a second "direct" estimate with Earlier added is reported beside the total. Theme indices for these
models come from the single PCA fit on the development departments (plan §4); per-fold fits are for prediction only.

| Theme | Adjust for (measured parents) | Identified under the diagram? | Report as |
|---|---|---|---|
| Geography | nothing | yes | total effect |
| Identity | Geography | yes | total effect |
| Urban | Earlier, Geography | yes | total effect |
| Earlier | Geography, Identity | no: department factors confound it | adjusted association (not an effect) |
| Age | Earlier, Identity, Urban | yes | total effect |
| Education | Earlier, Identity, Urban | no: unmeasured income | adjusted association (not an effect) |
| Farm | Earlier, Geography, Identity, Urban | yes | total effect |
| Labour | Earlier, Education, Farm, Urban | yes | total effect |
| Housing | Earlier, Farm, Identity, Urban | no: unmeasured income | adjusted association (not an effect) |
| Services | Earlier, Identity, Urban | no: unmeasured income | adjusted association (not an effect) |

**What this means.** Under this diagram, 6 of 10 themes have a measured adjustment set and are read as total effects.
Earlier, Education, Housing and Services do not: income or department factors open a back-door path no measured
variable closes. Their coefficients are written "goes with, after adjusting for …", never "causes".

**Department means (Mundlak terms; Hugo, 2026-12-08; plan amendment 3).** The department random intercept adjusts for
department factors only if they are unrelated to the themes, which is implausible (drought and violence follow
geography and poverty). So each theme's model also includes, for the theme and for every municipal variable in its
adjustment set, its **department mean** (unweighted mean over the department's development municipalities, from the
same development PCA fit). Each municipal coefficient then measures the association **within departments**, and
department factors cannot bias it. Earlier is itself a department value, so it has no department mean and its model
gets none: department factors still confound it, and it stays an adjusted association between 18 departments.
Unmeasured income varies within departments, so Mundlak terms do not change the labels of Education, Housing and
Services. Labels, final:
- **Total effect, within departments:** Geography, Identity, Urban, Age, Farm, Labour.
- **Adjusted association, within departments:** Education, Housing, Services (unmeasured income).
- **Adjusted association, between 18 departments:** Earlier (department factors).

The department means enter the per-theme coefficient models only. The all-themes prediction model (plan §5 (c)) and
the comparison models stay as the plan states, so the comparison rule is unchanged.

Earlier's path through Housing (Earlier → Housing → Y) belongs to **Earlier's** total, not Housing's: Housing's model
adjusts for Earlier.

## 4. Checks of the diagram that never read the outcome

The diagram implies these 14 independences among measured 2002 nodes (d-separation with the latent nodes in
place; none involves Y). Test: partial correlation on the development municipalities, department-cluster bootstrap
(2,000 resamples), alpha 0.05, Holm across all checks; the unadjusted failures are reported too, because Holm makes
a failure harder to see, which favours keeping the diagram.

**Power rule (made exact):** for each check, effective n = 266 / (1 + (m − 1) × ICC), with m the mean municipalities
per development department (266 / 18 = 14.8) and ICC the department intra-class correlation of the residualised
pair, estimated on the development data (no outcome). Power at a partial correlation of 0.3 uses the Fisher z with
effective n minus the size of the conditioning set; below 0.8, the check is "uninformative".

| # | Independence | Given |
|---|---|---|
| 1 | Geography ⟂ Age | Earlier, Identity, Urban |
| 2 | Geography ⟂ Education | Earlier, Identity, Urban |
| 3 | Geography ⟂ Labour | Earlier, Education, Farm, Urban |
| 4 | Geography ⟂ Housing | Earlier, Farm, Identity, Urban |
| 5 | Geography ⟂ Services | Earlier, Identity, Urban |
| 6 | Identity ⟂ Urban | Earlier, Geography |
| 7 | Identity ⟂ Labour | Earlier, Education, Farm, Urban |
| 8 | Farm ⟂ Age | Earlier, Identity, Urban |
| 9 | Farm ⟂ Education | Earlier, Identity, Urban |
| 10 | Farm ⟂ Services | Earlier, Identity, Urban |
| 11 | Age ⟂ Education | Earlier, Identity, Urban |
| 12 | Age ⟂ Labour | Earlier, Education, Farm, Urban |
| 13 | Age ⟂ Housing | Earlier, Farm, Identity, Urban |
| 14 | Age ⟂ Services | Earlier, Identity, Urban |

## 5. Fixed values

| Item | Proposed value |
|---|---|
| Spatial graph | Delaunay neighbours of the centres (D-20), **edges over 100 km dropped** (11), and rebuilt within each fold's municipalities (checked: the capped graph is connected on all 266 development municipalities and in each of the 18 leave-one-department-out folds); sensitivity: k = 5 nearest |
| Moran's I | on the primary model's posterior-mean (or fitted) municipality random effects, 999 permutations |
| Gradient boosting (d) | binomial loss on household counts; depth 2 to 3; learning rate 0.05; up to 2,000 trees, early stopping with patience 50 on an inner leave-one-department-out split; at least 20 municipalities per leaf |
| GP (e) | Gamma(2, 1) on each length scale (standardised inputs); signal variance Gamma(2, 2); white-noise variance Gamma(2, 4) |
| Seeds | one master seed 20261208; separate streams per use derived with `numpy.random.SeedSequence(20261208).spawn` |
| Stability | 200 distinct subsets (drawn without repeats) of the 816 ways to drop 3 of the 18 development departments |

## 6. Decisions

1. **The 4 unidentified themes (Hugo, 2026-12-08): both.** They are labelled adjusted associations, and every
   theme's model adds department means (§3, plan amendment 3).
2. **The 24 assumption edges and the values in §5:** set on Claude's recommendation (see Status). Hugo may change them
   by a dated amendment until the first outcome model is fitted; after that, only under the amendment rules.

## 7. What the cold review changed (v1 → v2)

| # | Finding | Change |
|---|---|---|
| 1 | Power rule applied as "n = 18" to every check conditioning on Earlier | exact effective-n rule; every check computed |
| 2 | Earlier left out of 5 models (plan §2) | edges Earlier → Urban, Farm, Labour; direct estimate for Geography, Identity |
| 3 | Income and department factors not drawn | latent nodes; identification computed; 4 themes relabelled |
| 4 | Mediation sentence backwards | rewritten (§3) |
| 5 | Identity → Age missing | added |
| 6 | Identity → Earlier against timing | Identity defined as a stable composition |
| 7 | Drawn after the audit, not disclosed | disclosure at the top |
| 8 | Overdispersion effect and PCA source missing | stated (§3) |
| 9–13 | assumption count, sources, roles, §5 values, Holm | fixed |

## Amendment 1 — 2026-12-08, after the outcome-free checks of §4, before any outcome model

**What happened.** The §4 checks were run on the development data (a prototype first; the tested module
`src/dagchecks.py` re-runs them, `reports/dag_checks.csv`). Department clustering is strong: effective n ranged from
21 to 96 municipalities, so only 1 of 21 tests reached power 0.8 at a partial correlation of 0.3. Four tests failed
after Holm across all 21 (bootstrap p < 0.001 each): Farm ⟂ Age (partial r 0.40), Farm ⟂ Education (−0.36),
Farm ⟂ Services (−0.50), Age ⟂ Services (−0.36). Eight failed before correction.

**Reading of the rule.** Plan §5 step 0 says a low-power check is "reported as uninformative, never as passed": low
power stops a check from counting as passed; it does not excuse a failure. Failures are therefore counted at any
power, and Holm runs across all tests. Nodes with two variables (Geography, Identity) are tested one variable at a
time, inside the same Holm family.

**Change.** All four failures tie Farm and Age to the income-linked themes, the pattern of one missing common cause.
Two edges are added: Income → Farm (poverty and farm dependence) and Income → Age (poverty and household size). Both
are drawn from the unmeasured-income node the diagram already had; no new node, no edge removed.

**Consequences, recomputed by d-separation.**
- Farm and Age lose identification. **Total effects (within departments): Geography, Identity, Urban, Labour.**
  **Adjusted associations: Earlier (between departments), Education, Housing, Services, Farm, Age.**
- The amended diagram implies 7 independences (13 tests). They are run once (round 2). If any fails after Holm, it
  is reported as a known misfit and the diagram is **not** amended again: further edges chosen from the data would be
  structure learning, which plan §5 step 0 rules out.

**Disclosed.** The amendment follows outcome-free results only; no 2018 outcome was read.

## Amendment 2 — 2026-12-08, before any outcome model: how each model is implemented

**What happened.** The plan names model families; the machine has no `lme4`, `INLA`, `lightgbm` or GP library with
priors, and nothing is downloaded for this. The choices below use what is installed (R 4.4.2 with `mgcv`; Python with
scikit-learn 1.9 and statsmodels 0.14). They were tested on a synthetic outcome only (true slope 0.40 recovered as
0.37; department SD 0.40 as 0.36; municipality SD 0.50 as 0.52). No real outcome was read.

**Change.**
1. **Binomial multilevel model (plan §5 step 4).** R `mgcv::gam`, `family = binomial`, `method = "REML"`, outcome
   `cbind(households with an emigrant 2008–2018, other households)`, department random intercept
   `s(departamento, bs = "re")` and municipality random effect `s(muni, bs = "re")` for overdispersion. Intervals are
   Wald intervals from the Bayesian covariance `Vp`. Inputs are z-scored over the development municipalities, so each
   coefficient is per 1 SD (log-odds).
2. **Per-theme models (§3).** Same form, with only the theme, its measured parents and their department means. A
   node with two variables (Geography, Identity) enters with both; each is reported.
3. **Spatial term.** If Moran's I (999 permutations, capped Delaunay graph) on the municipality random effects of the
   all-themes model has p < 0.05, a BYM-type term is added: `s(muni, bs = "mrf")` on the capped graph plus the iid
   effect. `mgcv` has no BYM2 parameterisation; BYM has the same two parts.
4. **Gradient boosting (plan (d)).** scikit-learn `GradientBoostingClassifier`, binomial deviance, each municipality as
   two weighted rows (emigrant households, other households), learning rate 0.05, depth 2 or 3, `min_samples_leaf`
   40 rows (20 municipalities), up to 2,000 trees; depth and tree count chosen by inner leave-one-department-out on
   the training departments: the tree count is the first at which 50 more trees lower the inner deviance by nothing.
5. **Gaussian process (plan (e)).** scikit-learn `GaussianProcessRegressor` on the empirical logit
   `log((k + 0.5) / (N − k + 0.5))`, with each municipality's binomial sampling variance as a known noise term
   (`alpha`), kernel `Constant × RBF(one length scale per input) + White`, 10 optimiser restarts, inputs standardised
   inside each fold. **scikit-learn has no priors on kernel parameters:** the gamma priors of plan §5 (e) and
   pre-registration §5 are replaced by bounds (length scales 0.01–1,000; noise 1e-6–10) and maximum marginal
   likelihood. The variant with earlier emigration as a linear mean term fits ordinary least squares of the logit on
   it, then the GP on the residuals. Predictions are back-transformed with the inverse logit of the mean.
6. **Prediction intervals (90%), needed for calibration.**
   - (a) and (b): the training residual SD of the logit around the model, times ±1.645.
   - (c) the mixed model: fixed-part variance plus the department and municipality variances.
   - (d) boosting: the inner leave-one-department-out residual SD of the logit.
   - (e) the GP's predictive SD, including the white-noise term.
7. **Comparison rule (plan §5 step 7).** The 18 fold-wise improvements over (b), each fold one department, are
   resampled 2,000 times (seed stream 1 of 20261208) for the 95% interval.

**Unchanged.** Validation (18 folds), scores, calibration limits, the comparison threshold of 0.5 points, the
stability rule, the labels of §3 and amendment 1, and the locked test departments.

## Amendment 3 — 2026-12-09, before any prediction is scored: details of the comparison left open

**What happened.** Writing the code for plan §5 steps 5–7 showed choices that the plan and amendment 2 leave open.
They are fixed here before any held-out prediction is computed. The spatial trigger of amendment 2 (item 3) fired
(Moran's I 0.18, permutation p = 0.001; `docs/results-part2.md`), so model (c) carries the spatial term.

1. **Inputs (all models except (a) and (b)).** The 12 primary inputs: the six PC1 themes, urban share, the two
   Identity shares, earlier emigration and the two distances. **Theme PC1s and z-scores are refitted on each fold's
   training municipalities** (`build_indices(..., fit_rows = training rows)`), never on the held-out department.
2. **Observed logit** for calibration and residual SDs: empirical logit `log((k + 0.5) / (N − k + 0.5))`.
3. **Primary score and comparison statistic.** Improvement over (b) = pooled municipality-weighted MAE of (b) minus
   that of the model, over all 266 held-out predictions (each municipality counts once, so larger folds weigh more,
   as in the primary score). Its 95% interval: 2,000 resamples of whole folds (departments) with replacement, seed
   stream 1 of 20261208, recomputing both pooled MAEs (percentile interval). Household-weighted MAE is reported beside
   it, never used for the rule.
4. **Calibration.** Slope: one least-squares regression of observed logit on predicted logit over all held-out
   municipalities pooled. Coverage: share of held-out municipalities whose observed share lies inside the 90%
   interval. Residual SDs use `ddof = 1`.
5. **(b)** is a binomial GLM (statsmodels, logit link) of household counts on the department's 1992–2002 rate.
6. **(c)** uses the primary form with the spatial term on the capped graph rebuilt over the training municipalities.
   A held-out municipality's department, municipality and spatial effects are 0. Its 90% interval variance = fixed-part
   variance (from `Vp`) + department variance + municipality variance + the variance of the fitted spatial effects
   over the training municipalities (the spatial term has no single marginal variance; this is its empirical one).
7. **(d)** inner tuning uses the outer fold's indices (inputs only, no outcome of the held-out department). Tree
   count: on the inner deviance pooled over the inner folds, the first count `t` (a multiple of 50) at which the
   deviance at `t + 50` is not lower; 2,000 if none. Depth 2 or 3: the lower pooled inner deviance at its chosen
   count; ties go to depth 2. Refit on all training departments with the chosen depth and count.
8. **(e)** `normalize_y = True` (the prior mean is the training mean of the logit); `random_state` from seed stream 3
   of 20261208 spawned per fold; noise per municipality `alpha = 1 / (k + 0.5) + 1 / (N − k + 0.5)`. The second run
   leaves earlier emigration out of the kernel and uses it only in the linear mean. Length-scale rule of plan §5 (e)
   applies to the first run.

**Unchanged.** Models, folds, the 0.5-point threshold, calibration limits, and the locked test departments.

## Note — 2026-12-30, computed after: two independences missing from §4

This note changes no rule, and the text above stays as committed. The diagram implies 16 independences, not the 14 of
§4, and 9 after Amendment 1, not 7. The two left out of both lists are Services ⟂ Labour and Housing ⟂ Labour, each
given Earlier, Education, Farm and Urban. Tested on this date with the method of §4, both are uninformative:
partial r 0.15 (0.04 to 0.26), p = 0.008, power 0.70; and −0.15 (−0.34 to 0.10), p = 0.194, power 0.47. With them there
are 23 tests in the first round and 15 in the second; 9 and 4 fail before Holm, and the failures after Holm stay at 4
and 0. No verdict and no estimate changes (`docs/checks/diagram-independences/`).
